# Lemma Math

A pure Python implementation of [v0.2](specs/v0.2.md) and
[v0.3 structured math](specs/v0.3.md), [v0.4 plots](specs/v0.4.md), and
[v0.5 conditions](specs/v0.5.md) and [v0.6 scoped assumptions](specs/v0.6.md), with typed
mathematical values and composable operations over SymPy. S0 closed the six
known v0.3 regressions; see the [implementation record](../docs/plans/s0-s1-implementation.md). The
[language direction](LANGUAGE_DESIGN.md) describes where it is heading. The original
[v0 spec](specs/v0.md) and
[ADR 0001](../docs/decisions/0001-lemma-math-on-sympy.md) record its starting point.

Python with SymPy is the maintained architecture
([ADR 0003](../docs/decisions/0003-python-sympy-core.md)). Lemma owns language
semantics; SymPy provides exact algebra and scalar text/LaTeX rendering. Future
native acceleration requires a measured bottleneck and an end-to-end improvement
while preserving the conformance suite.

The [specification index](specs/README.md) lists versions and language decisions.
The [documentation index](../docs/README.md) links guides, research and release
evidence. Historical structured-math research lives in
[docs/research/structured-math](../docs/research/structured-math/README.md).

## Development

Run from this directory:

```sh
uv sync --python 3.12
uv run pytest
uv run ruff format .
uv run ruff check .
uv run mypy --strict .
```

Python 3.11+ is required. SymPy is the only direct runtime dependency; pytest,
ruff, and mypy are development tools. The lockfile pins resolved dependencies.
The project deliberately uses `package = false` and pytest's `pythonpath` instead
of an editable installation: hidden `.pth` files on macOS Desktop can break imports.
SymPy is the untyped algebra boundary. The optional Matplotlib host imports may
be absent in core-only environments; installed renderer APIs and all project
source remain strictly checked. Optional notebook dependencies are installed with
`uv sync --extra plotting --extra notebook`; the pure core still needs only SymPy.

## VS Code and notebook hosts

The [VS Code extension](../extensions/vscode/README.md) adds `.lemma` highlighting,
completion, hover, signatures, definitions and parse-only live diagnostics.
`lemma_tooling/` owns its bounded JSON analysis worker and shared help catalog.
It parses with the maintained parser and never evaluates while typing.

`lemma_jupyter/` is an optional standard Jupyter adapter. Each kernel owns one
Session; explicit cell execution publishes text/LaTeX and optional PNG plots.
Host 0.2.0 adds left-aligned HTML/MathML and text disclosure controls, plus
`#% display auto/text/math` and `#% font-size 12..32` host comments. Function
definitions default to text; plots remain graphical in text mode. Kernel picker
labels identify the host version. [ADR 0009](../docs/decisions/0009-notebook-presentation.md)
records the optional converter and safe fallback; core presentations are unchanged.
A cell stops at its first error, preserving earlier successful definitions.
Restart clears state; edited cells do not automatically replay later cells.
This host policy differs deliberately from `Session.run`, which continues after
errors. The mathematical results themselves are unchanged.

```sh
uv sync --python 3.12 --extra plotting --extra notebook
uv run --extra plotting --extra notebook python -m lemma_jupyter.install --user
```

Open [getting-started.ipynb](examples/notebooks/getting-started.ipynb) in a Jupyter
frontend and select **Lemma Math**. See the [guide](../docs/guides/vscode-notebooks.md)
and [ADR 0008](../docs/decisions/0008-vscode-and-jupyter-hosts.md) for trust,
source-versus-executed completion and installation details. Hosts own all I/O;
`lemma_math/` has no dependency on them.

## Public API

`Session.evaluate(source, line=1)` returns a typed mathematical result. Its
`ValueResult.value` is a `ScalarValue`, `ListValue`, `VectorValue`, `MatrixValue`,
`FunctionValue`, `SolutionValue`, `PlotValue`, `BooleanValue`, or `ConditionalValue`;
`ValueResult.presentation` holds the derived text/LaTeX output. Blank/comment lines
return `TextResult`; invalid input returns `ErrorResult`. Optional `document_id`
and `revision` keywords on evaluate preserve plot source identity. Backend fields on values
are private and are not a supported client API.

```python
from lemma_math import ScalarValue, Session, ValueResult

session = Session()
session.evaluate("f(x) = x^3")
session.evaluate("g = f'")
result = session.evaluate("g(2)")
assert isinstance(result, ValueResult)
assert isinstance(result.value, ScalarValue)
assert result.value.is_numeric
assert result.presentation.text == "12"
```

