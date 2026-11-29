import type { ExecutionLine } from '../model';

interface InspectorState {
  document: string;
  status: 'idle' | 'running' | 'ready' | 'stale' | 'error';
  message: string;
  lines: ExecutionLine[];
}

interface VsCodeApi {
  getState(): unknown;
  postMessage(message: unknown): void;
  setState(state: unknown): void;
}

interface KatexApi {
  renderToString(
    source: string,
    options: { displayMode: boolean; throwOnError: boolean; trust: boolean },
  ): string;
}

declare function acquireVsCodeApi(): VsCodeApi;

declare global {
  interface Window {
    katex?: KatexApi;
  }
}

const vscode = acquireVsCodeApi();
const app = document.getElementById('app');

window.addEventListener('message', (event: MessageEvent<unknown>) => {
  if (
    typeof event.data === 'object' &&
    event.data !== null &&
    'type' in event.data &&
    event.data.type === 'state' &&
    'state' in event.data
  )
    render(event.data.state);
});

vscode.postMessage({ type: 'ready' });

function render(value: unknown): void {
  if (!app || !isState(value)) return;
  vscode.setState(value);
  app.replaceChildren();

  const header = document.createElement('header');
  const title = document.createElement('strong');
  title.textContent = value.document || 'Lemma Inspector';
  const run = document.createElement('button');
  run.type = 'button';
  run.textContent = value.status === 'running' ? 'Running…' : 'Run File';
  run.disabled = value.status === 'running' || !value.document;
  run.addEventListener('click', () => vscode.postMessage({ type: 'run' }));
  header.append(title, run);
  app.append(header);

  const status = document.createElement('p');
  status.className = `status ${value.status}`;
  status.textContent = value.message;
  app.append(status);

  if (value.lines.length === 0) return;
  const results = document.createElement('section');
  results.setAttribute('aria-label', 'Latest run');
  for (const line of value.lines) results.append(createLine(line));
  app.append(results);
}

function createLine(line: ExecutionLine): HTMLElement {
  const article = document.createElement('article');
  article.className = `result ${line.kind}`;

  const source = document.createElement('button');
  source.className = 'source';
  source.type = 'button';
  source.title = `Go to line ${line.line}`;
  source.addEventListener('click', () =>
    vscode.postMessage({ type: 'revealLine', line: line.line }),
  );
  const lineNumber = document.createElement('span');
  lineNumber.className = 'line-number';
  lineNumber.textContent = String(line.line);
  const code = document.createElement('code');
  code.textContent = line.source;
  source.append(lineNumber, code);
  article.append(source);

  if (line.kind === 'error') {
    const message = document.createElement('p');
    message.className = 'error-message';
    message.textContent = line.error.message;
    const suggestion = document.createElement('p');
    suggestion.className = 'suggestion';
    suggestion.textContent = line.error.suggestion;
    article.append(message, suggestion);
  } else if (line.kind === 'value') {
    if (line.name) {
      const name = document.createElement('strong');
      name.className = 'binding-name';
      name.textContent = line.name;
      article.append(name);
    }
    const value = document.createElement('div');
    value.className = 'value';
    if (window.katex) {
      try {
        value.innerHTML = window.katex.renderToString(line.latex, {
          displayMode: true,
          throwOnError: false,
          trust: false,
        });
      } catch {
        value.textContent = line.text;
      }
    } else value.textContent = line.text;
    value.setAttribute('aria-label', line.text);
    article.append(value);
  } else {
    const output = document.createElement('pre');
    output.textContent = line.text;
    article.append(output);
  }
  return article;
}

function isState(value: unknown): value is InspectorState {
  return (
    typeof value === 'object' &&
    value !== null &&
    'document' in value &&
    typeof value.document === 'string' &&
    'status' in value &&
    ['idle', 'running', 'ready', 'stale', 'error'].includes(
      String(value.status),
    ) &&
    'message' in value &&
    typeof value.message === 'string' &&
    'lines' in value &&
    Array.isArray(value.lines)
  );
}
