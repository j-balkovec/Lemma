import assert from 'node:assert/strict';
import * as vscode from 'vscode';
import {
  chmodSync,
  existsSync,
  mkdtempSync,
  readFileSync,
  rmSync,
  writeFileSync,
} from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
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
  assert.ok(completions?.items.some((item) => item.label === 'Sin'));
  assert.ok(completions?.items.some((item) => item.label === 'Det'));
  assert.ok(completions?.items.some((item) => item.label === 'Trace'));
  assert.ok(completions?.items.some((item) => item.label === 'Inverse'));
  assert.ok(completions?.items.some((item) => item.label === 'Rank'));
  assert.ok(completions?.items.some((item) => item.label === 'Adjugate'));
  assert.ok(completions?.items.some((item) => item.label === 'Eigenvectors'));
  assert.ok(completions?.items.some((item) => item.label === 'Eigenvalues'));
  assert.ok(completions?.items.some((item) => item.label === 'ColumnSpace'));
  assert.ok(completions?.items.some((item) => item.label === 'NullSpace'));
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
  const detDocument = await vscode.workspace.openTextDocument({
    language: 'lemma',
    content:
      'Det(Matrix([[1]]))\nTrace(Matrix([[1]]))\nInverse(Matrix([[1]]))\nRank(Matrix([[1]]))',
  });
  await vscode.window.showTextDocument(detDocument);
  const detHover = await vscode.commands.executeCommand<vscode.Hover[]>(
    'vscode.executeHoverProvider',
    detDocument.uri,
    new vscode.Position(0, 1),
  );
  assert.ok(
    detHover?.some((item) =>
      item.contents.some((content) =>
        (typeof content === 'string' ? content : content.value).includes('Det'),
      ),
    ),
  );
  const traceHover = await vscode.commands.executeCommand<vscode.Hover[]>(
    'vscode.executeHoverProvider',
    detDocument.uri,
    new vscode.Position(1, 1),
  );
  assert.ok(
    traceHover?.some((item) =>
      item.contents.some((content) =>
        (typeof content === 'string' ? content : content.value).includes(
          'Trace',
        ),
      ),
    ),
  );
  const inverseHover = await vscode.commands.executeCommand<vscode.Hover[]>(
    'vscode.executeHoverProvider',
    detDocument.uri,
    new vscode.Position(2, 1),
  );
  assert.ok(
    inverseHover?.some((item) =>
      item.contents.some((content) =>
        (typeof content === 'string' ? content : content.value).includes(
          'Inverse',
        ),
      ),
    ),
  );
  const rankHover = await vscode.commands.executeCommand<vscode.Hover[]>(
    'vscode.executeHoverProvider',
    detDocument.uri,
    new vscode.Position(3, 1),
  );
  assert.ok(
    rankHover?.some((item) =>
      item.contents.some((content) =>
        (typeof content === 'string' ? content : content.value).includes(
          'Rank',
        ),
      ),
    ),
  );
  const nullspaceDocument = await vscode.workspace.openTextDocument({
    language: 'lemma',
    content: 'NullSpace(Matrix([[1]]))',
  });
  await vscode.window.showTextDocument(nullspaceDocument);
  const nullspaceHover = await vscode.commands.executeCommand<vscode.Hover[]>(
    'vscode.executeHoverProvider',
    nullspaceDocument.uri,
    new vscode.Position(0, 1),
  );
  assert.ok(
    nullspaceHover?.some((item) =>
      item.contents.some((content) =>
        (typeof content === 'string' ? content : content.value).includes(
          'NullSpace',
        ),
      ),
    ),
  );
  const columnspaceDocument = await vscode.workspace.openTextDocument({
    language: 'lemma',
    content: 'ColumnSpace(Matrix([[1]]))',
  });
  await vscode.window.showTextDocument(columnspaceDocument);
  const columnspaceHover = await vscode.commands.executeCommand<vscode.Hover[]>(
    'vscode.executeHoverProvider',
    columnspaceDocument.uri,
    new vscode.Position(0, 1),
  );
  assert.ok(
    columnspaceHover?.some((item) =>
      item.contents.some((content) =>
        (typeof content === 'string' ? content : content.value).includes(
          'ColumnSpace',
        ),
      ),
    ),
  );
  const eigenvaluesDocument = await vscode.workspace.openTextDocument({
    language: 'lemma',
    content: 'Eigenvalues(Matrix([[1]]))',
  });
  await vscode.window.showTextDocument(eigenvaluesDocument);
  const eigenvaluesHover = await vscode.commands.executeCommand<vscode.Hover[]>(
    'vscode.executeHoverProvider',
    eigenvaluesDocument.uri,
    new vscode.Position(0, 1),
  );
  assert.ok(
    eigenvaluesHover?.some((item) =>
      item.contents.some((content) =>
        (typeof content === 'string' ? content : content.value).includes(
          'Eigenvalues',
        ),
      ),
    ),
  );
  const eigenvectorsDocument = await vscode.workspace.openTextDocument({
    language: 'lemma',
    content: 'Eigenvectors(Matrix([[1]]))',
  });
  await vscode.window.showTextDocument(eigenvectorsDocument);
  const eigenvectorsHover = await vscode.commands.executeCommand<
    vscode.Hover[]
  >(
    'vscode.executeHoverProvider',
    eigenvectorsDocument.uri,
    new vscode.Position(0, 1),
  );
  assert.ok(
    eigenvectorsHover?.some((item) =>
      item.contents.some((content) =>
        (typeof content === 'string' ? content : content.value).includes(
          'Eigenvectors',
        ),
      ),
    ),
  );
  const adjugateDocument = await vscode.workspace.openTextDocument({
    language: 'lemma',
    content: 'Adjugate(Matrix([[1]]))',
  });
  await vscode.window.showTextDocument(adjugateDocument);
  const adjugateHover = await vscode.commands.executeCommand<vscode.Hover[]>(
    'vscode.executeHoverProvider',
    adjugateDocument.uri,
    new vscode.Position(0, 1),
  );
  assert.ok(
    adjugateHover?.some((item) =>
      item.contents.some((content) =>
        (typeof content === 'string' ? content : content.value).includes(
          'Adjugate',
        ),
      ),
    ),
  );
  await vscode.window.showTextDocument(document);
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
  for (const example of ['editor-tour.lemma']) {
    const source = readFileSync(
      resolve(extension.extensionPath, '../../docs/examples', example),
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
  await eventually(() =>
    vscode.languages
      .getDiagnostics(erroneous.uri)
      .some((item) => item.source === 'Lemma'),
  );
  assert.equal(
    vscode.languages
      .getDiagnostics(erroneous.uri)
      .filter((item) => item.source === 'lemma-run').length,
    0,
  );
  const runtimeDocument = await vscode.workspace.openTextDocument({
    language: 'lemma',
    content: '1/0',
  });
  const runtimeEditor = await vscode.window.showTextDocument(runtimeDocument);
  await vscode.commands.executeCommand('lemma.runFile');
  await eventually(() =>
    vscode.languages
      .getDiagnostics(runtimeDocument.uri)
      .some((item) => item.source === 'lemma-run'),
  );
  await runtimeEditor.edit((edit) =>
    edit.replace(new vscode.Range(0, 0, 0, 3), '1/1'),
  );
  await vscode.commands.executeCommand('lemma.runFile');
  assert.equal(
    vscode.languages
      .getDiagnostics(runtimeDocument.uri)
      .filter((item) => item.source === 'lemma-run').length,
    0,
  );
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
  const directory = mkdtempSync(join(tmpdir(), 'lemma-runs-'));
  const log = join(directory, 'runs');
  const workers = join(directory, 'workers');
  const fake = join(directory, 'python');
  const python =
    process.env['LEMMA_TEST_PYTHON'] ??
    resolve(extension.extensionPath, '../../kernel/.venv/bin/python');
  writeFileSync(
    fake,
    `#!${python}\nimport hashlib,json,sys,time\nif '-c' in sys.argv:\n print(sys.version.split()[0]); sys.exit(0)\nfirst=True\nfor raw in sys.stdin:\n request=json.loads(raw)\n if request['method']=='run':\n  if first:\n   with open(${JSON.stringify(workers)},'a') as f: f.write('start\\n')\n  first=False\n  with open(${JSON.stringify(log)},'a') as f: f.write(request['source']+'\\n')\n  if 'slow' in request['source']: time.sleep(20)\n  for n,_ in enumerate(request['source'].split('\\n'),1):\n   print(json.dumps({'protocol':1,'id':request['id'],'event':'line-start','line':n}),flush=True)\n   print(json.dumps({'protocol':1,'id':request['id'],'event':'line','line':n,'result':None}),flush=True)\n  reply={'complete':True,'revision':hashlib.sha256(request['source'].encode()).hexdigest()}\n else: reply={'symbols':[],'diagnostics':[]}\n print(json.dumps({'protocol':1,'id':request['id'],**reply}),flush=True)\n`,
  );
  chmodSync(fake, 0o755);
  const priorMode = configuration.inspect<string>('autoRun')?.workspaceValue;
  const priorDelay =
    configuration.inspect<number>('autoRunDelay')?.workspaceValue;
  try {
    await configuration.update(
      'pythonPath',
      fake,
      vscode.ConfigurationTarget.Workspace,
    );
    await configuration.update(
      'autoRun',
      'onType',
      vscode.ConfigurationTarget.Workspace,
    );
    await configuration.update(
      'autoRunDelay',
      200,
      vscode.ConfigurationTarget.Workspace,
    );
    const target = await vscode.workspace.openTextDocument({
      language: 'lemma',
      content: 'a=1',
    });
    const editor = await vscode.window.showTextDocument(target);
    await editor.edit((edit) => edit.insert(new vscode.Position(0, 3), ' '));
    await editor.edit((edit) => edit.insert(new vscode.Position(0, 4), ' '));
    await eventually(
      () =>
        existsSync(log) &&
        readFileSync(log, 'utf8').split('\n').filter(Boolean).length === 1,
    );
    await new Promise((resolve) => setTimeout(resolve, 350));
    assert.equal(
      readFileSync(log, 'utf8').split('\n').filter(Boolean).length,
      1,
    );
    await configuration.update(
      'autoRun',
      'off',
      vscode.ConfigurationTarget.Workspace,
    );
    const before = existsSync(workers)
      ? readFileSync(workers, 'utf8').split('\n').filter(Boolean).length
      : 0;
    assert.ok(await vscode.commands.executeCommand('lemma.runFile'));
    assert.ok(await vscode.commands.executeCommand('lemma.runFile'));
    assert.equal(
      readFileSync(workers, 'utf8').split('\n').filter(Boolean).length,
      before + 1,
    );
    await editor.edit((edit) =>
      edit.replace(
        new vscode.Range(0, 0, 0, target.lineAt(0).text.length),
        'slow',
      ),
    );
    const oldRun = vscode.commands.executeCommand('lemma.runFile');
    await eventually(() => readFileSync(log, 'utf8').includes('slow'));
    await editor.edit((edit) =>
      edit.replace(
        new vscode.Range(0, 0, 0, target.lineAt(0).text.length),
        'newer',
      ),
    );
    const newer = await vscode.commands.executeCommand('lemma.runFile');
    assert.equal(await oldRun, undefined);
    assert.ok(newer);
  } finally {
    await configuration.update(
      'autoRun',
      priorMode,
      vscode.ConfigurationTarget.Workspace,
    );
    await configuration.update(
      'autoRunDelay',
      priorDelay,
      vscode.ConfigurationTarget.Workspace,
    );
    await configuration.update(
      'pythonPath',
      previousPython,
      vscode.ConfigurationTarget.Workspace,
    );
    rmSync(directory, { recursive: true, force: true });
  }
  const assisted = await vscode.workspace.openTextDocument({
    language: 'lemma',
    content:
      'M = Matrix([[1,2],[3,4]])\nM * M\nx**2\n1/3 + 1/2 # => 1/2\nb = 2 # =>\nb^2',
  });
  await vscode.window.showTextDocument(assisted);
  await vscode.commands.executeCommand('lemma.runFile');
  const sources = (): (string | undefined)[] =>
    vscode.languages.getDiagnostics(assisted.uri).map((item) => item.source);
  await eventually(
    () =>
      sources().includes('lemma-run') &&
      sources().includes('Lemma') &&
      sources().filter((source) => source === 'lemma-pin').length === 2,
  );
  const titles = async (line: number): Promise<string[]> =>
    (
      (await vscode.commands.executeCommand<vscode.CodeAction[]>(
        'vscode.executeCodeActionProvider',
        assisted.uri,
        assisted.lineAt(line).range,
      )) ?? []
    ).map((action) => action.title);
  // Other installed extensions (such as built-in AI actions) may add entries.
  assert.deepEqual(
    (await titles(1)).filter((title) => title.startsWith('Use ')),
    ['Use @ for the matrix product', 'Use .* for entrywise multiplication'],
  );
  assert.ok((await titles(2)).includes('Use ^ for powers'));
  assert.ok((await titles(3)).includes('Update pin to the current result'));
  const hints =
    (await vscode.commands.executeCommand<vscode.InlayHint[]>(
      'vscode.executeInlayHintProvider',
      assisted.uri,
      new vscode.Range(0, 0, assisted.lineCount, 0),
    )) ?? [];
  const hintText = (hint: vscode.InlayHint): string =>
    typeof hint.label === 'string'
      ? hint.label
      : hint.label.map((part) => part.value).join('');
  assert.deepEqual(
    hints.map((hint) => [hint.position.line, hintText(hint)]),
    [
      [0, '⇒ Matrix([[1, 2], [3, 4]])'],
      [5, '⇒ 4'],
    ],
  );
  assert.equal(await vscode.commands.executeCommand('lemma.updatePins'), 2);
  assert.equal(assisted.lineAt(3).text, '1/3 + 1/2 # => 5/6');
  assert.equal(assisted.lineAt(4).text, 'b = 2 # => b = 2');
  console.log(
    'VS Code integration: language features, Unicode diagnostics, active-buffer execution and Infoview passed.',
  );
  await vscode.commands.executeCommand('workbench.action.closeAllEditors');
}
