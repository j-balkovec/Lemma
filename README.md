<div align="center">

<img src="branding/logo.png" alt="Lemma logo" width="148">

# Lemma

**A small language for writing math the way you would on a whiteboard,<br>and getting exact answers back.**

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)](docs/system_requirements.md)
[![SymPy](https://img.shields.io/badge/backend-SymPy-3B5526?logo=sympy&logoColor=white)](docs/decisions/0001-lemma-math-on-sympy.md)
[![Language v0.3](https://img.shields.io/badge/language-v0.3-C8B08A)](kernel/specs/v0.3.md)
[![uv](https://img.shields.io/badge/managed%20with-uv-DE5FE9?logo=uv&logoColor=white)](https://docs.astral.sh/uv/)
<br>
[![Status: pre-alpha](https://img.shields.io/badge/status-pre--alpha-C8B08A)](docs/roadmap.md)
[![mypy strict](https://img.shields.io/badge/mypy-strict-2A6DB2)](kernel/pyproject.toml)
[![ruff](https://img.shields.io/badge/lint-ruff-D7FF64?logo=ruff&logoColor=black)](kernel/pyproject.toml)

[Tour](#a-quick-look) · [Spec](kernel/specs/v0.3.md) · [Design](kernel/LANGUAGE_DESIGN.md) · [Roadmap](docs/roadmap.md) · [Decisions](docs/decisions/)

</div>

---

I wanted to type `f'(x)` instead of `diff(f(x), x)`, keep definitions around, and get exact answers I can trust. Lemma is that: a plain-text math language with a whiteboard feel, evaluated by SymPy underneath.

It is early. The language is specified, tested and usable from Python today; there is no command-line tool or editor support yet.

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

The full rules live in the [v0.2](kernel/specs/v0.2.md) and [v0.3](kernel/specs/v0.3.md) specs. The [examples](kernel/examples/) are real programs: a sigmoid neuron with its gradients, a three-input neuron, batch loss, kinetic energy, Gaussian likelihoods and a linear system. The test suite runs every one of them.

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

## Where it's going

Python with SymPy is the long-term core architecture: Lemma owns language semantics, while SymPy supplies exact algebra and rendering. Keeping that boundary preserves the existing results and presentation; the tests remain the conformance suite. Rewriting the front end alone would still require Python and SymPy, so it would not deliver a self-contained native binary. [ADR 0003](docs/decisions/0003-python-sympy-core.md) records this decision.

The proposed [roadmap](docs/roadmap.md) makes plotting the first new feature priority after closing the known structured-math regressions: `plot(x^2)` and `plot(f(x))`, with explicit ranges and an existing rendering library. These calls are **not supported yet**. Next come scientific foundations, numerical solvers and richer linear algebra, physical constants with units, statistics, and selected advanced physics packages.

The [scientific-language plan](docs/plans/scientific-language.md) includes the Wolfram comparison, dependencies, acceptance programs and release gates. Research covers [plotting](docs/research/plotting.md), [physics and numerics](docs/research/physics-and-numerics.md), and [statistics](docs/research/statistics-and-data.md). These are documentation proposals, not implemented features. Performance work still requires profiling and measured end-to-end gains under ADR 0003.

## Repository

```
kernel/        the language: lemma_math package, specs, examples, tests, research notes
docs/          vision, roadmap, architecture, engineering standards, decisions
spikes/        the first SymPy prototype (S3), kept for reference
branding/      the logo and the script that renders it
```

Start with [docs/vision.md](docs/vision.md) for the why, [docs/architecture.md](docs/architecture.md) for how it fits together, and [kernel/LANGUAGE_DESIGN.md](kernel/LANGUAGE_DESIGN.md) for the language direction.

---

<div align="center">
<sub>The logo is a Computer Modern <b>L</b> on graph paper, with the end-of-proof square <b>□</b>.</sub>
</div>