The compatible display API remains available:

```python
from lemma_math import ErrorResult, MathResult, Session, TextResult

session = Session()
definition = session.eval_line("f(x) = x^2", line=1)
result = session.eval_line("f'(x)", line=2)
assert isinstance(result, MathResult)
assert result.latex == "2 x"

bad = session.eval_line("x^", line=3)
assert isinstance(bad, ErrorResult)
assert (bad.error.line, bad.error.column) == (3, 3)
assert bad.error.suggestion

comment = session.eval_line("# note", line=4)
assert isinstance(comment, TextResult)
assert comment.text == ""
```

`Session.eval_line(source: str, line: int = 1) -> Result` returns a frozen, slotted
discriminated union:

| Type | `kind` | Payload |
| --- | --- | --- |
| `MathResult` | `"math"` | `text` and `latex` strings |
| `TextResult` | `"text"` | `text`, currently empty for blank/comment lines |
| `ErrorResult` | `"error"` | `error: MathError` |

`MathError` contains `message`, `line`, `column`, and `suggestion`. Coordinates are
1-based Python code points in the original input; tabs count as one character.
Pasted-symbol normalization preserves these positions. An invalid line origin
returns an error at `(1, 1)`. Hosts that work in UTF-16 offsets, as most editors
do, must map these coordinates.

User mistakes and backend evaluation failures return errors. Unexpected backend
failures have a generic diagnostic at column 1, without exposing exception text.
A failed definition leaves previous bindings intact, including when rendering
fails. Display results never expose AST or SymPy objects. Plain text is SymPy's
display spelling, not guaranteed to be valid Lemma input (`**`, `E`, `I`, `oo`).

`Session.run(source: str) -> tuple[Result, ...]` evaluates a document top-down,
including blank lines, and continues after errors. It accepts LF and CRLF.
`eval_line` accepts exactly one line, even when a comment precedes a newline.
Use a **new Session** when recomputing an edited document: definitions capture
current values, including called functions, rather than looking them up lazily.
Calls on one Session are sequential; separate documents use separate instances.

The lemma_math core has no protocol, serialization, REPL, stdio handling or file access. The
library never writes to stdout. It does not execute Python source or use SymPy's
string-expression parsers. Result echoing and document formats belong to
hosts built on the library.

## Supported behavior and pending spec decisions

v0.2 adds forms that compose in definitions and arithmetic: `diff(expr,x)`,
`integrate(expr,x[,a,b])`, `limit(expr,x,a)`, `sum(expr,k,a,b)`, transformations,
and `at(expr,x=value,...)`. Substitution is simultaneous, targets are scoped
symbols, and replacements cannot capture internally bound variables. Function
aliases (`g=f`, `g=sin`) and derivative functions (`g=f'`) are reusable values.
See the [specification](specs/v0.2.md) for exact arities, scope, and errors.

- Exact integers, decimals, scientific notation, fractions, and right-associative
  powers. Unary minus binds below powers; unary plus is rejected. Adjacent numeric
  literals are rejected rather than interpreted as multiplication or a mixed number.
- Whole ASCII identifiers; `xy` is one name. If an undefined joined name can be
  split into two existing definitions, evaluation asks for `x y` or an explicit
  definition of `xy`.
- Implicit multiplication, with `name(...)` treated as a call and `name (...)`
  as multiplication. Unknown calls suggest multiplication or defining the function.
  Bare division followed by implicit multiplication is rejected: write `(1/2)x`,
  `1/2*x`, or `1/(2x)` to disambiguate `1/2x`.
- Value/function definitions, local parameters, eager capture, later shadowing,
  simultaneous argument substitution, and univariate prime derivatives.
  `f'` without arguments is a derivative function value; primes on multi-variable
  functions remain ambiguous and return errors.
- `d/dx expr` is a first derivative, including partial differentiation of
  multi-variable expressions. Ordinary algebra in a variable named `d` still works.
  Higher-order or mixed forms such as `d^2/dx^2` are rejected. Multi-letter
  differentials require a space: `d/d velocity expr`, `integrate expr d velocity`.
  Only a single ASCII letter may be attached to `d` (`dx`, `dt`). A trailing
  `delta` is never silently interpreted as `d elta`.
- Indefinite/definite integrals with symbolic, compound, or infinite bounds.
  Reversed definite bounds keep the usual signed-integral meaning.
- Finite limits check both directions; unequal or unresolved sides return an
  error. Approaches to `inf` and `-inf` use their inherent direction. Oscillatory
  limits return errors. Compound limit bounds require parentheses, followed by
  a space before the body: `lim x->(a+1) expr`. One-sided suffixes are rejected.
