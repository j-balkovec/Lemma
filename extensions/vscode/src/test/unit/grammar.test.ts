import assert from 'node:assert/strict';
import { test } from 'node:test';
import { readFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import {
  INITIAL,
  Registry,
  parseRawGrammar,
  type IToken,
} from 'vscode-textmate';
import {
  createOnigScanner,
  createOnigString,
  loadWASM,
} from 'vscode-oniguruma';

test('the actual TextMate/Oniguruma grammar recognizes Lemma notation', async () => {
  const root = resolve(__dirname, '../../..');
  const wasm = readFileSync(
    join(root, 'node_modules/vscode-oniguruma/release/onig.wasm'),
  );
  await loadWASM(
    wasm.buffer.slice(wasm.byteOffset, wasm.byteOffset + wasm.byteLength),
  );
  const registry = new Registry({
    onigLib: Promise.resolve({ createOnigScanner, createOnigString }),
    loadGrammar: async (scope) =>
      scope === 'source.lemma'
        ? parseRawGrammar(
            readFileSync(join(root, 'syntaxes/lemma.tmLanguage.json'), 'utf8'),
            'lemma.json',
          )
        : null,
  });
  const grammar = await registry.loadGrammar('source.lemma');
  assert.ok(grammar);
  const cases: [string, string, string][] = [
    ['f(x)=x^2', 'f', 'entity.name.function.definition'],
    ['a=3', 'a', 'variable.other.definition'],
    ["f'(x)", "f'", 'entity.name.function'],
    ['1e-3', '1e-3', 'constant.numeric'],
    ['x.*y', '.*', 'keyword.operator.math'],
    ['true and false', 'and', 'keyword.operator.logical'],
    ['Assuming(x,positive(x))', 'Assuming', 'keyword.control'],
    ['Det(A)', 'Det', 'support.function'],
    ['Trace(A)', 'Trace', 'support.function'],
    ['Inverse(A)', 'Inverse', 'support.function'],
    ['Rank(A)', 'Rank', 'support.function'],
    ['NullSpace(A)', 'NullSpace', 'support.function'],
    ['ColumnSpace(A)', 'ColumnSpace', 'support.function'],
    ['Eigenvalues(A)', 'Eigenvalues', 'support.function'],
    ['Eigenvectors(A)', 'Eigenvectors', 'support.function'],
    ['Adjugate(A)', 'Adjugate', 'support.function'],
    ['infinity', 'infinity', 'constant.language.math'],
    ['Solve(x == 1, [real(x)])', 'real', 'storage.modifier.declaration'],
    ['A @ B', '@', 'keyword.operator.math'],
    ['LinSolve(A, b)', 'LinSolve', 'support.function'],
    ['RootBracket(x^2-2,x,1,2,5)', 'RootBracket', 'support.function'],
    ['Trapz(x,y)', 'Trapz', 'support.function'],
    ['Quantity(2,meter)', 'Quantity', 'support.function'],
    ['InUnit(q,meter)', 'InUnit', 'support.function'],
    ['Hessian(f, [x, y])', 'Hessian', 'keyword.control'],
    ["DSolve y' = y for y(t)", 'DSolve', 'keyword.control'],
    ['# f(x)=3', '# f(x)=3', 'comment.line'],
    ['π+θ', 'π', 'constant.language.math'],
  ];
  for (const [source, text, scope] of cases) {
    const token: IToken | undefined = grammar
      .tokenizeLine(source, INITIAL)
      .tokens.find((item) =>
        source.slice(item.startIndex, item.endIndex).includes(text),
      );
    assert.ok(
      token?.scopes.some((item) => item.startsWith(scope)),
      `${source}: ${JSON.stringify(token)}`,
    );
  }
  registry.dispose();
});
