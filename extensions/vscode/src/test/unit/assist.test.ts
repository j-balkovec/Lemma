import assert from 'node:assert/strict';
import { test } from 'node:test';
import {
  firstChangedLine,
  parsePin,
  pinEdit,
  pinMismatches,
  quickFixes,
  resultHints,
  type QuickFix,
} from '../../assist';
import type { ExecutionLine } from '../../model';

function apply(line: string, fix: QuickFix | undefined): string {
  assert.ok(fix);
  return [...fix.edits]
    .sort((a, b) => b.start - a.start)
    .reduce(
      (text, edit) =>
        text.slice(0, edit.start) + edit.text + text.slice(edit.end),
      line,
    );
}

test('quick fix replaces ** with ^', () => {
  const fixes = quickFixes(
    "'**' is not an operator.\nUse ^ for powers, such as x^2.",
    'x**2',
    1,
    2,
  );
  assert.equal(apply('x**2', fixes[0]), 'x^2');
  assert.equal(fixes[0]?.preferred, true);
});

test('quick fix changes lookalike names to the suggested spelling', () => {
  for (const [line, expected] of [
    ['Limit(Exp(-x), x, inf)', 'Limit(Exp(-x), x, infinity)'],
    ['2*Pi', '2*pi'],
    ['True and x', 'true and x'],
  ] as const) {
    const word = /inf|Pi|True/.exec(line);
    assert.ok(word);
    const meant = expected.slice(word.index).match(/^[a-z]+/)?.[0];
    const fixes = quickFixes(
      `'${word[0]}' is not a Lemma name.\nDid you mean ${meant}?`,
      line,
      word.index,
      word.index + word[0].length,
    );
    assert.equal(apply(line, fixes[0]), expected);
  }
});

test('Log without a base offers Ln or base 10, but not for other arities', () => {
  const message =
    'Log needs a base.\nWrite Ln(x) for the natural logarithm, or Log(x, b) for base b.';
  const line = 'y = 2*Log(1-p)';
  const fixes = quickFixes(message, line, 6, 9);
  assert.deepEqual(
    fixes.map((fix) => apply(line, fix)),
    ['y = 2*Ln(1-p)', 'y = 2*Log(1-p, 10)'],
  );
  assert.deepEqual(quickFixes(message, 'Log(8,2,3)', 0, 3), []);
});

test('scalar-only * offers @ for matrices and .* for vectors', () => {
  const matrix = quickFixes(
    '* multiplies by a scalar only.\nUse @ for the matrix product, or .* for entrywise multiplication.',
    'M * M',
    2,
    3,
  );
  assert.deepEqual(
    matrix.map((fix) => apply('M * M', fix)),
    ['M @ M', 'M .* M'],
  );
  const vector = quickFixes(
    '* multiplies by a scalar only.\nUse Dot(u, v) or u .* v for two vectors.',
    'v * v',
    2,
    3,
  );
  assert.deepEqual(
    vector.map((fix) => apply('v * v', fix)),
    ['v .* v'],
  );
});

test('reserved i used as an index is renamed throughout the line only', () => {
  const message =
    "'i' is reserved.\nChoose a different name; built-in names and constants are reserved.";
  const line = 'Sum(t[i]*Ln(q[i]), i, 1, 4) # sum over i';
  const fixes = quickFixes(message, line, 19, 20);
  assert.equal(
    apply(line, fixes[0]),
    'Sum(t[k]*Ln(q[k]), k, 1, 4) # sum over i',
  );
  const taken = 'Sum(k*i, i, 1, 3)';
  assert.equal(
    apply(taken, quickFixes(message, taken, 9, 10)[0]),
    'Sum(k*j, j, 1, 3)',
  );
  assert.deepEqual(quickFixes(message, 'i = 3', 0, 1), []);
  assert.deepEqual(quickFixes(message, 'i(x) = x', 0, 1), []);
});

test('undefined lowercase built-ins are capitalized; real unknowns are not', () => {
  const message = (name: string) =>
    `'${name}' is not a defined function.\nFor multiplication write ...`;
  assert.equal(
    apply(
      'ln(2) + sqrt(4)',
      quickFixes(message('ln'), 'ln(2) + sqrt(4)', 0, 1)[0],
    ),
    'Ln(2) + sqrt(4)',
  );
  assert.equal(
    apply('SIN(x)', quickFixes(message('SIN'), 'SIN(x)', 0, 1)[0]),
    'Sin(x)',
  );
  assert.deepEqual(quickFixes(message('Max'), 'Max(1,2)', 0, 1), []);
});

