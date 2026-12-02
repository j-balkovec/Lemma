const fs = require('node:fs');
const path = require('node:path');
const os = require('node:os');
const { execFileSync } = require('node:child_process');
const { runTests } = require('@vscode/test-electron');
const root = path.resolve(__dirname, '..');
const temporary = fs.mkdtempSync(
  path.join(
    process.platform === 'darwin' ? '/tmp' : os.tmpdir(),
    'lemma-portable-',
  ),
);
const workspace = path.join(temporary, 'workspace');
const user = path.join(temporary, 'user');
const environment = path.join(temporary, 'empty-python');
const python =
  process.env.LEMMA_TEST_PYTHON ||
  path.resolve(root, '../../kernel/.venv/bin/python');
fs.mkdirSync(path.join(workspace, '.vscode'), { recursive: true });
fs.writeFileSync(
  path.join(workspace, '.vscode/settings.json'),
  JSON.stringify({ 'lemma.autoRun': 'off' }),
);
fs.writeFileSync(path.join(workspace, 'portable.lemma'), '1 + 1\n');
execFileSync(python, ['-m', 'venv', '--without-pip', environment]);
const options = {
  extensionDevelopmentPath: root,
  extensionTestsPath: path.join(root, 'dist/test/integration/portability.js'),
  extensionTestsEnv: {
    LEMMA_PORTABLE_BIN: path.join(
      environment,
      process.platform === 'win32' ? 'Scripts' : 'bin',
    ),
    LEMMA_ENV_PYTHON: python,
  },
  launchArgs: [
    workspace,
    '--disable-extensions',
    '--disable-workspace-trust',
    '--skip-welcome',
    '--skip-release-notes',
    '--user-data-dir',
    user,
    '--extensions-dir',
    path.join(temporary, 'extensions'),
  ],
};
const installed = '/Applications/Visual Studio Code.app/Contents/MacOS/Code';
if (process.env.VSCODE_EXECUTABLE_PATH)
  options.vscodeExecutablePath = process.env.VSCODE_EXECUTABLE_PATH;
else if (fs.existsSync(installed)) options.vscodeExecutablePath = installed;
runTests(options)
  .catch((error) => {
    console.error(error);
    process.exitCode = 1;
  })
  .finally(() => fs.rmSync(temporary, { recursive: true, force: true }));
