const fs = require('node:fs');
const path = require('node:path');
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
