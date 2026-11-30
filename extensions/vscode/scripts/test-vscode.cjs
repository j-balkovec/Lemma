const path = require('node:path');
const fs = require('node:fs');
const os = require('node:os');
const { runTests } = require('@vscode/test-electron');
const root = path.resolve(__dirname, '..');
const installed = [
  '/Applications/Visual Studio Code.app/Contents/MacOS/Code',
  '/Applications/Visual Studio Code.app/Contents/MacOS/Electron',
].find((item) => fs.existsSync(item));
const workspace = fs.mkdtempSync(
  path.join(
    process.platform === 'darwin' ? '/tmp' : os.tmpdir(),
    'lemma-vscode-test-',
  ),
);
fs.mkdirSync(path.join(workspace, '.vscode'));
fs.writeFileSync(
  path.join(workspace, '.vscode/settings.json'),
  JSON.stringify({
    'lemma.autoRun': 'off',
    'lemma.pythonPath':
      process.env.LEMMA_TEST_PYTHON ||
      path.resolve(root, '../../kernel/.venv/bin/python'),
  }),
);
const userDir = path.join(workspace, 'user');
fs.mkdirSync(path.join(userDir, 'User'), { recursive: true });
fs.writeFileSync(
  path.join(userDir, 'User/settings.json'),
  JSON.stringify({ 'security.workspace.trust.startupPrompt': 'never' }),
);
const options = {
  extensionDevelopmentPath: root,
  extensionTestsPath: path.join(root, 'dist/test/integration/index.js'),
  launchArgs: [
    workspace,
    '--disable-extensions',
    '--skip-welcome',
    '--skip-release-notes',
    '--disable-workspace-trust',
    '--user-data-dir',
    userDir,
    '--extensions-dir',
    path.join(root, '.vscode-test/extensions'),
  ],
};
if (process.env.VSCODE_EXECUTABLE_PATH)
  options.vscodeExecutablePath = process.env.VSCODE_EXECUTABLE_PATH;
else if (installed) options.vscodeExecutablePath = installed;
runTests(options)
  .catch((error) => {
    console.error(error);
    process.exitCode = 1;
  })
  .finally(() => fs.rmSync(workspace, { recursive: true, force: true }));
