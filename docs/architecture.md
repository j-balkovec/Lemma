# Architecture

The Lemma Math core is a Python library in `kernel/lemma_math/`, with SymPy providing algebra. Python and SymPy are the chosen ongoing architecture ([ADR 0003](decisions/0003-python-sympy-core.md)). The language rules themselves are in the [specification index](../kernel/specs/README.md); the direction is in [LANGUAGE_DESIGN.md](../kernel/LANGUAGE_DESIGN.md).

The [documentation index](README.md) separates user guides, delivered contracts,
future plans, research and measured evidence. All versioned specs live with the
kernel; research lives under [docs/research](research/README.md), and raw benchmark
snapshots under [docs/benchmarks/data](benchmarks/data/). Package, test and example
paths remain independent of documentation organization.

## The pipeline

```
source line
  -> lexer.py        tokens, each with its original line and column
  -> pratt.py        expressions: binding powers, implicit multiplication, calls, indexing
     parser.py       statements and commands: definitions, integrate, solve, lim, sum, ...
     forms.py        named forms (diff, integrate, limit, sum, at) lowered to AST nodes
  -> ast.py          immutable syntax values, independent of SymPy
  -> evaluator.py    AST -> SymPy, against an explicitly passed environment
     operations.py   scalar calculus that keeps the shape of structured values
     structured*.py  entrywise arithmetic, indexing, linear algebra, with shape checks
     templates.py    definition-time capture for shape-generic functions
     conditions.py   explicit predicates and conditional substitution/calculus guards
     assumptions.py  local symbol refinement, domain checks and conditional lifting
  -> values.py       immutable values, including explicit conditional scalars/predicates
  -> rendering.py    presentation snapshots: plain text and LaTeX
  -> results.py      what callers get back: value, text or error results
  -> plot_capture.py exact scalar curves and local plot binding -> PlotValue
     plotting.py     bounded pure sampling -> PlotData (segments/gaps/warnings)
```

`session.py` ties it together. A `Session` owns the bindings for one program and evaluates lines in order; that is the only place state lives.

The separate `lemma_host` package renders immutable plot data through optional
Matplotlib. A bounded JSON worker covers evaluation/sampling/rendering under a
deadline; the parent owns export and exact child cleanup. Host font caches persist
across workers for startup performance, without storing mathematical state.

## Editor and notebook hosts

[ADR 0008](decisions/0008-vscode-and-jupyter-hosts.md) adds two sibling hosts;
neither is imported by the language core:

```
VS Code native providers -> bounded JSON worker in lemma_tooling -> parser/AST
standard Jupyter frontend -> lemma_jupyter -> per-kernel Session
                                         -> optional lemma_host PNG rendering
```

The extension in `extensions/vscode/` owns TextMate highlighting and native
completion, hover, signature, definition, symbol and diagnostic providers. The
Python analysis worker uses the reference parser without evaluating documents.
A shared help catalog serves both hosts. Python locations remain code points;
the editor explicitly maps them to UTF-16. Analysis children use fixed isolated
launchers, argument arrays, input/output/deadline budgets and Workspace Trust.
The VSIX includes a generated copy of maintained Python sources.

The optional Jupyter adapter owns transport and a Session for each kernel.
Cells execute sequentially when requested, stop at their first error, and retain
earlier successful definitions. Standard interruption/restart controls handle
execution; restart recreates state. Host 0.2.0 publishes passive HTML with native
MathML, text/LaTeX alternatives and embedded PNG plots under
[ADR 0009](decisions/0009-notebook-presentation.md). Conversion is bounded and
validated; unsupported formulas retain their exact text. Function definitions
default to readable text, and cell-local host comments select display/font size.
Plot bundles omit LaTeX so its summary cannot outrank the image. A saved-output
repair path updates presentation without re-evaluating source or altering state.
Editor intelligence follows preceding source; kernel completion follows executed
bindings. Neither automatically recomputes edited cells. These host policies do
not alter v0.6 mathematics or `Session.run`'s continue-after-error behavior.

## Boundaries

