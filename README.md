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

[Tour](#a-quick-look) · [VS Code & notebooks](docs/guides/vscode-notebooks.md) · [Plotting](docs/guides/plotting.md) · [Assumptions](docs/guides/assumptions.md) · [Spec](kernel/specs/README.md) · [Design](kernel/LANGUAGE_DESIGN.md) · [Roadmap](docs/roadmap.md)

</div>

---

I wanted to type `f'(x)` instead of `diff(f(x), x)`, keep definitions around, and get exact answers I can trust. Lemma is that: a plain-text math language with a whiteboard feel, evaluated by SymPy underneath.

It is early. Use the language from Python, edit `.lemma` files with the local VS Code extension, or execute one cell at a time in standard Jupyter notebooks. An optional Matplotlib host displays notebook plots and exports PNG/SVG.

## A quick look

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

Each line is evaluated in order, and every result comes back as plain text and as LaTeX:

| Input | Result |
|---|---|
| `f'(x)` | $x^{2} \cos{\left(x \right)} + 2 x \sin{\left(x \right)}$ |
| `integrate x^2 dx` | $\frac{x^{3}}{3}$ |
| `solve x^2 - 4 = 0 for x` | $x = -2, \quad x = 2$ |
| `lim x->0 sin(x)/x` | $1$ |
| `linsolve(A, vector([9,8]))` | $\left[2, 3\right]$ |
| `g(pi)` | $-\pi^{2}$ |

Mistakes come back as values with a position and a hint, never a stack trace. Typing `x^` gives *Expected an expression* at column 3, with *Add the missing operand, for example x^2.*

## What works today

- **Definitions** of values and functions, captured when they are defined; later lines can shadow earlier ones.
- **Calculus:** derivatives (`f'`, `d/dx`, `diff`), indefinite and definite integrals, limits, sums.
- **Algebra:** `solve`, `simplify`, `expand`, `factor`, exact arithmetic, numeric values with `N(...)` or `approx`.
- **Functions as values:** `g = f'` is a function you can call, pass around and substitute into with `at(expr, x=...)`.
- **Structured math (v0.3):** lists, one-based indexing, vectors, matrices, dot products, elementwise operators (`.*`, `./`, `.^`), `linsolve`, with shape errors that point at the operand that is wrong.
- **Whiteboard syntax:** implicit multiplication (`2x`, `x sin(x)`), `name(...)` as a call and `name (...)` as a product, ambiguous input rejected with a suggestion.
- **Plots (v0.4):** `plot(x^2)`, `plot(f(x))`, explicit ranges and multiple scalar curves; optional Matplotlib exports PNG/SVG with domain and sampling warnings.
- **Conditions (v0.5):** exact comparisons, `true`/`false`, `not`/`and`/`or`, unresolved predicates and guarded scalar piecewise functions, with an explicit fallback.
- **Scoped assumptions (v0.6):** finite-real, positive, negative and integer domains; conditional scalar results retain requirements through simplification, calls, substitution and domain-restricted plots.
- **VS Code and notebooks:** syntax highlighting, IntelliSense, reference-parser diagnostics and a persistent Lemma Jupyter kernel with rich math/plot results.

The full rules live in the [versioned language specifications](kernel/specs/README.md). The [examples](kernel/examples/README.md) cover neurons, physics, statistics, linear systems and plots. The test suite runs them through the public API.

## Running it

You need Python 3.11+ and [uv](https://docs.astral.sh/uv/). Everything lives in `kernel/`:

```sh
cd kernel
uv sync
uv run pytest
```

From Python:

```python
from lemma_math import Session

session = Session()
session.evaluate("f(x) = x^3")
session.evaluate("g = f'")
print(session.evaluate("g(2)").presentation.text)   # 12
```

`Session.run(source)` evaluates a whole program top to bottom and keeps going after errors. The public API is described in the [kernel README](kernel/README.md#public-api).

For a graph, from `kernel/`:

```sh
uv sync --extra plotting
uv run --extra plotting python -m lemma_host --expr 'plot(x^2)' --output square.svg
```

See the [plotting guide](docs/guides/plotting.md) for functions, multiple curves,
explicit ranges, warnings and generated examples.

## VS Code and notebooks

Prepare the optional notebook/plot dependencies:

```sh
cd kernel
uv sync --python 3.12 --extra plotting --extra notebook
```

Install the locally built VSIX using **Extensions: Install from VSIX…**, then open
[the editor tour](kernel/examples/editor-tour.lemma). For cells, install Microsoft's
Jupyter extension, run **Lemma: Install or Refresh Notebook Kernel**, open
[the example notebook](kernel/examples/notebooks/getting-started.ipynb), and select
**Lemma Math** as its kernel. **Shift+Enter** executes a cell and preserves its
definitions for the next one. The [setup guide](docs/guides/vscode-notebooks.md)
covers packaging, interpreter selection, notebook state and current limits.

## Where it's going

Python with SymPy is the long-term core architecture: Lemma owns language semantics, while SymPy supplies exact algebra and rendering. Keeping that boundary preserves the existing results and presentation; the tests remain the conformance suite. Rewriting the front end alone would still require Python and SymPy, so it would not deliver a self-contained native binary. [ADR 0003](docs/decisions/0003-python-sympy-core.md) records this decision.

S0's structured-math regressions and S1's real 2D plotting are delivered. The first
S2 slice adds [conditions and piecewise functions](docs/guides/conditions.md):

```text
safe(x)=piecewise(1/x,x!=0,0)
safe(0)
clip(x)=piecewise(-1,x < -1,1,x > 1,x)
plot(clip(x),x,-3,3)
```

Piecewise calculus is deferred until its boundary semantics are specified. The
[roadmap](docs/roadmap.md) records the delivered editor/notebook pivot and the
remaining conditional solution sets and scientific foundations, followed by
numerics, quantities/constants and statistics.

Scoped assumptions are now delivered in [v0.6](docs/guides/assumptions.md):

```text
a=assuming(x/x,positive(x))
a-a                         # 0 where positive(x)
at(a,x=2)                   # 1
plot(assuming(sqrt(x^2),positive(x)),x,-2,2)
```

The [scientific-language plan](docs/plans/scientific-language.md) distinguishes delivered S0/S1 and S2's conditions/assumptions packets from future work. Research covers [plotting](docs/research/plotting.md), [physics and numerics](docs/research/physics-and-numerics.md), and [statistics](docs/research/statistics-and-data.md). Performance changes require measured end-to-end gains under ADR 0003.

## Repository

```
AGENTS.md      agent entry point; links to the canonical operating manual
kernel/        maintained core, optional plot host, specs, examples, tests, benchmarks
extensions/    VS Code language extension and local VSIX build
docs/          guides, design, roadmap, research, reports and generated plot images
spikes/        isolated historical prototypes, kept for reference
branding/      saved logo artwork and design notes
```

The [documentation index](docs/README.md) is the navigation hub. Start with
[vision](docs/vision.md) for the why, [architecture](docs/architecture.md) for how
it fits together, and [language direction](kernel/LANGUAGE_DESIGN.md) for the
long-term design. Contributors and agents start with [AGENTS.md](AGENTS.md).

---

<div align="center">
<sub>The logo is a Computer Modern <b>L</b> on graph paper, with the end-of-proof square <b>□</b>.</sub>
</div>
