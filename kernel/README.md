# Lemma Math kernel

The maintained kernel implements the language through [v0.17](../docs/specs/v0.17.md)
with Python and SymPy. Built-ins are capitalized; unreserved lowercase names are available
for user definitions. See the [language reference](../docs/reference/index.md)
for current syntax, behavior, and limits.

## Development

From this directory, install Python 3.11 or newer and uv, then run:

```sh
uv sync --python 3.12
uv run pytest
uv run ruff format --check .
uv run ruff check .
uv run mypy --strict .
```

SymPy is the only direct runtime dependency; mpmath is its dependency. The VS Code VSIX bundles both, while the standalone kernel uses its own Python environment. The project uses `package = false`
and pytest's `pythonpath` instead of an editable installation. The extension
runs trusted buffers automatically or on demand and displays results in the
[Infoview](../docs/guides/vscode.md).

## Public API

`Session.evaluate` evaluates a single line and returns a typed result. A
`ValueResult` contains the mathematical value and its text and LaTeX
presentation; an `ErrorResult` contains a located diagnostic and suggestion.
Exact mechanical results may carry a `QuantityValue` with a rational SI
magnitude and explicit dimensions; they are not ordinary scalar values.
Blank or comment lines produce `TextResult`. The library does not write output.

```python
from lemma_math import Session, ValueResult

session = Session()
session.evaluate("f(x) = x^3")
result = session.evaluate("f(2)")
assert isinstance(result, ValueResult)
assert result.presentation.text == "8"
```

`Session.run` evaluates lines in source order and continues after errors.
Definitions capture existing bindings when defined. Use a fresh `Session` to
recompute an edited program. Text results are display strings, not necessarily
valid Lemma input. The [reference](../docs/reference/index.md) describes
conditions, structures, scope, and unsupported operations.
