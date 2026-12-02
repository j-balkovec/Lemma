import assert from 'node:assert/strict';
import { test } from 'node:test';
import {
  chmodSync,
  mkdirSync,
  mkdtempSync,
  rmSync,
  writeFileSync,
} from 'node:fs';
import { delimiter, join, resolve } from 'node:path';
import { tmpdir } from 'node:os';
import { LanguageWorkerClient } from '../../workerClient';
import {
  discoverPython,
  pythonCandidates,
  workspaceTrustError,
} from '../../pythonDiscovery';

function fake(path: string, version: string): void {
  mkdirSync(path, { recursive: true });
  const executable = join(path, 'python3');
  writeFileSync(executable, `#!/bin/sh\nprintf '%s\\n' '${version}'\n`);
  chmodSync(executable, 0o755);
}

test('discovery orders PATH python3 before python and excludes workspace interpreters', async () => {
  const root = mkdtempSync(join(tmpdir(), 'lemma-discovery-'));
  try {
    const workspace = join(root, 'workspace');
    const outside = join(root, 'outside');
    fake(workspace, '3.12.1');
    fake(outside, '3.12.2');
    const path = [workspace, outside].join(delimiter);
    assert.deepEqual(pythonCandidates(path, root, 'linux').slice(0, 3), [
      join(workspace, 'python3'),
      join(outside, 'python3'),
      join(workspace, 'python'),
    ]);
    assert.equal(
      await discoverPython('', [workspace], path, root, 'linux'),
      join(outside, 'python3'),
    );
    assert.equal(
      await discoverPython(
        join(workspace, 'python3'),
        [workspace],
        path,
        root,
        'linux',
      ),
      join(workspace, 'python3'),
    );
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
});

test('discovery reports missing, old, bad configured paths and untrusted workspaces', async () => {
  const root = mkdtempSync(join(tmpdir(), 'lemma-discovery-'));
  try {
    await assert.rejects(
      discoverPython('', [], '', root, 'linux'),
      /No Python found/,
    );
    await assert.rejects(
      discoverPython(join(root, 'missing'), [], '', root, 'linux'),
      /configured Python/,
    );
    fake(root, '3.10.17');
    await assert.rejects(
      discoverPython('', [], root, root, 'linux'),
      /Python 3\.10\.17 is too old/,
    );
    assert.match(workspaceTrustError(false) ?? '', /Trust this workspace/);
    assert.equal(workspaceTrustError(true), undefined);
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
});

test('worker surfaces a corrupt bundled backend error', async () => {
  const root = mkdtempSync(join(tmpdir(), 'lemma-corrupt-'));
  try {
    const launcher = join(root, 'launcher.py');
    writeFileSync(
      launcher,
      "import sys\nprint('LEMMA_STARTUP_ERROR: Bundled SymPy failed to import; reinstall the Lemma extension.', file=sys.stderr, flush=True)\n",
    );
    const python =
      process.env['LEMMA_TEST_PYTHON'] ??
      resolve(__dirname, '../../../../../kernel/.venv/bin/python');
    const worker = new LanguageWorkerClient(python, launcher, 5000);
    try {
      await assert.rejects(worker.run('1'), /Bundled SymPy failed to import/);
    } finally {
      worker.dispose();
    }
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
});
