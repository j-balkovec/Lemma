/**
 * Editor assistance derived from diagnostics and run results: quick fixes,
 * inline result hints and `# =>` pin checks. Pure functions with no VS Code
 * dependency; all offsets are UTF-16 positions within one source line.
 */
import { catalog, type ExecutionLine } from './model';

export interface LineEdit {
  start: number;
  end: number;
  text: string;
}

export interface QuickFix {
  title: string;
  edits: LineEdit[];
  preferred?: boolean;
}

const NAME = /[A-Za-z_][A-Za-z_0-9]*/y;
const FUNCTIONS = new Map(
  catalog
    .filter((entry) => entry.kind === 'function')
    .map((entry) => [entry.name.toLowerCase(), entry.name]),
);
const INDEX_NAMES = ['k', 'j', 'n', 'm', 'r', 's'];

function nameAt(line: string, start: number): { start: number; end: number } {
  NAME.lastIndex = start;
  const match = NAME.exec(line);
  return match
    ? { start, end: start + match[0].length }
    : { start, end: start + 1 };
}

/** Find the closing parenthesis matching the one at `open`, if any. */
function closing(line: string, open: number): number | undefined {
  let depth = 0;
  for (let index = open; index < line.length; index += 1) {
    const character = line[index];
    if (character === '#') return undefined;
    if (character === '(' || character === '[') depth += 1;
    if (character === ')' || character === ']') {
      depth -= 1;
      if (depth === 0) return character === ')' ? index : undefined;
    }
  }
  return undefined;
}

/** Whether the call's argument list, between parentheses, has a top-level comma. */
function hasTopLevelComma(line: string, open: number, close: number): boolean {
  let depth = 0;
  for (let index = open + 1; index < close; index += 1) {
    const character = line[index];
    if (character === '(' || character === '[') depth += 1;
    else if (character === ')' || character === ']') depth -= 1;
    else if (character === ',' && depth === 0) return true;
  }
  return false;
}

function wholeWord(line: string, word: string): number[] {
  const offsets: number[] = [];
  const pattern = new RegExp(`(?<![A-Za-z_0-9])${word}(?![A-Za-z_0-9])`, 'g');
  const code = codeEnd(line);
  for (const match of line.slice(0, code).matchAll(pattern))
    if (match.index !== undefined) offsets.push(match.index);
  return offsets;
}

function codeEnd(line: string): number {
  const comment = line.indexOf('#');
  return comment >= 0 ? comment : line.length;
}

/**
 * Quick fixes for one Lemma diagnostic. `message` is the diagnostic text, the
 * language message optionally followed by a newline and its suggestion.
 */
