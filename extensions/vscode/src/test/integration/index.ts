import assert from 'node:assert/strict';
import * as vscode from 'vscode';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';

async function eventually(
  check: () => boolean,
  timeout = 10000,
): Promise<void> {
  const started = Date.now();
  while (!check()) {
    if (Date.now() - started > timeout)
      throw new Error('Timed out waiting for editor diagnostics.');
    await new Promise((resolve) => setTimeout(resolve, 50));
  }
}

export async function run(): Promise<void> {
  const extension = vscode.extensions.getExtension('lemma-math.lemma-math');
  assert.ok(extension);
  await extension.activate();
  const document = await vscode.workspace.openTextDocument({
    language: 'lemma',
    content: 'a=3\nf(x,y)=a*x+y\nf(x, ',
  });
  await vscode.window.showTextDocument(document);
  const position = new vscode.Position(2, 5);
  const completions =
    await vscode.commands.executeCommand<vscode.CompletionList>(
      'vscode.executeCompletionItemProvider',
      document.uri,
      position,
    );
  assert.ok(completions?.items.some((item) => item.label === 'sin'));
  assert.ok(completions?.items.some((item) => item.label === 'f'));
  const help = await vscode.commands.executeCommand<vscode.SignatureHelp>(
    'vscode.executeSignatureHelpProvider',
    document.uri,
    position,
  );
  assert.equal(help?.activeParameter, 1);
  assert.equal(help?.signatures[0]?.label, 'f(x, y)');
  const hover = await vscode.commands.executeCommand<vscode.Hover[]>(
    'vscode.executeHoverProvider',
    document.uri,
    new vscode.Position(2, 0),
  );
  assert.ok(hover?.length);
  const definitions = await vscode.commands.executeCommand<
    (vscode.Location | vscode.LocationLink)[]
  >(
    'vscode.executeDefinitionProvider',
    document.uri,
    new vscode.Position(2, 0),
  );
  assert.ok(definitions?.length);
  const symbols = await vscode.commands.executeCommand<vscode.DocumentSymbol[]>(
    'vscode.executeDocumentSymbolProvider',
    document.uri,
  );
  assert.deepEqual(
    symbols?.map((item) => item.name),
    ['a', 'f'],
  );
  const bad = await vscode.workspace.openTextDocument({
    language: 'lemma',
    content: 'θ💥x',
  });
  await vscode.window.showTextDocument(bad);
  await eventually(() =>
    vscode.languages
      .getDiagnostics(bad.uri)
      .some((item) => item.source === 'Lemma'),
  );
  const diagnostic = vscode.languages
    .getDiagnostics(bad.uri)
    .find((item) => item.source === 'Lemma');
  assert.equal(diagnostic?.range.start.character, 1);
  assert.equal(diagnostic?.range.end.character, 3);
  const partial = await vscode.workspace.openTextDocument({
    language: 'lemma',
    content: 'f(x,y)=x+',
  });
  const locals = await vscode.commands.executeCommand<vscode.CompletionList>(
    'vscode.executeCompletionItemProvider',
    partial.uri,
    new vscode.Position(0, 9),
  );
  assert.ok(locals?.items.some((item) => item.label === 'y'));
  const unicode = await vscode.workspace.openTextDocument({
    language: 'lemma',
    content: 'θ=3\nf(θ)=θ+1\nf(θ)',
  });
  const thetaDefinition = await vscode.commands.executeCommand<
    (vscode.Location | vscode.LocationLink)[]
  >('vscode.executeDefinitionProvider', unicode.uri, new vscode.Position(2, 2));
  const theta = thetaDefinition?.[0];
  assert.ok(theta);
  const thetaRange =
    'range' in theta
      ? theta.range
      : (theta.targetSelectionRange ?? theta.targetRange);
  assert.equal(thetaRange.end.character - thetaRange.start.character, 1);
  const runnable = await vscode.workspace.openTextDocument({
    language: 'lemma',
    content: 'a=3\nf(x)=a*x\nf(2)',
  });
  await vscode.window.showTextDocument(runnable);
  await eventually(() =>
    vscode.window.tabGroups.all.some((group) =>
      group.tabs.some(
        (tab) =>
          tab.input instanceof vscode.TabInputWebview &&
          tab.input.viewType.endsWith('lemma.infoview'),
      ),
    ),
  );
  const panels = () =>
    vscode.window.tabGroups.all
      .flatMap((group) => group.tabs)
      .filter(
        (tab) =>
          tab.input instanceof vscode.TabInputWebview &&
          tab.input.viewType.endsWith('lemma.infoview'),
      );
  assert.equal(panels().length, 1);
  assert.notEqual(
    panels()[0]?.group.viewColumn,
    vscode.window.activeTextEditor?.viewColumn,
  );
  await vscode.commands.executeCommand('lemma.openInfoview');
  assert.equal(panels().length, 1);
  const execution = await vscode.commands.executeCommand<{
    lines: {
      line: number;
      kind: string;
      text?: string;
      label?: string;
      binding?: { name: string };
    }[];
  }>('lemma.runFile');
  assert.deepEqual(
    execution?.lines.map((item) => [item.line, item.kind]),
    [
      [1, 'value'],
      [2, 'value'],
      [3, 'value'],
    ],
  );
  assert.equal(execution?.lines[2]?.text, '6');
  assert.equal(execution?.lines[0]?.label, 'DEFINITION');
  assert.equal(execution?.lines[0]?.binding?.name, 'a');
  for (const example of [
    'editor-tour.lemma',
    'linear_system.txt',
    'assumptions.txt',
  ]) {
    const source = readFileSync(
      resolve(extension.extensionPath, '../../kernel/examples', example),
      'utf8',
    );
    const exampleDocument = await vscode.workspace.openTextDocument({
      language: 'lemma',
      content: source,
    });
    await vscode.window.showTextDocument(exampleDocument);
    const result = await vscode.commands.executeCommand<{
      lines: { kind: string }[];
    }>('lemma.runFile');
    assert.ok(result?.lines.length, `${example} should produce results`);
    console.log(
      `${example}: ${result.lines.length} lines, ${result.lines.filter((line) => line.kind === 'error').length} errors`,
    );
  }
  const erroneous = await vscode.workspace.openTextDocument({
    language: 'lemma',
    content: 'x^',
  });
  await vscode.window.showTextDocument(erroneous);
  const errorResult = await vscode.commands.executeCommand<{
    lines: { kind: string }[];
  }>('lemma.runFile');
  assert.equal(errorResult?.lines[0]?.kind, 'error');
  await vscode.window.showTextDocument(runnable);
  const configuration = vscode.workspace.getConfiguration('lemma');
  const previousPython =
    configuration.inspect<string>('pythonPath')?.workspaceValue;
  try {
    for (const badPython of [
      '/definitely/missing/lemma-python',
      resolve(extension.extensionPath, '../../kernel/.venv/pyvenv.cfg'),
    ]) {
      await configuration.update(
        'pythonPath',
        badPython,
        vscode.ConfigurationTarget.Workspace,
      );
      const failed = await vscode.commands.executeCommand('lemma.runFile');
      assert.equal(failed, undefined, `${badPython} must fail cleanly`);
    }
  } finally {
    await configuration.update(
      'pythonPath',
      previousPython,
      vscode.ConfigurationTarget.Workspace,
    );
  }
  const inspectorFocused = await vscode.commands.executeCommand<boolean>(
    'lemma.focusInspector',
  );
  assert.equal(inspectorFocused, true);
  console.log(
    'VS Code integration: language features, Unicode diagnostics, active-buffer execution and inspector focus passed.',
  );
  await vscode.commands.executeCommand('workbench.action.closeAllEditors');
}
