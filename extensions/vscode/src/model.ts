import rawCatalog from './generated/catalog.json';

export interface CatalogEntry {
  name: string;
  signature: string;
  parameters: string[];
  description: string;
  snippet: string;
  kind: 'function' | 'constant' | 'keyword' | 'declaration' | 'variable';
}
export const catalog = rawCatalog as readonly CatalogEntry[];
export interface SourceDocument {
  uri: string;
  text: string;
}
export interface SourceSymbol {
  uri: string;
  name: string;
  kind: 'function' | 'variable';
  parameters: string[];
  parameterSpans: { name: string; column: number; endColumn: number }[];
  line: number;
  column: number;
  endColumn: number;
  endLineColumn: number;
  source: string;
  partial?: boolean;
}
export interface SourceDiagnostic {
  uri: string;
  message: string;
  suggestion: string;
  line: number;
  column: number;
  end_line?: number | null;
  end_column?: number | null;
}
export interface Analysis {
  symbols: SourceSymbol[];
  diagnostics: SourceDiagnostic[];
}
export interface ExecutionError {
  message: string;
  suggestion: string;
  line: number;
  column: number;
  end_line?: number | null;
  end_column?: number | null;
}
export interface BindingDelta {
  name: string;
  kind: 'function' | 'value';
  text: string;
  latex: string;
  line: number;
}
export type ExecutionLine = {
  label?: string;
  binding?: BindingDelta | null;
} & (
  | {
      line: number;
      source: string;
      kind: 'value';
      name: string | null;
      text: string;
      latex: string;
    }
  | { line: number; source: string; kind: 'text'; text: string }
  | {
      line: number;
      source: string;
      kind: 'error';
      error: ExecutionError;
    }
);
export interface ExecutionSnapshot {
  backend?: { source: 'bundled' | 'environment'; version: string };
  lines: ExecutionLine[];
}

/** Retain completed lines and mark only unfinished physical lines after a deadline. */
export function timedOutLines(
  source: string[],
  progress: ReadonlyMap<number, ExecutionLine | undefined>,
): ExecutionLine[] {
  return source.flatMap((text, index) => {
    const line = index + 1;
    if (progress.has(line)) {
      const value = progress.get(line);
      return value ? [value] : [];
    }
    return [
      {
        line,
        source: text,
        kind: 'text' as const,
        label: 'NOT RUN',
        text: 'not run',
      },
    ];
  });
}

/** Convert the core's original one-based code-point column to a UTF-16 offset. */
export function utf16Column(line: string, column: number): number {
  return Array.from(line)
    .slice(0, Math.max(0, column - 1))
    .join('').length;
}

export function inComment(line: string, offset: number): boolean {
  const comment = line.indexOf('#');
  return comment >= 0 && comment <= offset;
}

export function wordAt(
  line: string,
  offset: number,
): { word: string; start: number; end: number } | undefined {
  if (inComment(line, offset)) return undefined;
  for (const match of line.matchAll(/[A-Za-z_][A-Za-z_0-9]*|[πθ∞√]/g)) {
    const start = match.index;
    if (start <= offset && offset <= start + match[0].length) {
      const aliases: Record<string, string> = {
        π: 'pi',
        θ: 'theta',
        '∞': 'infinity',
        '√': 'Sqrt',
      };
      return {
        word: aliases[match[0]] ?? match[0],
        start,
        end: start + match[0].length,
      };
    }
  }
  return undefined;
}

