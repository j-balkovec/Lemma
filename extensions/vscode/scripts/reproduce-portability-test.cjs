const vscode = require('vscode');
const assert = require('node:assert/strict');
const path = require('node:path');
exports.run = async () => {
  process.env.PATH = process.env.LEMMA_REPRO_PATH;
  const messages = [];
  const original = vscode.window.showErrorMessage;
  vscode.window.showErrorMessage = (message) => {
    messages.push(message);
    return Promise.resolve(undefined);
  };
  try {
    await vscode.extensions.getExtension('lemma-math.lemma-math').activate();
    console.log('TRUST=' + vscode.workspace.isTrusted);
    assert.equal(
      vscode.workspace.getConfiguration('lemma').get('pythonPath'),
      '',
    );
    const document = await vscode.workspace.openTextDocument(
      vscode.Uri.file(
        path.join(
          vscode.workspace.workspaceFolders[0].uri.fsPath,
          'test.lemma',
        ),
      ),
    );
    await vscode.window.showTextDocument(document);
    console.log(
      'DOCUMENT=' +
        document.languageId +
        ' ACTIVE=' +
        vscode.window.activeTextEditor?.document.uri,
    );
    console.log('TEST_PATH=' + process.env.PATH);
    console.log(
      'RUN_RESULT=' +
        JSON.stringify(await vscode.commands.executeCommand('lemma.runFile')),
    );
    await new Promise((resolve) => setTimeout(resolve, 2000));
    console.log('PORTABILITY_USER_ERROR=' + JSON.stringify(messages));
  } finally {
    vscode.window.showErrorMessage = original;
  }
};
