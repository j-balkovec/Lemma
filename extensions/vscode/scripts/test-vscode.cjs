const path = require('node:path');
const fs = require('node:fs');
const { runTests } = require('@vscode/test-electron');
const root = path.resolve(__dirname, '..');
const installed = [
  '/Applications/Visual Studio Code.app/Contents/MacOS/Code',
  '/Applications/Visual Studio Code.app/Contents/MacOS/Electron',
].find((item) => fs.existsSync(item));
const options = {
  extensionDevelopmentPath: root,
  extensionTestsPath: path.join(root, 'dist/test/integration/index.js'),
  launchArgs: [
    path.resolve(root, '../..'),
    '--disable-extensions',
    '--skip-welcome',
    '--skip-release-notes',
    '--disable-workspace-trust',
    '--user-data-dir',
    path.join(root, '.vscode-test/user'),
    '--extensions-dir',
    path.join(root, '.vscode-test/extensions'),
  ],
};
if (process.env.VSCODE_EXECUTABLE_PATH)
  options.vscodeExecutablePath = process.env.VSCODE_EXECUTABLE_PATH;
else if (installed) options.vscodeExecutablePath = installed;
runTests(options).catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