export interface CallContext {
  name: string;
  displayName: string;
  parameter: number;
}
/** Cursor context only: the Python parser remains the syntax authority. */
export function callContexts(beforeCursor: string): CallContext[] {
  const source = beforeCursor.split('\n').at(-1) ?? '';
  if (source.includes('#')) return [];
  const stack: { opener: string; context?: CallContext }[] = [];
  for (let index = 0; index < source.length; index++) {
    const character = source[index];
    if (character === '(' || character === '[') {
      const match =
        character === '('
          ? /([A-Za-z_][A-Za-z_0-9]*)('*)$/.exec(source.slice(0, index))
          : null;
      stack.push(
        match
          ? {
              opener: character,
              context: {
                name: match[1]!,
                displayName: match[1]! + match[2]!,
                parameter: 0,
              },
            }
          : { opener: character },
      );
    } else if (character === ')' || character === ']') {
      if (stack.at(-1)?.opener === (character === ')' ? '(' : '[')) stack.pop();
    } else if (character === ',') {
      const active = stack.at(-1)?.context;
      if (active) active.parameter++;
    }
  }
  return stack.flatMap((item) => (item.context ? [item.context] : []));
}

export function signatureRanges(label: string): [number, number][] {
  const ranges: [number, number][] = [];
  let start = label.indexOf('(') + 1;
  let depth = 0;
  for (let index = start; index < label.length; index++) {
    const character = label[index];
    if (character === '(' || character === '[') depth++;
    if (character === ')' && depth === 0) {
      if (index > start) ranges.push([start, index]);
      break;
    }
    if (character === ')' || character === ']') depth--;
    if (character === ',' && depth === 0) {
      ranges.push([start, index]);
      start = index + 1;
      while (label[start] === ' ') start++;
    }
  }
  return ranges;
}

export function isDeclarationContext(beforeCursor: string): boolean {
  return callContexts(beforeCursor).some(
    (context) => context.name === 'Assuming' && context.parameter >= 1,
  );
}

/** Return definitions visible earlier in the current source document. */
export function visibleSymbols(
  analysis: Analysis,
  documents: SourceDocument[],
  uri: string,
  line: number,
  offset: number,
): SourceSymbol[] {
  const order = new Map(
    documents.map((document, index) => [document.uri, index]),
  );
  const current = order.get(uri) ?? 0;
  const visible = new Map<string, SourceSymbol>();
  for (const symbol of analysis.symbols) {
    const position = order.get(symbol.uri);
    if (position === undefined) continue;
    if (
      !symbol.partial &&
      (position < current || (position === current && symbol.line < line + 1))
    )
      visible.set(symbol.name, symbol);
    if (
      symbol.uri === uri &&
      symbol.line === line + 1 &&
      symbol.kind === 'function'
    ) {
      const source = documents[current]?.text.split('\n')[line] ?? '';
      if (offset > source.indexOf('=')) {
        for (const parameter of symbol.parameterSpans)
          visible.set(parameter.name, {
            ...symbol,
            name: parameter.name,
            kind: 'variable',
            parameters: [],
            parameterSpans: [],
            column: parameter.column,
            endColumn: parameter.endColumn,
            source: 'Local function parameter',
          });
      }
    }
  }
  return [...visible.values()];
}

export function symbolEntry(symbol: SourceSymbol): CatalogEntry {
  const signature =
    symbol.kind === 'function'
      ? `${symbol.name}(${symbol.parameters.join(', ')})`
      : symbol.name;
  return {
    name: symbol.name,
    signature,
    parameters: symbol.parameters,
    description: `${symbol.source}\nSource-order definition; calculations capture eagerly.`,
    snippet:
      symbol.kind === 'function'
        ? `${symbol.name}(${symbol.parameters.map((name, index) => `\${${index + 1}:${name}}`).join(', ')})`
        : symbol.name,
    kind: symbol.kind,
  };
}

export function helpEntries(
  symbols: SourceSymbol[],
  declarations: boolean,
): CatalogEntry[] {
  const entries = new Map(
    catalog
      .filter((entry) => entry.kind !== 'declaration')
      .map((entry) => [entry.name, entry]),
  );
  for (const symbol of symbols) entries.set(symbol.name, symbolEntry(symbol));
  if (declarations)
    for (const entry of catalog.filter((item) => item.kind === 'declaration'))
      entries.set(entry.name, entry);
  return [...entries.values()];
}

function record(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null;
}
function positive(value: unknown): value is number {
  return Number.isSafeInteger(value) && (value as number) >= 1;
}
export function decodeAnalysis(value: unknown, identifier: number): Analysis {
  if (!record(value) || value['protocol'] !== 1 || value['id'] !== identifier)
    throw new Error('Invalid language-service response.');
  if (typeof value['error'] === 'string') throw new Error(value['error']);
  if (!Array.isArray(value['symbols']) || !Array.isArray(value['diagnostics']))
    throw new Error('Invalid source-analysis payload.');
  for (const item of value['symbols']) {
    if (
      !record(item) ||
      typeof item['uri'] !== 'string' ||
      typeof item['name'] !== 'string' ||
      !['function', 'variable'].includes(String(item['kind'])) ||
      !Array.isArray(item['parameters']) ||
      !item['parameters'].every((name: unknown) => typeof name === 'string') ||
      !Array.isArray(item['parameterSpans']) ||
      !item['parameterSpans'].every(
        (parameter: unknown) =>
          record(parameter) &&
          typeof parameter['name'] === 'string' &&
          positive(parameter['column']),
      ) ||
      !positive(item['line']) ||
      !positive(item['column']) ||
      !positive(item['endColumn']) ||
      !positive(item['endLineColumn']) ||
      typeof item['source'] !== 'string'
    )
      throw new Error('Invalid source-symbol payload.');
  }
  for (const item of value['diagnostics']) {
    if (
      !record(item) ||
      typeof item['uri'] !== 'string' ||
      typeof item['message'] !== 'string' ||
      typeof item['suggestion'] !== 'string' ||
      !positive(item['line']) ||
      !positive(item['column']) ||
      (item['end_line'] != null && !positive(item['end_line'])) ||
      (item['end_column'] != null && !positive(item['end_column']))
    )
      throw new Error('Invalid diagnostic payload.');
  }
  return {
    symbols: value['symbols'] as SourceSymbol[],
    diagnostics: value['diagnostics'] as SourceDiagnostic[],
  };
}

export function decodeExecution(
  value: unknown,
  identifier: number,
): ExecutionSnapshot {
  if (!record(value) || value['protocol'] !== 1 || value['id'] !== identifier)
    throw new Error('Invalid language-service response.');
  if (typeof value['error'] === 'string') throw new Error(value['error']);
  if (!Array.isArray(value['lines']) || value['lines'].length > 10000)
    throw new Error('Invalid execution snapshot.');

  const lines: ExecutionLine[] = [];
  for (const item of value['lines']) {
    if (
      !record(item) ||
      !positive(item['line']) ||
      item['line'] > 10000 ||
      typeof item['source'] !== 'string'
    )
      throw new Error('Invalid execution line.');
    if (item['label'] != null && typeof item['label'] !== 'string')
      throw new Error('Invalid operation label.');
    const binding = item['binding'];
    if (
      binding != null &&
      (!record(binding) ||
        typeof binding['name'] !== 'string' ||
        !['value', 'function'].includes(String(binding['kind'])) ||
        typeof binding['text'] !== 'string' ||
        typeof binding['latex'] !== 'string' ||
        !positive(binding['line']) ||
        binding['line'] !== item['line'])
    )
      throw new Error('Invalid binding delta.');
    if (item['kind'] === 'value') {
      if (
        (item['name'] !== null && typeof item['name'] !== 'string') ||
        typeof item['text'] !== 'string' ||
        typeof item['latex'] !== 'string'
      )
        throw new Error('Invalid value presentation.');
      lines.push({
        line: item['line'],
        source: item['source'],
        kind: 'value',
        name: item['name'],
        text: item['text'],
        latex: item['latex'],
      });
    } else if (item['kind'] === 'text') {
      if (typeof item['text'] !== 'string')
        throw new Error('Invalid text result.');
      lines.push({
        line: item['line'],
        source: item['source'],
        kind: 'text',
        text: item['text'],
      });
    } else if (item['kind'] === 'error') {
      const error = item['error'];
      if (
        !record(error) ||
        typeof error['message'] !== 'string' ||
        typeof error['suggestion'] !== 'string' ||
        !positive(error['line']) ||
        !positive(error['column']) ||
        (error['end_line'] != null && !positive(error['end_line'])) ||
        (error['end_column'] != null && !positive(error['end_column']))
      )
        throw new Error('Invalid execution diagnostic.');
      lines.push({
        line: item['line'],
        source: item['source'],
        kind: 'error',
        error: {
          message: error['message'],
          suggestion: error['suggestion'],
          line: error['line'],
          column: error['column'],
          ...(error['end_line'] == null ? {} : { end_line: error['end_line'] }),
          ...(error['end_column'] == null
            ? {}
            : { end_column: error['end_column'] }),
        },
      });
    } else throw new Error('Invalid execution result kind.');
    const result = lines[lines.length - 1]!;
    if (typeof item['label'] === 'string') result.label = item['label'];
    if (binding != null) result.binding = binding as unknown as BindingDelta;
  }
  const backend = value['backend'];
  if (
    backend !== undefined &&
    (!record(backend) ||
      !['bundled', 'environment'].includes(String(backend['source'])) ||
      typeof backend['version'] !== 'string')
  )
    throw new Error('Invalid SymPy backend metadata.');
  return {
    lines,
    ...(backend === undefined
      ? {}
      : { backend: backend as ExecutionSnapshot['backend'] & {} }),
  };
}
