import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { test } from 'node:test';
import { runInNewContext } from 'node:vm';

test('packaged webview runs without CommonJS and signals readiness', () => {
  const script = readFileSync(
    resolve(__dirname, '../../webview/inspector.js'),
    'utf8',
  );
  const messages: unknown[] = [];
  const listeners: Record<string, unknown> = {};
  runInNewContext(script.replace(/^export\s*\{\s*\};?\s*$/m, ''), {
    acquireVsCodeApi: () => ({
      postMessage: (message: unknown) => messages.push(message),
    }),
    document: { getElementById: () => null },
    window: {
      addEventListener: (name: string, listener: unknown) => {
        listeners[name] = listener;
      },
    },
  });
  assert.ok(listeners['message']);
  assert.equal(JSON.stringify(messages), JSON.stringify([{ type: 'ready' }]));
});

test('Infoview shows only bindings in scope and dims shadowed values', () => {
  class Element {
    textContent = '';
    innerHTML = '';
    className = '';
    title = '';
    style: Record<string, string> = {};
    children: Element[] = [];
    append(...children: Element[]): void {
      this.children.push(...children);
    }
    replaceChildren(): void {
      this.children = [];
    }
    setAttribute(): void {}
    addEventListener(): void {}
  }
  const app = new Element();
  let listener: ((event: unknown) => void) | undefined;
  const script = readFileSync(
    resolve(__dirname, '../../webview/infoview.js'),
    'utf8',
  );
  runInNewContext(script.replace(/^export\s*\{\s*\};?\s*$/m, ''), {
    acquireVsCodeApi: () => ({ postMessage: () => {} }),
    document: { getElementById: () => app, createElement: () => new Element() },
    window: {
      addEventListener: (_: string, callback: (event: unknown) => void) => {
        listener = callback;
      },
    },
  });
  const line = (number: number, name: string, value: string) => ({
    line: number,
    source: `${name}=${value}`,
    kind: 'value',
    name,
    text: `${name} = ${value}`,
    latex: value,
    label: 'DEFINITION',
    binding: { name, kind: 'value', text: value, latex: value, line: number },
  });
  assert.ok(listener);
  listener({
    data: {
      type: 'state',
      state: {
        document: 'test.lemma',
        line: 2,
        status: 'ready',
        message: 'done',
        lines: [line(1, 'a', '1'), line(2, 'a', '2'), line(3, 'b', '3')],
      },
    },
  });
  const nodes = app.children;
  assert.equal(nodes[0]?.textContent, 'test.lemma:2');
  const scope = nodes
    .slice(nodes.findIndex((item) => item.textContent === 'In scope') + 1, -1)
    .filter((item) =>
      item.children.some((child) => child.textContent.startsWith('a =')),
    );
  assert.equal(scope.length, 2);
  assert.equal(scope[0]?.style['opacity'], '0.5');
  assert.equal(scope[1]?.style['opacity'], undefined);
  assert.equal(
    nodes.some((item) =>
      item.children.some((child) => child.textContent.startsWith('b =')),
    ),
    false,
  );
});