export function quickFixes(
  message: string,
  line: string,
  start: number,
  end: number,
): QuickFix[] {
  const [headline = '', suggestion = ''] = message.split('\n');

  if (headline === "'**' is not an operator.") {
    const at = line.slice(start, start + 2) === '**' ? start : start - 1;
    if (line.slice(at, at + 2) !== '**') return [];
    return [
      {
        title: 'Use ^ for powers',
        edits: [{ start: at, end: at + 2, text: '^' }],
        preferred: true,
      },
    ];
  }

  const lookalike = /^'([A-Za-z_][A-Za-z_0-9]*)' is not a Lemma name\.$/.exec(
    headline,
  );
  const meant = /^Did you mean ([A-Za-z_][A-Za-z_0-9]*)\?$/.exec(suggestion);
  if (lookalike && meant) {
    const word = nameAt(line, start);
    if (line.slice(word.start, word.end) !== lookalike[1]) return [];
    return [
      {
        title: `Change to ${meant[1]}`,
        edits: [{ start: word.start, end: word.end, text: meant[1] ?? '' }],
        preferred: true,
      },
    ];
  }

  if (headline === 'Log needs a base.') {
    if (line.slice(start, start + 3) !== 'Log') return [];
    const open = start + 3;
    if (line[open] !== '(') return [];
    const close = closing(line, open);
    if (close === undefined || hasTopLevelComma(line, open, close)) return [];
    return [
      {
        title: 'Use Ln for the natural logarithm',
        edits: [{ start, end: start + 3, text: 'Ln' }],
        preferred: true,
      },
      {
        title: 'Add base 10',
        edits: [{ start: close, end: close, text: ', 10' }],
      },
    ];
  }

  if (headline === '* multiplies by a scalar only.') {
    const at = line[start] === '*' ? start : line.indexOf('*', start);
    if (at < 0 || at > Math.max(end, start + 1)) return [];
    const fixes: QuickFix[] = [];
    if (suggestion.includes('@'))
      fixes.push({
        title: 'Use @ for the matrix product',
        edits: [{ start: at, end: at + 1, text: '@' }],
        preferred: true,
      });
    fixes.push({
      title: 'Use .* for entrywise multiplication',
      edits: [{ start: at, end: at + 1, text: '.*' }],
    });
    return fixes;
  }

  if (headline === "'i' is reserved.") {
    if (/^\s*i\s*(\(|=)/.test(line)) return [];
    const offsets = wholeWord(line, 'i');
    if (!offsets.includes(start)) return [];
    const used = new Set(line.slice(0, codeEnd(line)).match(/[A-Za-z_]\w*/g));
    const replacement = INDEX_NAMES.find((name) => !used.has(name));
    if (!replacement) return [];
    return [
      {
        title: `Rename i to ${replacement} in this line (i is the imaginary unit)`,
        edits: offsets.map((offset) => ({
          start: offset,
          end: offset + 1,
          text: replacement,
        })),
        preferred: true,
      },
    ];
  }

  const undefinedCall =
    /^'([A-Za-z_][A-Za-z_0-9]*)' is not a defined function\.$/.exec(headline);
  if (undefinedCall) {
    const name = undefinedCall[1] ?? '';
    const builtin = FUNCTIONS.get(name.toLowerCase());
    const word = nameAt(line, start);
    if (
      !builtin ||
      builtin === name ||
      line.slice(word.start, word.end) !== name
    )
      return [];
    return [
      {
        title: `Change to the built-in ${builtin}`,
        edits: [{ start: word.start, end: word.end, text: builtin }],
        preferred: true,
      },
    ];
  }

  return [];
}

export interface Pin {
  /** Offset of the `#` that opens the pin comment. */
  comment: number;
  /** Offset of the expected text after `# =>`. */
  start: number;
  /** End of the expected text, excluding trailing whitespace. */
  end: number;
  expected: string;
}

/** Parse a `code # => expected` pin; lines without code are not pins. */
export function parsePin(line: string): Pin | undefined {
  const comment = line.indexOf('#');
  if (comment < 0 || !line.slice(0, comment).trim()) return undefined;
  const match = /^#\s*=>[ \t]*/.exec(line.slice(comment));
  if (!match) return undefined;
  const start = comment + match[0].length;
  const expected = line.slice(start).trimEnd();
  return { comment, start, end: start + expected.length, expected };
}

function normalize(text: string): string {
  return text.trim().replace(/\s+/g, ' ');
}

/** The text a pin is compared against: the value text, or `!! message` for an error. */
export function pinnedText(result: ExecutionLine): string | undefined {
  if (result.kind === 'value') return result.text;
  if (result.kind === 'error') return `!! ${result.error.message}`;
  return undefined;
}

export interface PinMismatch extends Pin {
  line: number;
  actual: string;
}

/** Compare every pin in `source` with the run's result for that line. */
export function pinMismatches(
  source: readonly string[],
  results: readonly ExecutionLine[],
): PinMismatch[] {
  const byLine = new Map(results.map((result) => [result.line, result]));
  return source.flatMap((text, index) => {
    const pin = parsePin(text);
    if (!pin) return [];
    const result = byLine.get(index + 1);
    const actual = result ? pinnedText(result) : undefined;
    if (actual === undefined || normalize(actual) === normalize(pin.expected))
      return [];
    return [{ ...pin, line: index + 1, actual }];
  });
}

export interface ResultHint {
  line: number;
  label: string;
  tooltip: string;
}

/** Index of the first line that differs between two versions of a source. */
export function firstChangedLine(
  before: readonly string[],
  after: readonly string[],
): number {
  const length = Math.min(before.length, after.length);
  for (let index = 0; index < length; index += 1)
    if (before[index] !== after[index]) return index;
  return before.length === after.length ? Number.POSITIVE_INFINITY : length;
}

function shownValue(result: ExecutionLine & { kind: 'value' }): string {
  const name = result.name ?? result.binding?.name;
  if (name) {
    for (const prefix of [`${name} = `, `${name}: `])
      if (result.text.startsWith(prefix))
        return result.text.slice(prefix.length);
  }
  return result.text;
}

/**
 * Hints showing each value line's result at the end of the line. Programs run
 * in source order, so results before the first edited line remain valid; later
 * lines get no hint until the next run. Pinned lines and function definitions
 * are skipped because the source already shows their result.
 */
export function resultHints(
  runSource: readonly string[],
  results: readonly ExecutionLine[],
  current: readonly string[],
  maxLength = 80,
): ResultHint[] {
  const valid = firstChangedLine(runSource, current);
  return results.flatMap((result) => {
    if (result.kind !== 'value' || result.line - 1 >= valid) return [];
    if (result.binding?.kind === 'function') return [];
    const source = current[result.line - 1] ?? '';
    if (parsePin(source)) return [];
    const value = shownValue(result);
    const code = source.slice(0, codeEnd(source)).trim();
    if (!value || value === code) return [];
    const label =
      value.length > maxLength ? `${value.slice(0, maxLength - 1)}…` : value;
    return [{ line: result.line, label: `⇒ ${label}`, tooltip: result.text }];
  });
}

/** The edit that makes a pin show `actual`, keeping one space after `=>`. */
export function pinEdit(line: string, pin: Pin, actual: string): LineEdit {
  const spaced = line[pin.start - 1] === '>' ? ` ${actual}` : actual;
  return { start: pin.start, end: line.length, text: spaced };
}