test('unrelated diagnostics have no quick fix', () => {
  assert.deepEqual(
    quickFixes('Adjacent numbers are ambiguous.\nCheck...', '1 2', 2, 3),
    [],
  );
});

test('pins are parsed only after code', () => {
  assert.deepEqual(parsePin('1/3 + 1/2 # => 5/6  '), {
    comment: 10,
    start: 15,
    end: 18,
    expected: '5/6',
  });
  assert.equal(parsePin('# => 5/6'), undefined);
  assert.equal(parsePin('x # a comment'), undefined);
  assert.equal(parsePin('x #=>x')?.expected, 'x');
  assert.equal(parsePin('x # =>')?.expected, '');
});

const value = (
  line: number,
  text: string,
  name: string | null = null,
  kind: 'value' | 'function' = 'value',
): ExecutionLine => ({
  line,
  source: '',
  kind: 'value',
  name,
  text,
  latex: text,
  binding: name ? { name, kind, text, latex: text, line } : null,
});

test('pin mismatches compare normalized text and report errors', () => {
  const source = [
    'a = 3 # => a = 3',
    'a/2 # => 3/2',
    'a^2 #   =>    9 ',
    'x^ # => !! Expected an expression.',
    'Log(8) # => 3',
  ];
  const results: ExecutionLine[] = [
    value(1, 'a = 3', 'a'),
    value(2, '3/2'),
    value(3, '9'),
    {
      line: 4,
      source: 'x^',
      kind: 'error',
      error: {
        message: 'Expected an expression.',
        suggestion: '',
        line: 4,
        column: 3,
      },
    },
    {
      line: 5,
      source: 'Log(8)',
      kind: 'error',
      error: {
        message: 'Log needs a base.',
        suggestion: '',
        line: 5,
        column: 1,
      },
    },
  ];
  assert.deepEqual(
    pinMismatches(source, results).map((item) => [item.line, item.actual]),
    [[5, '!! Log needs a base.']],
  );
});

test('pin edit fills or replaces the expected text', () => {
  const empty = 'x+x # =>';
  const filled = pinEdit(empty, parsePin(empty)!, '2*x');
  assert.equal(
    empty.slice(0, filled.start) + filled.text + empty.slice(filled.end),
    'x+x # => 2*x',
  );
  const stale = 'x+x # => 3*x  ';
  const replaced = pinEdit(stale, parsePin(stale)!, '2*x');
  assert.equal(
    stale.slice(0, replaced.start) + replaced.text + stale.slice(replaced.end),
    'x+x # => 2*x',
  );
});

test('first changed line handles edits, insertions and identical sources', () => {
  assert.equal(firstChangedLine(['a', 'b'], ['a', 'b']), Infinity);
  assert.equal(firstChangedLine(['a', 'b'], ['a', 'c']), 1);
  assert.equal(firstChangedLine(['a'], ['a', 'b']), 1);
});

test('result hints show values only for lines before the first edit', () => {
  const runSource = [
    'a = 3',
    'f(x) = a*x',
    'f(2)',
    'f(1) # => 3',
    'x',
    'r = Solve(x^2 == 4, x)',
    'f(4)',
  ];
  const results = [
    value(1, 'a = 3', 'a'),
    value(2, 'f(x) = 3*x', 'f', 'function'),
    value(3, '6'),
    value(4, '3'),
    value(5, 'x'),
    value(6, 'r: x = -2, x = 2', 'r'),
    value(7, '12'),
  ];
  assert.deepEqual(
    resultHints(runSource, results, runSource).map((hint) => [
      hint.line,
      hint.label,
    ]),
    [
      [1, '⇒ 3'],
      [3, '⇒ 6'],
      [6, '⇒ x = -2, x = 2'],
      [7, '⇒ 12'],
    ],
  );
  const edited = [...runSource];
  edited[5] = 'r = Solve(x^2 == 9, x)';
  assert.deepEqual(
    resultHints(runSource, results, edited).map((hint) => hint.line),
    [1, 3],
  );
  const long = resultHints(['y'], [value(1, 'z'.repeat(100))], ['y'], 10);
  assert.equal(long[0]?.label, `⇒ ${'z'.repeat(9)}…`);
  assert.equal(long[0]?.tooltip, 'z'.repeat(100));
});
