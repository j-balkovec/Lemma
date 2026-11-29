# Scientific-language delivery plan

Status: **S0/S1 and S2 conditions/scoped-assumptions packets delivered 2026-11-28; remaining S2/S3–S6 proposed**. This plan originated
2026-11-27. The [v0.4 spec](../../kernel/specs/v0.4.md) now owns implemented plot
semantics; research examples beyond that contract remain candidates. See the
[implementation record](s0-s1-implementation.md) for commands, evidence and limits.

## Target and recommendation

Make Lemma useful for a complete scientific task: derive a model, state its domain
and units, solve or approximate it, inspect a plot, compare data and reproduce the
result. Keep Python/SymPy as the maintained core. S1 delivered plot values and
PNG/SVG export through the host boundary. The current product priority is the
editor-first workflow in [ADR 0010](../decisions/0010-editor-first-host.md),
not a second notebook host.

Wolfram's [documentation center](https://reference.wolfram.com/language/) is the
capability map: symbolic/numeric computation, visualization, probability, physical
quantities and reusable programs belong together. The proposed subset and ordering
below are Lemma design judgments, not Wolfram's recommendations. Full product
parity and universal solutions to the hardest physics problems are not credible
release criteria. Choose bounded problem families with independent mathematical
evidence. The [roadmap](../roadmap.md) is the short status view.

## Verified starting point

Snapshot: existing core at `3d9146a`, inspected 2026-11-27. The preceding validation
run recorded 797 passing tests and six documented L2 failures; formatting flagged
two existing files and strict typing flagged one existing test error. These are
baseline observations, not new validation results or completed fixes in this task.

| Capability            | Working scope                                                                     | Gap that matters                                                               |
| --------------------- | --------------------------------------------------------------------------------- | ------------------------------------------------------------------------------ |
| Symbolic scalar math  | Exact numbers, pi/e/i/inf, calculus, scalar solve, transformations                | Explicit domains, conditions, sets, assumptions, broader special functions     |
| Functions and capture | Eager immutable functions, aliases, derivative functions and structured templates | Local bindings/modules, richer argument/result kinds and namespaces            |
| Linear algebra        | Matrices/vectors, contractions, complex leaves, conservative exact `linsolve`     | General systems, least squares, eigenvalues, SVD, sparse/numerical diagnostics |
| Data reductions       | Lists, map, mean/total, lengths and shapes                                        | Missing data, variance conventions, distributions, sampling and inference      |
| Presentation          | Text/LaTeX, source spans and suggestions                                          | Plot values, rich host output, export and discoverable help                    |
| Numerical execution   | `N`/`approx` at 15 significant digits                                             | Precision/tolerances, numerical solvers, resource control and provenance       |

Evidence: [v0.3](../../kernel/specs/v0.3.md),
[values](../../kernel/lemma_math/values.py),
[Session](../../kernel/lemma_math/session.py),
[linear algebra](../../kernel/lemma_math/structured_linalg.py) and the
[tests](../../kernel/tests/). Existing matrices are not missing features.

## Capability map inspired by Wolfram

| Area                        | Lemma target                                                                                       | Delivery                                              |
| --------------------------- | -------------------------------------------------------------------------------------------------- | ----------------------------------------------------- |
| Function/data visualization | Real curves first; data plots, parametric/polar, fields, contours and surfaces later               | S1, then S3–S6                                        |
| Assumptions and domains     | Scoped real/complex/positive/integer assumptions; conditional simplification and explicit unknowns | S2                                                    |
| Equations and inequalities  | General systems, exact solution sets/conditions; distinct numerical root results                   | S2–S3                                                 |
| Numerical precision         | Preserve exact defaults; explicit working precision and accuracy metadata                          | S2–S3                                                 |
| Linear algebra              | Exact and numerical decompositions, eigenmodes, least squares and explicit Hermitian products      | S3                                                    |
| Physical computation        | Quantity values, conversions, versioned constants, ODEs and selected physics packages              | S4, S6                                                |
| Probability/statistics      | Distributions as values, exact/numeric probability, reproducible samples and fitting               | S5                                                    |
| Programming/workflows       | Relations, piecewise, local bindings, reusable modules, options and help                           | S2; explicit editor execution and inspector delivered |
| Advanced mathematics        | Transforms, vector calculus, tensor/coordinate semantics, selected PDE workflows                   | S6 research gates                                     |

