import assert from 'node:assert/strict';
import { test } from 'node:test';
import {
  callContexts,
  catalog,
  decodeAnalysis,
  helpEntries,
  inComment,
  isDeclarationContext,
  legacyPlotOutput,
  notebookCells,
  signatureRanges,
  utf16Column,
  visibleSymbols,
  wordAt,
  type Analysis,
  type SourceSymbol,
} from '../../model';

test('legacy plot output is detected without flagging current rich output', () => {
  assert.equal(
    legacyPlotOutput(['text/latex', 'image/png', 'text/plain']),
    true,
  );
  assert.equal(
    legacyPlotOutput(['text/html', 'image/png', 'text/plain']),
    false,
  );
  assert.equal(legacyPlotOutput(['text/latex', 'text/plain']), false);
});

test('code-point diagnostics become correct UTF-16 columns', () => {
  assert.equal(utf16Column('θ💥 x', 2), 1);
  assert.equal(utf16Column('θ💥 x', 3), 3);
  assert.equal(utf16Column('θ💥 x', 5), 5);
  assert.equal(wordAt('θ + x', 0)?.word, 'theta');
  assert.equal(inComment('x # f', 2), true);
  assert.equal(wordAt('# plot', 4), undefined);
});

test('call context respects brackets, primes, whitespace and comments', () => {
  assert.equal(callContexts('plot(f(x),x,-1,').at(-1)?.parameter, 3);
  assert.equal(callContexts('matrix([[1,2],[').at(-1)?.parameter, 0);
  assert.equal(callContexts("f'(x,").at(-1)?.displayName, "f'");
  assert.deepEqual(callContexts('f (x'), []);
  assert.deepEqual(callContexts('# assuming(x,'), []);
  assert.equal(isDeclarationContext('assuming(x, positive('), true);
  assert.equal(isDeclarationContext('assuming(f('), false);
});

test('signature ranges identify whole visible arguments', () => {
  const label = 'matrix([[scalar, ...], ...])';
  assert.deepEqual(
    signatureRanges(label).map(([a, b]) => label.slice(a, b)),
    ['[[scalar, ...], ...]'],
  );
  const scoped = 'assuming(expr, real(x), ...)';
  assert.deepEqual(
    signatureRanges(scoped).map(([a, b]) => scoped.slice(a, b)),
    ['expr', 'real(x)', '...'],
  );
});

test('visibility preserves source order, shadowing and local incomplete parameters', () => {
  const symbol = (name: string, uri: string, line: number): SourceSymbol => ({
    name,
    uri,
    line,
    kind: 'variable',
    parameters: [],
    parameterSpans: [],
    column: 1,
    endColumn: 2,
    endLineColumn: 5,
    source: `${name}=3`,
  });
  const analysis: Analysis = {
    symbols: [
      symbol('a', 'cell:1', 1),
      symbol('future', 'cell:2', 3),
      {
        ...symbol('f', 'cell:2', 1),
        kind: 'function',
        parameters: ['x'],
        parameterSpans: [{ name: 'x', column: 3, endColumn: 4 }],
        partial: true,
      },
    ],
    diagnostics: [],
  };
  const documents = [
    { uri: 'cell:1', text: 'a=3' },
    { uri: 'cell:2', text: 'f(x)=x+\n\nfuture=3' },
  ];
  const names = visibleSymbols(analysis, documents, 'cell:2', 0, 8).map(
    (item) => item.name,
  );
  assert.deepEqual(names, ['a', 'x']);
  assert.equal(
    helpEntries([], false).some((item) => item.name === 'positive'),
    false,
  );
  assert.equal(
    helpEntries([], true).find((item) => item.name === 'positive')?.kind,
    'declaration',
  );
});

test('script cells split without executing or inventing markdown syntax', () => {
  assert.deepEqual(notebookCells('# %% first\r\na=3\r\n# %% second\r\na+1'), [
    'a=3',
    'a+1',
  ]);
  assert.deepEqual(notebookCells(''), ['']);
  assert.deepEqual(notebookCells('a=3'), ['a=3']);
});

test('wire payloads are validated before becoming editor ranges', () => {
  assert.deepEqual(
    decodeAnalysis({ protocol: 1, id: 2, symbols: [], diagnostics: [] }, 2),
    { symbols: [], diagnostics: [] },
  );
  assert.throws(
    () =>
      decodeAnalysis({ protocol: 1, id: 2, symbols: [{}], diagnostics: [] }, 2),
    /symbol/,
  );
  assert.throws(
    () =>
      decodeAnalysis(
        { protocol: 1, id: 2, symbols: [], diagnostics: [{ line: -1 }] },
        2,
      ),
    /diagnostic/,
  );
  assert.throws(
    () => decodeAnalysis({ protocol: 1, id: 2, error: 'Source limit' }, 2),
    /Source limit/,
  );
  assert.equal(new Set(catalog.map((item) => item.name)).size, catalog.length);
});
