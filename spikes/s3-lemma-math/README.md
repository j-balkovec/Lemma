# Historical spike S3: Lemma Math to SymPy

This isolated prototype predates the maintained [kernel](../../kernel/README.md).
Its S3 label is historical; see the [prototype index](../README.md).

Throwaway spike S3: can Lemma Math be a thin layer over SymPy? A hand-written Pratt parser for the
part of the [original v0 specification](../../kernel/specs/v0.md) that S3's acceptance criteria need,
lowered to SymPy, returned as plain text and LaTeX.

Run everything from this folder (the package is not installed into the venv; see
the note in `pyproject.toml`).

```bash
uv run pytest              # acceptance + parser tests
uv run python -m lemma_math  # REPL
uv run python bench.py     # import time, cold call, warm p50/p95
```

## Layout

- `lemma_math/lexer.py`: tokens with 1-based line/column and a "space before" flag
- `lemma_math/parser.py`: own AST + Pratt parser (`+ -` < `* /` implicit-mul < unary `-` < `^` right-assoc < postfix `'`)
- `lemma_math/session.py`: `Session` holds definitions; AST to SymPy; errors are `Result` values
- `tests/test_acceptance.py`: one test per S3 checkbox

## In scope

Value and function definitions, calls, `f'(x)` / `f''(x)`, implicit multiplication,
`integrate <expr> dx`, `solve <lhs> = <rhs> [for x]`, built-ins `sin cos tan asin acos atan exp ln log sqrt abs`,
constants `pi e i inf`, `#` comments, unicode `π ∞ θ √`.

## Not in scope (yet)

`d/dx`, definite integrals, `lim`, `simplify/expand/factor`, `≈`/`N()`, `sum`, `g = f'`.
