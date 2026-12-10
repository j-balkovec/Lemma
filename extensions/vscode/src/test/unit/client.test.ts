import assert from 'node:assert/strict';
import { test } from 'node:test';
import { mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { execFileSync } from 'node:child_process';
import { LanguageWorkerClient, probePython } from '../../workerClient';

const root = resolve(__dirname, '../../..');
const python =
  process.env['LEMMA_TEST_PYTHON'] ??
  resolve(root, '../../kernel/.venv/bin/python');

test('interpreter check accepts a supported environment and rejects invalid selections', async () => {
  const result = await probePython(python);
  assert.match(result.python, /^3\./);
  const temporary = mkdtempSync(join(tmpdir(), 'lemma-python-'));
  try {
    const config = join(temporary, 'pyvenv.cfg');
    writeFileSync(config, 'not an interpreter');
    await assert.rejects(probePython(config), /Could not run/);
    await assert.rejects(
      probePython(join(temporary, 'missing')),
      /Could not run/,
    );
    const environment = join(temporary, 'empty-env');
    execFileSync(python, ['-m', 'venv', '--without-pip', environment]);
    const emptyPython = join(
      environment,
      process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python',
    );
    assert.match((await probePython(emptyPython)).python, /^3\./);
  } finally {
    rmSync(temporary, { recursive: true, force: true });
  }
});

test('real isolated worker returns reference-parser symbols and diagnostics', async () => {
  const client = new LanguageWorkerClient(
    python,
    join(root, 'python/lemma_tooling/launch.py'),
    5000,
  );
  try {
    const first = await client.analyze([
      { uri: 'file:///one.lemma', text: 'a=3\nf(x)=x^2\nx^' },
    ]);
    assert.deepEqual(
      first.symbols.map((item) => item.name),
      ['a', 'f'],
    );
    assert.equal(first.diagnostics[0]?.column, 3);
    const second = await client.analyze([
      { uri: 'file:///one.lemma', text: 'b=7' },
    ]);
    assert.deepEqual(
      second.symbols.map((item) => item.name),
      ['b'],
    );
    const execution = await client.run('a=3\nf(x)=a*x\nf(2)\nx^\nb=7');
    assert.deepEqual(
      execution.lines.map((item) => [item.line, item.kind]),
      [
        [1, 'value'],
        [2, 'value'],
        [3, 'value'],
        [4, 'error'],
        [5, 'value'],
      ],
    );
    assert.equal(execution.lines[0]?.kind, 'value');
    if (execution.lines[0]?.kind === 'value') {
      assert.equal(execution.lines[0].name, 'a');
      assert.equal(execution.lines[0].text, 'a = 3');
    }
    const progress: number[] = [];
    const streamed = await client.runStreaming(
      'a=3\n\na+1',
      'file:///test',
      (line) => progress.push(line),
    );
    assert.deepEqual(progress, [1, 2, 3]);
    assert.equal(streamed.lines[1]?.kind, 'value');
    if (streamed.lines[1]?.kind === 'value')
      assert.equal(streamed.lines[1].text, '4');
    const changed = await client.runStreaming(
      'a=3\n\na+2',
      'file:///test',
      () => {},
    );
    assert.equal(changed.lines[1]?.kind, 'value');
    if (changed.lines[1]?.kind === 'value')
      assert.equal(changed.lines[1].text, '5');
  } finally {
    client.dispose();
  }
});

test('owned worker deadlines, malformed output and disposal reject cleanly', async () => {
  const temporary = mkdtempSync(join(tmpdir(), 'lemma-client-'));
  try {
    const slow = join(temporary, 'slow.py');
    writeFileSync(slow, 'import time\ntime.sleep(60)\n');
    const timed = new LanguageWorkerClient(python, slow, 100);
    await assert.rejects(timed.analyze([]), /deadline/);
    timed.dispose();
    const bad = join(temporary, 'bad.py');
    writeFileSync(
      bad,
      "import time\nprint('not json',flush=True)\ntime.sleep(60)\n",
    );
    const malformed = new LanguageWorkerClient(python, bad, 5000);
    await assert.rejects(malformed.analyze([]), /protocol/);
    malformed.dispose();
    const closed = new LanguageWorkerClient(python, slow, 5000);
    const pending = closed.analyze([]);
    closed.dispose();
    await assert.rejects(pending, /closed/);
  } finally {
    rmSync(temporary, { recursive: true, force: true });
  }
});

test('source and worker-output limits are enforced', async () => {
  const temporary = mkdtempSync(join(tmpdir(), 'lemma-client-limit-'));
  const flood = join(temporary, 'flood.py');
  writeFileSync(
    flood,
    "import sys,time\nsys.stdout.write('x'*(3*1024*1024));sys.stdout.flush()\ntime.sleep(60)\n",
  );
  const client = new LanguageWorkerClient(python, flood, 5000);
  try {
    await assert.rejects(
      client.analyze([{ uri: 'x', text: 'x'.repeat(512 * 1024 + 1) }]),
      /limit/,
    );
    await assert.rejects(
      client.run('x'.repeat(512 * 1024 + 1)),
      /execution limit/,
    );
    await assert.rejects(client.analyze([]), /output limit/);
  } finally {
    client.dispose();
    rmSync(temporary, { recursive: true, force: true });
  }
});

test('streamed progress survives a whole-run timeout', async () => {
  const temporary = mkdtempSync(join(tmpdir(), 'lemma-stream-timeout-'));
  const slow = join(temporary, 'slow.py');
  writeFileSync(
    slow,
    "import json,sys,time\nrequest=json.loads(sys.stdin.readline())\nprint(json.dumps({'protocol':1,'id':request['id'],'event':'line-start','line':1}),flush=True)\nprint(json.dumps({'protocol':1,'id':request['id'],'event':'line','line':1,'result':None}),flush=True)\ntime.sleep(60)\n",
  );
  const client = new LanguageWorkerClient(python, slow, 300);
  const progress: number[] = [];
  try {
    await assert.rejects(
      client.runStreaming('# first\na=1', 'file:///timeout', (line) =>
        progress.push(line),
      ),
      /deadline/,
    );
    assert.deepEqual(progress, [1]);
  } finally {
    client.dispose();
    rmSync(temporary, { recursive: true, force: true });
  }
});

test('per-line timeout retains completed progress and discards the worker', async () => {
  const temporary = mkdtempSync(join(tmpdir(), 'lemma-line-timeout-'));
  const slow = join(temporary, 'slow.py');
  writeFileSync(
    slow,
    "import json,sys,time\nr=json.loads(sys.stdin.readline())\nfor event,line in [('line-start',1),('line',1),('line-start',2)]:\n print(json.dumps({'protocol':1,'id':r['id'],'event':event,'line':line,**({'result':None} if event=='line' else {})}),flush=True)\ntime.sleep(60)\n",
  );
  const client = new LanguageWorkerClient(python, slow, 5000, 100);
  const progress: number[] = [];
  try {
    await assert.rejects(
      client.runStreaming('# first\na=1', 'file:///timeout', (line) =>
        progress.push(line),
      ),
      /line deadline expired/,
    );
    assert.deepEqual(progress, [1]);
  } finally {
    client.dispose();
    rmSync(temporary, { recursive: true, force: true });
  }
});

test('streaming rejects an out-of-order line', async () => {
  const temporary = mkdtempSync(join(tmpdir(), 'lemma-stream-order-'));
  const invalid = join(temporary, 'invalid.py');
  writeFileSync(
    invalid,
    "import json,sys,time\nrequest=json.loads(sys.stdin.readline())\nprint(json.dumps({'protocol':1,'id':request['id'],'event':'line','line':2,'result':None}),flush=True)\ntime.sleep(60)\n",
  );
  const client = new LanguageWorkerClient(python, invalid, 5000);
  try {
    await assert.rejects(
      client.runStreaming('a=1\nb=2', 'file:///invalid', () => {}),
      /protocol/,
    );
  } finally {
    client.dispose();
    rmSync(temporary, { recursive: true, force: true });
  }
});
