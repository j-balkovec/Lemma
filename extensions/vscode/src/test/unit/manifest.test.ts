import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { test } from 'node:test';

test('run is visible and has a Lemma editor shortcut', () => {
  const manifest = JSON.parse(
    readFileSync(resolve(__dirname, '../../../package.json'), 'utf8'),
  );
  const contributions = manifest.contributes;
  assert.equal(manifest.version, '0.7.0');
  assert.equal(
    contributions.configuration.properties['lemma.autoRun'].default,
    'onType',
  );
  assert.equal(
    contributions.commands.find(
      (item: { command: string }) => item.command === 'lemma.runFile',
    ).icon,
    '$(play)',
  );
  assert.ok(
    contributions.menus['editor/title'].some(
      (item: { command: string; when: string }) =>
        item.command === 'lemma.runFile' &&
        item.when === 'resourceLangId == lemma',
    ),
  );
  assert.ok(
    contributions.keybindings.some(
      (item: { command: string; when: string }) =>
        item.command === 'lemma.runFile' &&
        item.when.includes('editorTextFocus') &&
        item.when.includes('editorLangId == lemma'),
    ),
  );
});
