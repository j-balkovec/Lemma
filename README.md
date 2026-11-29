<div align="center">

<img src="branding/logo.png" alt="Lemma logo" width="148">

# Lemma

**A small language for writing math the way you would on a whiteboard,<br>and getting exact answers back.**

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)](docs/system_requirements.md)
[![SymPy](https://img.shields.io/badge/backend-SymPy-3B5526?logo=sympy&logoColor=white)](docs/decisions/0001-lemma-math-on-sympy.md)
[![Language v0.6](https://img.shields.io/badge/language-v0.6-C8B08A)](kernel/specs/v0.6.md)
[![uv](https://img.shields.io/badge/managed%20with-uv-DE5FE9?logo=uv&logoColor=white)](https://docs.astral.sh/uv/)
<br>
[![Status: pre-alpha](https://img.shields.io/badge/status-pre--alpha-C8B08A)](docs/roadmap.md)
[![mypy strict](https://img.shields.io/badge/mypy-strict-2A6DB2)](kernel/pyproject.toml)
[![ruff](https://img.shields.io/badge/lint-ruff-D7FF64?logo=ruff&logoColor=black)](kernel/pyproject.toml)

[VS Code](docs/guides/vscode.md) · [Language specification](kernel/specs/README.md) · [Examples](kernel/examples/README.md) · [Plotting](docs/guides/plotting.md) · [Roadmap](docs/roadmap.md)

</div>

---

Lemma is an experimental mathematical language built around familiar notation.
Programs are plain text; the Python/SymPy implementation provides exact
symbolic computation, typed values and located diagnostics. The VS Code
extension is the primary user-facing host.

The extension provides editing support and parse-only diagnostics, plus an
explicit Run command and an Explorer-side inspector for definitions, values,
results and errors. Jupyter integration is shelved; the language core and Python
API remain available independently.

## Example

```text
f(x) = x^2 sin(x)
f'(x)
integrate x^2 dx
solve x^2 - 4 = 0 for x
lim x->0 sin(x)/x
A = matrix([[3,1],[1,2]])
linsolve(A, vector([9,8]))
g = f'
g(pi)
```

The language supports exact arithmetic, reusable functions, calculus,
structured values, plots, conditions and scoped assumptions. For example:

| Expression                   | Result          |
| ---------------------------- | --------------- |
| `integrate x^2 dx`           | `x^3/3`         |
| `solve x^2 - 4 = 0 for x`    | `x = -2, x = 2` |
| `lim x->0 sin(x)/x`          | `1`             |
| `linsolve(A, vector([9,8]))` | `[2, 3]`        |

Results expose plain-text and LaTeX presentations through the Python API.
Errors include source locations and suggestions. Rendering is a host concern;
plain text remains available independently.

## Current capabilities

- **Definitions and functions:** eager capture, reusable derivatives and
  predictable source-order evaluation.
- **Calculus and algebra:** derivatives, integrals, limits, sums, solving,
  simplification and exact arithmetic.
- **Structured math:** lists, vectors, matrices, indexing, elementwise
  operations and restricted exact linear solving.
- **Plot values:** `plot(x^2)`, captured functions, explicit ranges and multiple
  curves. The optional Matplotlib host exports PNG or SVG.
- **Conditions:** comparisons, Boolean logic, unresolved predicates and guarded
  scalar piecewise functions.
- **Scoped assumptions:** explicit real/sign/integer domains retained through
  supported operations.
- **VS Code editing:** highlighting, completion, hover, signatures, navigation,
  document symbols and parser diagnostics.
- **Session inspector:** run the active buffer without saving; inspect executed
  definitions, mathematical values, results and located errors beside the code.
  Results are marked stale when the source changes.

The [versioned specifications](kernel/specs/README.md) define supported
behavior. [Executable examples](kernel/examples/README.md) and tests exercise
the public `Session` API.

## Run the language

Python 3.11+ and [uv](https://docs.astral.sh/uv/) are required.

```sh
cd kernel
uv sync
uv run pytest
```

Use the language from Python:

```python
from lemma_math import Session

session = Session()
session.evaluate("f(x) = x^3")
session.evaluate("g = f'")
result = session.evaluate("g(2)")
print(result.presentation.text)  # 12
```

To export a plot, install the optional renderer:

```sh
cd kernel
uv sync --extra plotting
uv run --extra plotting python -m lemma_host --expr 'plot(x^2)' --output square.svg
```

## VS Code

Build and install the local extension:

```sh
cd kernel
uv sync --python 3.12
cd ../extensions/vscode
npm ci
npm run package
```

Install `extensions/vscode/dist/lemma-math-0.2.0.vsix` using **Extensions:
Install from VSIX…**. See the [VS Code guide](docs/guides/vscode.md) for
available editing and run/inspector features.

## Direction

Lemma keeps its language semantics in a Python/SymPy core and treats the editor
as its primary interaction surface. Run File explicitly recomputes the current
buffer in a fresh session; the local inspector shows source definitions and
their executed values. Automatic re-execution and inline plot images remain
future work.

Lemma is not a proof assistant and does not provide Lean-style proof checking.
See the [editor-first host decision](docs/decisions/0010-editor-first-host.md),
[session inspector decision](docs/decisions/0011-vscode-session-inspector.md),
[vision](docs/vision.md) and [roadmap](docs/roadmap.md) for the current scope.

## Repository

```text
kernel/       Python language core, plot host, specifications and tests
extensions/   VS Code language extension
docs/         architecture, decisions, guides, research and roadmap
spikes/       historical prototypes and archived notebook examples
branding/     logo artwork and design notes
```

Start with the [documentation index](docs/README.md). Contributors and agents
should read [AGENTS.md](AGENTS.md) before making changes.

<div align="center">
<sub>The logo is a Computer Modern <b>L</b> on graph paper, with an end-of-proof square.</sub>
</div>
