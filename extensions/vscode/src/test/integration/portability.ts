import assert from 'node:assert/strict';
import { existsSync } from 'node:fs';
import { join } from 'node:path';
import * as vscode from 'vscode';
import type { ExecutionSnapshot } from '../../model';

export async function run(): Promise<void> {
  const bin = process.env['LEMMA_PORTABLE_BIN'];
  const configured = process.env['LEMMA_ENV_PYTHON'];
  assert.ok(bin && configured);
  process.env.PATH = bin;
  const folder = vscode.workspace.workspaceFolders?.[0];
  assert.ok(folder);
  assert.equal(existsSync(join(folder.uri.fsPath, '.venv')), false);
  assert.equal(existsSync(join(folder.uri.fsPath, 'kernel/.venv')), false);
  const settings = vscode.workspace.getConfiguration('lemma');
  assert.equal(settings.get('pythonPath'), '');
  const document = await vscode.workspace.openTextDocument(
    vscode.Uri.file(join(folder.uri.fsPath, 'portable.lemma')),
  );
  await vscode.window.showTextDocument(document);
  await vscode.extensions.getExtension('lemma-math.lemma-math')?.activate();
  const bundled =
    await vscode.commands.executeCommand<ExecutionSnapshot>('lemma.runFile');
  assert.equal(bundled?.lines[0]?.kind, 'value');
  if (bundled?.lines[0]?.kind === 'value')
    assert.equal(bundled.lines[0].text, '2');
  assert.deepEqual(bundled?.backend, { source: 'bundled', version: '1.14.0' });
  await settings.update(
    'pythonPath',
    configured,
    vscode.ConfigurationTarget.Workspace,
  );
  const own =
    await vscode.commands.executeCommand<ExecutionSnapshot>('lemma.runFile');
  assert.equal(own?.lines[0]?.kind, 'value');
  assert.deepEqual(own?.backend, { source: 'environment', version: '1.14.0' });
}