- **Syntax is backend-independent.** The lexer, parser and AST never import SymPy. This keeps grammar and source-coordinate tests independent of algebra and makes the syntax layer easier to maintain.
- **Values hide the backend.** SymPy objects stay private inside `values.py`; callers see Lemma values and rendered output, never raw CAS types ([kernel ADR 0001](../kernel/specs/decisions/0001-semantic-values.md)).
- **Structured values are explicit.** Lists, vectors and matrices are distinct kinds with exact one-based indexing and no implicit conversions ([kernel ADR 0002](../kernel/specs/decisions/0002-structured-values.md)).
- **Errors are values.** `errors.py` is internal control flow; `Session` turns every failure into an `ErrorResult` with a 1-based line and column (Python code points) and a suggestion. `diagnostics.py` holds the exact wording contract for shape errors.
- **No I/O.** The library never prints, reads files, opens sockets or runs Python source, and it does not use SymPy's string parsers. Timeouts, cancellation and process isolation belong to whatever host runs it.

## Evaluation model

- Definitions capture current values eagerly. Recomputing an edited program means a fresh `Session` and top-down evaluation.
- Calculus variables and summation indices are local; they shadow session values without changing them.
- Substitution with `at(...)` is simultaneous and cannot capture internally bound variables.
- Numbers are exact unless asked otherwise (`N(...)`, `approx`, at SymPy's default 15 significant digits).
- [v0.5 conditions](../kernel/specs/v0.5.md) add distinct Boolean values and ordered
  piecewise AST evaluation. Numeric MathValue stays unchanged. Template functions
  preserve branch order; captured CAS values use simultaneous substitution and can
  lose domain obligations through simplification. Piecewise calculus is deferred.
- [v0.6 scopes](../kernel/specs/v0.6.md) preserve explicit DomainAssumption values
  in a flat ConditionalValue. Scalar arithmetic, calls, transforms and simultaneous
  substitution combine requirements; plot sampling checks them before evaluation.
  Fresh intrinsic symbols refine copied free expressions and are restored on scope
  exit; bound variables retain lexical shadowing. No global assumption context is
  used. Conditional collections, equations/calculus and integer line plots reject.

## Testing

`kernel/tests/` is the conformance suite: parser and LaTeX goldens, operations, diagnostics, structured programs, and every example in `kernel/examples/` run end to end. Gradients in the neuron examples are checked against independent finite differences. Performance cases warm the process, clear SymPy's cache before each sample and require p95 under 200 ms.

## Performance changes

Profile representative programs before choosing an optimization. Consider a native extension, including Rust, only when measurements identify a specific bottleneck and an implementation demonstrates an end-to-end improvement. Keep any such extension behind the existing library boundaries and preserve exact values, text, LaTeX, diagnostics and source positions through the conformance suite. Judge performance claims by those measurements ([ADR 0003](decisions/0003-python-sympy-core.md)).

## Prototype

[spikes/s3-lemma-math](../spikes/s3-lemma-math/README.md) is the first prototype that proved the approach ([ADR 0001](decisions/0001-lemma-math-on-sympy.md)). It is kept for reference and is not part of the maintained language. The [spike index](../spikes/README.md) distinguishes its historical S3 label from the current roadmap stage.

## Scientific extension status

Plots are implemented under [v0.4](../kernel/specs/v0.4.md); predicates and scalar
piecewise functions under [v0.5](../kernel/specs/v0.5.md) and
[ADR 0006](decisions/0006-conditions-and-piecewise.md). Scoped explicit facts and
conditional scalar values are [v0.6](../kernel/specs/v0.6.md) under
[ADR 0007](decisions/0007-scoped-assumptions.md). Quantities, conditional
solutions, numerical trajectories and distributions in the [delivery plan](plans/scientific-language.md)
remain future work requiring specifications and public-boundary ADRs.

For plotting, [ADR 0004](decisions/0004-plot-values-and-host-rendering.md)
separates captured mathematical values, bounded sampling, renderer-independent
data and host-owned display/export. Plotting windows, files, browsers and optional
rendering libraries belong to the host. The no-I/O/no-source-execution core
contract above is unchanged. Future numerical solvers similarly need explicit
precision/status/provenance and host cancellation rather than hidden global state.
