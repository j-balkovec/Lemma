const fs = require('node:fs');
const path = require('node:path');
const { execFileSync } = require('node:child_process');
const root = path.resolve(__dirname, '..');
const output = path.join(root, 'dist/browser');
execFileSync(
  path.join(root, 'node_modules/.bin/tsc'),
  [
    '-p',
    path.join(root, 'tsconfig.json'),
    '--module',
    'ES2022',
    '--moduleResolution',
    'Bundler',
    '--outDir',
    output,
  ],
  { stdio: 'inherit' },
);
fs.copyFileSync(
  path.join(output, 'webview/inspector.js'),
  path.join(root, 'dist/webview/inspector.js'),
);
fs.copyFileSync(
  path.join(output, 'webview/infoview.js'),
  path.join(root, 'dist/webview/infoview.js'),
);
fs.rmSync(output, { recursive: true, force: true });
