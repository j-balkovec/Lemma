const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { execFileSync } = require('node:child_process');
const { runTests } = require('@vscode/test-electron');
const root = path.resolve(__dirname, '..');
const dir = fs.mkdtempSync(path.join('/tmp', 'lemma-portability-'));
const workspace = path.join(dir, 'workspace');
const extensions = path.join(dir, 'extensions');
const profile = path.join(dir, 'profile');
const python = path.join(dir, 'python');
fs.mkdirSync(workspace);
fs.mkdirSync(path.join(workspace, '.vscode'));
fs.writeFileSync(
  path.join(workspace, '.vscode/settings.json'),
  JSON.stringify({ 'lemma.autoRun': 'off' }),
);
fs.writeFileSync(path.join(workspace, 'test.lemma'), '1 + 1\n');
execFileSync(
  process.env.LEMMA_TEST_PYTHON ||
    path.resolve(root, '../../kernel/.venv/bin/python'),
  ['-m', 'venv', '--without-pip', python],
);
const cli =
  '/Applications/Visual Studio Code.app/Contents/Resources/app/bin/code';
execFileSync(
  cli,
  [
    '--user-data-dir',
    profile,
    '--extensions-dir',
    extensions,
    '--install-extension',
    path.join(root, 'dist/lemma-math-0.9.0.vsix'),
    '--force',
  ],
  { stdio: 'inherit' },
);
const installed = fs
  .readdirSync(extensions)
  .find((name) => name.startsWith('lemma-math.lemma-math-'));
if (!installed) throw new Error('VSIX was not installed');
const entry = path.join(extensions, installed, 'dist/extension.js');
const code = fs.readFileSync(entry, 'utf8');
fs.writeFileSync(
  entry,
  code.replace(
    'this.output.appendLine(`Run failed for ${label}: ${message}`);',
    'console.log(`PORTABILITY_USER_ERROR=Lemma run failed: ${message}`); this.output.appendLine(`Run failed for ${label}: ${message}`);',
  ),
);
const env = { ...process.env, LEMMA_REPRO_PATH: path.join(python, 'bin') };
runTests({
  vscodeExecutablePath:
    '/Applications/Visual Studio Code.app/Contents/MacOS/Code',
  extensionDevelopmentPath: path.join(extensions, installed),
  extensionTestsPath: path.join(root, 'scripts/reproduce-portability-test.cjs'),
  extensionTestsEnv: env,
  launchArgs: [
    workspace,
    '--disable-workspace-trust',
    '--skip-welcome',
    '--skip-release-notes',
    '--user-data-dir',
    profile,
    '--extensions-dir',
    extensions,
  ],
})
  .finally(() => fs.rmSync(dir, { recursive: true, force: true }))
  .catch((error) => {
    console.error(error);
    process.exitCode = 1;
  });