Comparison sources: Wolfram's
[function visualization](https://reference.wolfram.com/language/guide/FunctionVisualization.html),
[assumptions/domains](https://reference.wolfram.com/language/guide/AssumptionsAndDomains.html),
[equation solving](https://reference.wolfram.com/language/guide/EquationSolving.html),
[precision](https://reference.wolfram.com/language/guide/NumericalEvaluationAndPrecision.html),
[linear algebra](https://reference.wolfram.com/language/guide/MatricesAndLinearAlgebra.html),
[probability/statistics](https://reference.wolfram.com/language/guide/ProbabilityAndStatistics.html),
and [package development](https://reference.wolfram.com/language/guide/PackageDevelopment.html.en).
These references establish breadth; they do not establish Lemma backend parity.

## Dependency order

```mermaid
flowchart TD
    S0["S0: Close L2 and clean baseline"] --> S1["S1: Plot values + minimal host"]
    S0 --> S2["S2: Scientific language foundations"]
    S2 --> S3["S3: Numerical computation"]
    S2 --> S4["S4: Quantities and constants"]
    S2 --> S5["S5: Statistics and data"]
    S3 --> P["Validated physics workflows"]
    S4 --> P
    S1 --> P
    S3 --> N["Numerical inference + data plots"]
    S5 --> N
    S1 --> N
    P --> S6P["S6: Selected advanced physics packages"]
    N --> S6N["S6: Selected advanced statistics packages"]
```

Plotting and foundation design can proceed in parallel with disjoint interfaces.
No implementation stage merges on a newly failing baseline. Existing failures
must be resolved in S0 rather than hidden with blanket expected-failure markers.
Statistics need not wait for every physics package, and units/constants need not
wait for every numerical solver. A release includes the complete user workflow
and its host support, not just an internal value type.
Advanced packages depend on the foundations they actually use; statistical
inference does not block a diffusion package, nor do physical units block all
time-series work. The graph shows representative branches, not universal gates.

## S0: establish the baseline — completed

Deliver six targeted regression fixes: two calculus free-symbol metadata cases,
structured derivative presentation, leaked hygiene names in indexing errors,
missing builtin-domain error spans and structured-substitution shadowing. Clean
the existing formatting and test typing errors without weakening checks. Run the
full Python suite and all examples. Record commands, versions, counts and warm
acceptance timings in release evidence.

Exit: all current tests pass, strict types/lint/format pass, no output/coordinate
regressions and no unreviewed semantic changes. The six failures are known work,
not a reason to silently change specifications in this documentation task.

## S1: first useful plots — implemented

Deliver the [plotting design](../research/plotting.md) and resolve
[ADR 0004](../decisions/0004-plot-values-and-host-rendering.md). Candidate calls:

```text
plot(x^2)
f(t) = sin(t)/t
plot(f(x), x, -10, 10)
plot([sin(x), cos(x)], x, -pi, pi)
```

The short form infers one remaining free symbol and shows its default domain.
The explicit form binds only its variable locally; parameters capture current
values, endpoints use the outer scope and existing function capture remains eager.
No strings, named options or namespaces are required for this first slice.

Deliver captured plot values, bounded real sampling, segmented domain gaps,
partial-result warnings and a minimal local host with PNG/SVG export/viewing.
Recommend optional Matplotlib. Keep stable text/LaTeX summaries for old display
APIs. Core evaluation does not open windows or write files. Distinguish plot
construction, sampling and host errors, including entirely invalid intervals.
Finite samples do not certify continuity or complete feature coverage.

Exit: analytical x^2/sin/cos checks, shadowing and eager capture, pole/domain/
oscillation fixtures, deterministic bounded work and a clean headless
install-to-visible-plot workflow. Measure construction, sampling, rendering and
cold import separately; no latency numbers are claimed in this plan.

## S2: foundations before breadth

The first slice is implemented in [v0.5](../../kernel/specs/v0.5.md): comparisons,
booleans, unresolved predicates, guarded scalar piecewise functions and conditional
plots. [ADR 0006](../decisions/0006-conditions-and-piecewise.md) and the
[implementation record](s2-conditions.md) specify compatibility and limits.
Piecewise calculus is deferred and stored-value substitution does not replay branch
order. [v0.6](../../kernel/specs/v0.6.md) now adds scoped finite-real/sign/integer
facts and conditional scalar values under [ADR 0007](../decisions/0007-scoped-assumptions.md).
Its [implementation record](s2-assumptions.md) covers validation and limits.
Explicit facts survive simplification, scalar composition, calls, substitution and
plot sampling. This does not infer every algebraic domain hole. Conditional
solution/result sets are the next contract; the rest of S2 below remains proposed.

This covers the old L3 symbolic-programming milestone. Specify in small slices:

- Relations/booleans, piecewise boundaries, three-valued unknown predicates,
  real/complex domains and conditional/empty/infinite solution sets.
- Scoped assumptions with stable symbol identity. A local positive assumption
  must not leak into another line or rewrite an already captured function.
- Local bindings, reusable modules and namespaces with explicit capture/import
  semantics; hosts supply source modules, never arbitrary Python imports or code.
- Strings and one options/records grammar before plot labels, solver tolerances,
  unit names and statistics policies grow incompatible notations.
- Immutable scientific-result metadata for conditions, approximate precision,
  status, warnings and provenance. Additive value variants require an ADR and
  an audit of exhaustive consumers.

Keep `N(expr)` and 15-digit `approx` behavior. A future precision form must
distinguish input precision from working precision; printing more digits cannot
recover lost information. Do not replace today's scalar solve display with
general solution-set formatting without a versioned compatibility decision.

SymPy's [assumption guide](https://docs.sympy.org/latest/guides/assumptions.html)
and [solveset documentation](https://docs.sympy.org/latest/modules/solvers/solveset.html)
motivate explicit symbol identity and unresolved sets. Preserve conditions rather
than flattening every backend answer to a finite list.

Exit: sqrt(x^2) under unrestricted/real/positive domains; piecewise at zero;
identity/contradiction/parametric systems; contradictory assumptions; local-name
hygiene; module isolation; option validation; old results unchanged.

## S3: numerical computation and linear algebra

Separate exact operations from numerical roots, quadrature, ODE initial-value
integration and optimization. Reuse established libraries. SciPy is a candidate
for machine-precision numerics, not a promise of arbitrary precision or symbolic
completeness. Preserve exact SymPy algebra.

Specify a constrained numerical evaluator for supported mathematical AST nodes;
unsupported operations return errors. Do not use arbitrary Python source, string
parsing or `lambdify` as an unreviewed shortcut. An evaluation budget cannot stop
a single expensive CAS call: hosts need cancellable worker isolation.

Specify tolerances, domains, brackets/initial conditions, units at boundaries,
iteration limits and algorithms. Numerical results expose convergence/failure,
available residuals/error estimates, conditioning/rank and backend/precision.
Estimates are not certified bounds unless the algorithm establishes that claim.

Extend matrices with determinant/rank, exact eigenproblems and decompositions,
then numerical eigen/SVD/least-squares/sparse operations as examples demand.
Keep bilinear dot and explicit conjugation; new Hermitian operations must say so.
Never silently turn singular exact `linsolve` into least squares.

Exit: bracketed analytic root, quadrature versus exact integrals, ODE trajectories
with tolerance refinement, linear residuals and rank deficiency, optimizer
status/gradient checks, complex conventions and controlled interruption. Sources
and independent oracles: [physics and numerics](../research/physics-and-numerics.md).

## S4: constants, quantities and physics

Mathematical constants already exist. Physical constants need dimensions and
metadata, not unqualified floats. Recommend namespaced access after S2; do not
reserve common names c, h or G. Ship a small offline, versioned table with source,
edition, SI units, exact/measured status and uncertainty. Defining constants and
their algebraic derivatives keep exact expressions; measured constants do not
become exact merely because their stored input is decimal.

Specify multiplicative units first, dimensional checks, conversions and
dimensionless elementary-function arguments. Distinguish absolute temperature
from differences before affine units. Preserve units on plot axes. Constants
alone do not implement correlated uncertainty propagation.

Exit: mixed-unit projectile, dimensionally correct kinetic energy/momentum,
driven/damped oscillator, coupled modes and a small quantum matrix example.
Trajectories, quantities and plots compose without dropping metadata. Detailed
oracles and advanced limits: [physics research](../research/physics-and-numerics.md).

## S5: statistics and data

Begin with numeric samples, summaries and plot-ready data. Choose sample/population
variance, quantiles, axes, missing/nonfinite and weighting rules before generic
commands. Preserve current all-entry mean behavior. Table ingestion belongs to a
host; data schemas and missing-value types require a separate specification.

Then add symbolic distributions/numerical probabilities, seeded sampling,
estimation, regression, intervals and tests. Distinguish distributions from random
variable identity/dependence. Session RNG state is explicit and transactional: a
failed line cannot unpredictably consume future draws. Record algorithm/backend
versions; a seed alone does not prove cross-version reproducibility.

Exit: exact summaries, normal/binomial identities, invalid parameters, RNG replay/
isolation/rollback, histogram normalization, rank/residual checks, confidence
versus prediction intervals and fit-plus-plot workflows. Candidate conventions
and oracles: [statistics research](../research/statistics-and-data.md).
Time series, MCMC and broad ML await separate requirements and diagnostics.

## S6: hard physics through bounded packages

Prioritize transforms/vector calculus, then selected PDE/tensor packages. Each
needs coordinate/basis/metric conventions, boundary data, coverage and unsupported
case errors. One-dimensional diffusion is a good first PDE oracle; it does not
establish general multiphysics capability. GR needs index variance/contraction/
coordinate tests; quantum work needs Hilbert-space/adjoint semantics.

Use manufactured/analytic solutions, conservation and refinement studies. Long
chaotic trajectories need invariant/statistical checks rather than unrealistic
pointwise equality. Ship documented problem families, not merely backend calls.

## Decision backlog and accepted foundations

| Decision                  | Recommended direction                                                                        | Evidence required                                                             |
| ------------------------- | -------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------- |
| Plot/API/host             | Accepted ADRs 0004/0005; implemented pure core and optional Matplotlib host                  | Delivered S1 records and current plotting tests                               |
| Reserved names/grammar    | Versioned plot binder, then unified options/namespaces                                       | Parser goldens and old-name migration cases                                   |
| Domains/general solutions | Scoped facts/conditional scalars accepted in ADR 0007; general solution sets remain proposed | v0.6 fixtures; conditional solver/domain/result contract still required       |
| Numerical backend         | Established SymPy/SciPy adapters where suitable                                              | Problem coverage, accuracy, interruption and pinned license audit             |
| Quantities/constants      | Own semantic contract; evaluate SymPy units/Pint/data adapters                               | Dimension/affine/exactness/edition fixtures                                   |
| Statistics/RNG            | Exact summaries first; explicit probability/RNG metadata                                     | Oracles, reproducibility and rollback                                         |
| Host/package              | Extension-first editor and session-inspection workflow                                       | Clean install, offline use, help, session lifecycle and cancellation contract |

Accepted plot/scoped-domain decisions above are implemented. Remaining entries
are proposals. SymPy stays the core dependency and Matplotlib the optional host;
Plotly, SciPy/NumPy, mpmath or a units library require evidence and a specific ADR
before acquiring a new role. Do not maintain invisible competing semantic policies.

Future solver, approximate-result and quantity designs must retain domain facts
alongside their own solution/precision/status/unit metadata. Do not discard a
ConditionalValue wrapper to fit a backend API. Canonical symbol restoration and
no global assumption context are established boundaries; extending conditional
calculus, structured algebra or discrete plotting needs a new explicit contract.

## Common gate and next work packet

Every implementation packet needs a spec/ADR as appropriate, parser/output
goldens, positive/negative API cases, independent oracles, resource limits, clean
existing checks, dependency/license evidence and a runnable user workflow. Keep
successful text, LaTeX, errors and positions as regression contracts. New behavior
is versioned; a broad Wolfram comparison score never substitutes for these checks.

S0/S1's packet is delivered: regression fixes, accepted ADRs, v0.4 semantics,
pure sampling, actual exports, reviewed host isolation and measured performance.
S2's relations/Boolean/piecewise packet is delivered in v0.5 and explicit scoped
assumptions/conditional scalars in v0.6. The owner then prioritized editing and
an extension-first interaction: the prior [VS Code/Jupyter implementation](vscode-notebooks.md)
is historical, and Jupyter support has been retired under
[ADR 0010](../decisions/0010-editor-first-host.md). The VS Code execution and
session-inspection workflow remains to be implemented. The next mathematical packet remains conditional
solution/result sets with finite/empty/infinite/unresolved outcomes and retained requirements.
Precision, strings/options and modules remain separate contracts. Reassess
priorities using real usage; dates follow evidence.
