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
