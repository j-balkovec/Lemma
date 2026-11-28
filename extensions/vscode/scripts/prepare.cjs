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
for (const name of [
  'lemma_math',
  'lemma_host',
  'lemma_tooling',
  'lemma_jupyter',
])
  copyPackage(name);
fs.mkdirSync(path.join(root, 'src/generated'), { recursive: true });
fs.copyFileSync(
  path.join(kernel, 'lemma_tooling/catalog.json'),
  path.join(root, 'src/generated/catalog.json'),
);
const versionSource = fs.readFileSync(
  path.join(kernel, 'lemma_jupyter/version.py'),
  'utf8',
);
const version = /HOST_VERSION = "([^"]+)"/.exec(versionSource)?.[1];
const manifest = JSON.parse(
  fs.readFileSync(path.join(root, 'package.json'), 'utf8'),
);
if (!version || version !== manifest.version)
  throw new Error('Extension and notebook host versions must match.');
fs.writeFileSync(
  path.join(root, 'src/generated/host.json'),
  JSON.stringify({ version, displayName: `Lemma Math (notebook ${version})` }),
);
