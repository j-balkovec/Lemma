import assert from 'node:assert/strict';
import * as vscode from 'vscode';
import { existsSync, writeFileSync } from 'node:fs';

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
  assert.ok(completions?.items.some((item) => item.label === 'plot'));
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
  await vscode.commands.executeCommand('lemma.newNotebook');
  const notebook = vscode.window.activeNotebookEditor?.notebook;
  assert.ok(notebook);
  assert.equal(notebook.notebookType, 'jupyter-notebook');
  assert.equal(notebook.metadata['metadata']?.kernelspec?.name, 'lemma');
  const edit = new vscode.WorkspaceEdit();
  edit.set(notebook.uri, [
    vscode.NotebookEdit.replaceCells(
      new vscode.NotebookRange(0, notebook.cellCount),
      [
        new vscode.NotebookCellData(
          vscode.NotebookCellKind.Code,
          'notebookFunction(t)=t^2',
          'lemma',
        ),
        new vscode.NotebookCellData(
          vscode.NotebookCellKind.Code,
          'notebookF',
          'lemma',
        ),
      ],
    ),
  ]);
  await vscode.workspace.applyEdit(edit);
  const cell = notebook.cellAt(1).document;
  const cellCompletion =
    await vscode.commands.executeCommand<vscode.CompletionList>(
      'vscode.executeCompletionItemProvider',
      cell.uri,
      new vscode.Position(0, 9),
    );
  assert.ok(
    cellCompletion?.items.some((item) => item.label === 'notebookFunction'),
  );
  console.log(
    'VS Code integration: completion, signature, hover, definitions, symbols, Unicode diagnostics and partial locals passed.',
  );
  if (process.env['LEMMA_RENDER_FIXTURE'])
    await renderFixture(process.env['LEMMA_RENDER_FIXTURE']);
  await vscode.commands.executeCommand('workbench.action.closeAllEditors');
}

/** Exercise generated host bundles in VS Code's real notebook output iframe. */
async function renderFixture(path: string): Promise<void> {
  const notebook = await vscode.workspace.openNotebookDocument(
    vscode.Uri.file(path),
  );
  await vscode.window.showNotebookDocument(notebook);
  await vscode.commands.executeCommand('workbench.action.closeSidebar');
  await vscode.commands.executeCommand('workbench.action.closeAuxiliaryBar');
  await vscode.commands.executeCommand('workbench.action.closePanel');
  const ready = process.env['LEMMA_RENDER_READY'];
  const done = process.env['LEMMA_RENDER_DONE'];
  assert.ok(ready && done);
  writeFileSync(ready, 'ready');
  await eventually(() => existsSync(done), 60000);
}