- `simplify`, `expand`, `factor`, `approx`, and inclusive `sum expr, k = a..b`.
  Numeric summation bounds must be integers or infinities. Provably reversed sum
  bounds return an error pending a decision on empty sums versus SymPy's reversed
  sum convention. Symbolic formulas otherwise follow SymPy.
- Calculus variables and summation indices are local symbols that shadow session
  values without changing them. Endpoints use the outer session environment.
- `N(expr)` also works within expressions. Both it and `approx expr` use SymPy's
  default `evalf()` precision (15 significant digits); extra precision arguments
  are rejected. Commands remain available; the corresponding parenthesized forms
  compose as expression operands. Higher/mixed derivatives use nested `diff` calls.
- `solve` uses SymPy's default complex domain and default sort key. An omitted
  variable is inferred only when exactly one free symbol remains. Identities
  return an explanatory error rather than an incorrect "no solution" result.
- `pi`, `e`, `i`, `inf`, `N`, and mathematical-form keywords cannot be rebound while
  constant shadowing and warnings remain unspecified. `sin cos tan asin acos atan exp ln
  log sqrt abs` are built in.
- Input uses ASCII syntax. The spike's pasted `π θ ∞ √` conveniences are retained
  with ASCII-only suggestions. General Unicode syntax and **all** LaTeX input
  aliases remain out of scope for this version. This is the current grammar, rather
  than a permanent ASCII-only constraint.

The v0.2 additions reserve `diff`, `limit`, and `at`; earlier bindings using those
names require renaming. The remaining conservative v0 choices are recorded in
the v0 spec. ADR 0001 and ADR 0002
remain Proposed; accepting them requires the author's decision.

## Validation and limits

The [executable examples](examples/README.md) cover a neuron loss/update, physics,
and statistical likelihoods. Neuron gradients are checked against independent
finite differences for squared-error and binary-cross-entropy objectives.

The tests cover the original prototype spike S3 acceptance criteria, AST/LaTeX goldens, the v0 operations,
error locations, recovery, independent sessions, and stdout silence. Each prototype S3
performance case warms the process, then times 100 fresh-session scenarios with
SymPy's memo cache cleared before every sample; warm p95 must stay below 200 ms.
This does not establish a latency bound for arbitrary integrals, limits, or solves.

The core is synchronous. The separate optional plot host implements process
isolation/deadlines; direct core calls remain synchronous. SymPy can
return conditional or unevaluated symbolic expressions; their LaTeX is not
guaranteed to render cleanly in every LaTeX renderer.

## Plotting and next stages

`plot(x^2)`, `plot(f(x))` and explicit finite ranges are implemented. Install only
the optional renderer and export with:

```sh
uv sync --extra plotting
uv run --extra plotting python -m lemma_host --expr 'plot(x^2)' --output square.svg
```

The [plotting guide](../docs/guides/plotting.md) covers multiple curves, eager
capture, domains, warnings and deadlines. `sample_plot` produces immutable
`PlotData` without renderer imports or I/O; existing display APIs return summaries.
Structured-function metadata is conservative before argument shapes are known;
evaluated scalar curves determine plot inference exactly.

The first S2 slice is implemented in v0.5: comparisons, Boolean logic, unresolved
predicates and scalar `piecewise(value,condition,...,fallback)`. BooleanValue is
distinct from numeric values and exposes `truth: bool | None` and free-symbol
names. See the [conditions guide](../docs/guides/conditions.md) for eager capture,
short circuiting, predicate functions and conditional plots.

Piecewise calculus is explicitly deferred, including backend-generated conditional
inputs. Simultaneous substitution does not replay source branch order, and
simplification can erase domain obligations. These versioned limits are specified
in v0.5. v0.6 adds `assuming(expr,real(x),positive(y),...)` and ConditionalValue:
explicit requirements survive scalar arithmetic, logic, calls, transforms and
simultaneous substitution, including constant payloads. DomainAssumption exposes
its property/text/free names; backend subjects remain private. Plots retain and
check requirements before sampling. See the [assumptions guide](../docs/guides/assumptions.md).

Conditional collections, calculus, equations and discrete plotting remain explicit
errors until specified. Ordinary unwrapped values retain their prior behavior;
this packet does not infer every historical algebraic domain hole. Remaining
[planned stages](../docs/plans/scientific-language.md) include conditional solution
sets, precision/options, modules, numerics, quantities/constants and statistics.
