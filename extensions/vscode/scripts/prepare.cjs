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
fs.rmSync(path.join(root, 'python/lemma_jupyter'), {
  recursive: true,
  force: true,
});
fs.rmSync(path.join(root, 'dist/generated/host.json'), { force: true });
for (const name of ['lemma_math', 'lemma_host', 'lemma_tooling'])
  copyPackage(name);
fs.mkdirSync(path.join(root, 'src/generated'), { recursive: true });
fs.copyFileSync(
  path.join(kernel, 'lemma_tooling/catalog.json'),
  path.join(root, 'src/generated/catalog.json'),
);
fs.rmSync(path.join(root, 'src/generated/host.json'), { force: true });
