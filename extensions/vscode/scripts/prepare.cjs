const fs = require('node:fs');
const path = require('node:path');
const os = require('node:os');
const { execFileSync } = require('node:child_process');
const root = path.resolve(__dirname, '..');
const kernel = path.resolve(root, '../../kernel');
function copyPackage(name) {
  const source = path.join(kernel, name);
  const target = path.join(root, 'python', name);
  fs.rmSync(target, { recursive: true, force: true });
  fs.mkdirSync(target, { recursive: true });
  for (const entry of fs.readdirSync(source, { withFileTypes: true })) {
    if (entry.isFile() && /\.(py|json)$/.test(entry.name)) {
      fs.copyFileSync(
        path.join(source, entry.name),
        path.join(target, entry.name),
      );
    }
  }
}
fs.rmSync(path.join(root, 'dist/generated/host.json'), { force: true });
fs.rmSync(path.join(root, 'dist/analysisClient.js'), { force: true });
fs.rmSync(path.join(root, 'dist/inspector.js'), { force: true });
fs.rmSync(path.join(root, 'dist/inspector.js.map'), { force: true });
fs.rmSync(path.join(root, 'python'), {
  recursive: true,
  force: true,
});
for (const name of ['lemma_math', 'lemma_tooling']) copyPackage(name);
const temporary = fs.mkdtempSync(path.join(os.tmpdir(), 'lemma-vendor-'));
try {
  const requirements = path.join(temporary, 'requirements.txt');
  const locked = execFileSync(
    'uv',
    [
      'export',
      '--locked',
      '--no-dev',
      '--no-emit-project',
      '--format',
      'requirements-txt',
    ],
    { cwd: kernel },
  );
  fs.writeFileSync(requirements, locked);
  execFileSync(
    'uv',
    [
      'pip',
      'install',
      '--target',
      path.join(root, 'python/vendor'),
      '--require-hashes',
      '--only-binary',
      ':all:',
      '-r',
      requirements,
    ],
    { cwd: kernel, stdio: 'inherit' },
  );
  const vendor = path.join(root, 'python/vendor');
  for (const prefix of ['sympy-', 'mpmath-']) {
    const metadata = fs
      .readdirSync(vendor)
      .find((name) => name.startsWith(prefix) && name.endsWith('.dist-info'));
    if (!metadata) throw new Error(`Missing ${prefix} package metadata`);
    const info = path.join(vendor, metadata);
    if (
      !fs.existsSync(path.join(info, 'LICENSE')) &&
      !fs.existsSync(path.join(info, 'licenses', 'LICENSE'))
    )
      throw new Error(`Missing ${prefix} license`);
  }
} finally {
  fs.rmSync(temporary, { recursive: true, force: true });
}
fs.mkdirSync(path.join(root, 'src/generated'), { recursive: true });
fs.copyFileSync(
  path.join(kernel, 'lemma_tooling/catalog.json'),
  path.join(root, 'src/generated/catalog.json'),
);
fs.rmSync(path.join(root, 'src/generated/host.json'), { force: true });

const webview = path.join(root, 'dist/webview');
const katex = path.dirname(require.resolve('katex'));
const katexRoot = path.dirname(katex);
fs.rmSync(webview, { recursive: true, force: true });
fs.mkdirSync(path.join(webview, 'fonts'), { recursive: true });
for (const filename of ['katex.min.js', 'katex.min.css'])
  fs.copyFileSync(path.join(katex, filename), path.join(webview, filename));
fs.cpSync(path.join(katex, 'fonts'), path.join(webview, 'fonts'), {
  recursive: true,
});
fs.copyFileSync(
  path.join(root, 'src/webview/inspector.css'),
  path.join(webview, 'inspector.css'),
);
fs.copyFileSync(
  path.join(katexRoot, 'LICENSE'),
  path.join(webview, 'KATEX-LICENSE.txt'),
);
