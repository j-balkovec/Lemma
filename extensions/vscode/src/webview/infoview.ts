import type { ExecutionLine } from '../model';
interface State {
  document: string;
  message: string;
  status: string;
  line: number;
  lines: ExecutionLine[];
}
interface Api {
  postMessage(value: unknown): void;
}
interface Katex {
  renderToString(
    source: string,
    options: { displayMode: boolean; throwOnError: boolean; trust: boolean },
  ): string;
}
declare function acquireVsCodeApi(): Api;
declare global {
  interface Window {
    katex?: Katex;
  }
}
const vscode = acquireVsCodeApi();
const app = document.getElementById('app');
window.addEventListener('message', (event: MessageEvent<unknown>) => {
  const message = event.data as { type?: string; state?: State };
  if (
    message?.type === 'state' &&
    message.state &&
    Array.isArray(message.state.lines)
  )
    render(message.state);
});
vscode.postMessage({ type: 'ready' });
function button(text: string, line: number): HTMLButtonElement {
  const element = document.createElement('button');
  element.type = 'button';
  element.textContent = text;
  element.addEventListener('click', () =>
    vscode.postMessage({ type: 'revealLine', line }),
  );
  return element;
}
function math(text: string, latex: string): HTMLElement {
  const value = document.createElement('span');
  try {
    if (window.katex)
      value.innerHTML = window.katex.renderToString(latex, {
        displayMode: false,
        throwOnError: true,
        trust: false,
      });
    else value.textContent = text;
  } catch {
    value.textContent = text;
  }
  value.setAttribute('aria-label', text);
  return value;
}
function result(line: ExecutionLine): HTMLElement {
  const row = document.createElement('article');
  row.className = 'result';
  const tag = button(line.label ?? 'EVALUATE', line.line);
  tag.className = 'source';
  tag.title = line.source;
  row.append(tag);
  if (line.kind === 'value') row.append(math(line.text, line.latex));
  else if (line.kind === 'text') {
    const text = document.createElement('span');
    text.textContent = line.text;
    row.append(text);
  } else {
    const error = document.createElement('p');
    error.className = 'error-message';
    error.textContent = line.error.message;
    const hint = document.createElement('p');
    hint.className = 'suggestion';
    hint.textContent = line.error.suggestion;
    row.append(error, hint);
  }
  return row;
}
function render(state: State): void {
  if (!app) return;
  app.replaceChildren();
  const header = document.createElement('strong');
  header.textContent = `${state.document}:${state.line}`;
  app.append(header);
  const status = document.createElement('p');
  status.className = `status ${state.status}`;
  status.textContent = state.message;
  app.append(status);
  const heading = (text: string) => {
    const node = document.createElement('h3');
    node.textContent = text;
    app.append(node);
  };
  heading('Line result');
  const current = state.lines.find((item) => item.line === state.line);
  if (current) app.append(result(current));
  else {
    const empty = document.createElement('p');
    empty.textContent = 'No result';
    app.append(empty);
  }
  heading('In scope');
  const bindings = state.lines
    .filter((item) => item.line <= state.line && item.binding)
    .map((item) => item.binding!);
  for (const [index, binding] of bindings.entries()) {
    const row = document.createElement('div');
    if (bindings.slice(index + 1).some((other) => other.name === binding.name))
      row.style.opacity = '0.5';
    const safeName = binding.name.replace(/_/g, '\\_');
    row.append(
      math(
        `${binding.name} = ${binding.text}`,
        `\\mathrm{${safeName}} = ${binding.latex}`,
      ),
      button(`↗ ${binding.line}`, binding.line),
    );
    app.append(row);
  }
  const all = document.createElement('details');
  const summary = document.createElement('summary');
  summary.textContent = 'All results';
  all.append(summary);
  for (const line of state.lines) all.append(result(line));
  app.append(all);
}
