# Plotting research and candidate design

Research date: **2026-11-27**. Historical proposal; S1's bounded 2D subset was
implemented 2026-11-28 under [v0.4](../../kernel/specs/v0.4.md). The
[guide](../guides/plotting.md) and implementation record own current behavior;
broader candidates here remain future work.
Read alongside the [roadmap](../roadmap.md), [architecture](../architecture.md)
and [Python/SymPy decision](../decisions/0003-python-sympy-core.md).

## Recommendation

Make reliable real-valued 2D plotting the next usable vertical slice: a Lemma
expression produces an immutable plot description, a bounded sampler produces
renderer-independent data, and a host displays or exports it. Recommend optional
Matplotlib for the first static renderer; add Plotly interaction later. Keep the
core usable with SymPy alone. Neither a graphical application nor a new CAS is needed.

Borrow Wolfram's coherence: one command for an expression or several curves,
explicit domains, meaningful defaults, exclusions and quality controls. Its
[Plot documentation](https://reference.wolfram.com/language/ref/Plot.html) explicitly
warns that finite sampling can miss features. Wolfram's broader
[function visualization guide](https://reference.wolfram.com/language/guide/FunctionVisualization.html)
provides the later capability map: parametric curves, surfaces, contours and fields.
Do not promise Wolfram compatibility or that every picture certifies mathematics.

## Starting point on 2026-11-27

The [AST](../../kernel/lemma_math/ast.py) has function calls but no plot form.
[Values](../../kernel/lemma_math/values.py) contain scalars, functions, solutions,
lists, vectors and matrices; there is no plot value. The public
[result unions](../../kernel/lemma_math/results.py) support text/math/error views
and semantic values. [Session](../../kernel/lemma_math/session.py) commits a
definition only after successful rendering and captures function definitions eagerly.
The [composition tests](../../kernel/tests/test_composition.py) and
[value tests](../../kernel/tests/test_values.py) pin this behavior.
The following design extends these contracts through a future spec and ADR.

## Proposed first-release syntax

All examples in this document are **future acceptance programs**, not current APIs.

```text
plot(x^2)
f(x) = x^2 sin(x)
plot(f(x))
plot(f(x), x, -5, 5)
plot([sin(x), cos(x)], x, -pi, pi)
plot(3, t, -2, 2)
```

Use positional forms with either one or four arguments. The four-argument form
is a binding form, like `diff(expr,x)`, rather than a normal eager function call.
Its second argument is a bare variable name; the last two are finite real scalar
bounds with lower < upper. Bounds evaluate in the surrounding environment before
the local binder is introduced. A bound that remains symbolic is an error.

In the one-argument form, evaluate with existing eager capture and infer exactly
one free symbol across all curves. Never pick alphabetically or privilege `x`.
The proposed default domain is **[-10, 10]**, displayed in metadata and the text
fallback. It is a convenience interval, not a physical model or inferred validity range.
Zero free symbols requires an explicit binder, including a constant function;
multiple free symbols requires an explicit binder and numeric parameter values.

```text
x = 3
plot(x^2)              # proposed error: no free plotting variable remains
plot(x^2, x, -2, 2)    # local x shadows session x; sample y = x^2
x                     # remains 3
```

Only the expression body receives the local binder; shadowing never mutates Session.
`a = x^2` after `x = 3` has already captured 9: `plot(a,x,-2,2)` is a constant curve.
`plot(a*x,x,-2,2)` with an unbound `a` reports the unresolved parameter; it does not
invent a slider or assign a value. An undefined function remains the existing error.
`plot(f)` is outside the first release: suggest `plot(f(x),x,-5,5)`.
Lists mean multiple scalar curves only; vectors/matrices do not silently become plots.

Adding the name `plot` to builtins needs a versioned reserved-name decision and
compatibility tests for existing programs defining that name. No names are reserved
by this research document. Named options, strings and option records need their own
grammar decision before examples such as `plot(..., title=...)` become valid notation.

## Proposed value and host boundary

New public types and result variants require an ADR before implementation:

| Proposed object | Responsibility |
| --- | --- |
| `PlotValue` | Immutable captured scalar curves, binder, exact domain, display metadata and original source spans/revision; private backend expressions |
| `SamplingPolicy` | Versioned numeric precision, initial mesh, refinement tolerance, maximum depth and evaluation budget |
| `PlotData` | Ordered finite real segments, exclusions/gaps, curve labels, domain, policy and completeness diagnostics |
| Host renderer | Convert data to an owned figure or export bytes; choose file paths, browser opening and UI |

Capture curve meaning when `PlotValue` is created, not when it is displayed.
Changing `f` or a numeric parameter later must leave the earlier plot unchanged.
Keep expressions exact until sampling; a picture is an approximation, never a new
exact mathematical answer. Do not reconstruct expressions from text or LaTeX.
Plots are not scalars: arithmetic, differentiation and matrix operations reject them.
Retain immutable original expression spans and document/revision identity for
deferred sampling errors; a host must not highlight a different edited revision.

Keep the existing text/math/error API compatible for old programs. A proposed
plain-text fallback identifies the curve count, variable, visible domain and warnings;
LaTeX may show the expression/domain but is not an image transport. A new rich host
API can carry the semantic plot plus plot data; finalize naming and discriminants in
the ADR. Do not place a Matplotlib/Plotly figure or raw SymPy object in public values.
Any plot assignment must retain the existing transactional definition behavior.

Sampling is a pure operation with an explicit policy and captured value; state and
cache ownership must be explicit, never global. Hosts own timeouts, worker isolation,
cancellation, file I/O and browser/UI actions. The core never calls `show`, saves a
file, imports `pyplot` or changes a plotting backend or global style.

## Numerical and domain correctness

Start with real scalar curves over finite intervals. Candidate reference evaluation:
SymPy `evalf` with direct numeric substitutions into the private expression, using
15 significant digits consistently with existing approximation behavior. See
[SymPy numerical evaluation](https://docs.sympy.org/latest/modules/evalf.html).
This is a correctness-first baseline to measure, not a performance claim.

Do **not** adopt `lambdify` casually: its official
[documentation](https://docs.sympy.org/latest/modules/utilities/lambdify.html)
states it uses `exec`. That conflicts with the current no-Python-source-execution
boundary. Initial sampling must avoid it, SymPy string parsers and user-supplied
Python callables. A later acceleration proposal needs a specific reviewed boundary,
allowlisted numeric operations and tests; “we sanitized the source” is insufficient.

The sampler must return finite real points only. Domain failures, complex outputs,
overflow and infinities create typed gaps, never silently drop imaginary parts or
serialize NaN/Infinity. Negative-domain `sqrt` and `ln` produce partial curves with
domain metadata. A proven empty real domain can return a located sampling error.
Zero valid samples alone means no valid points were found under the policy,
with unknown coverage; a narrow valid region may have been missed. Sampling
known undefined points must not fail the entire partially valid plot. A later
sampling failure does not roll back an already committed plot assignment;
structural construction errors, sampling diagnostics and host export failures
are separate outcomes, as proposed in ADR 0004.

Use deterministic initial sampling and bounded adaptive subdivision. A candidate
spike policy is 65 initial points, depth <= 10 and <= 4097 evaluations per curve;
these are proposed test settings, not measured defaults or promises of accuracy.
Include endpoints and deterministic interior probes. Record tolerances, precision,
algorithm version and limits in plot data so results are reproducible.
Cap total curves, vertices, bytes and aggregate evaluations as well as per-curve
limits. Counts/depth cannot bound a single expensive CAS call: the host needs
killable worker isolation and deadlines for both sampling and symbolic analysis.
Timeouts leave coverage unknown and must not be reported as mathematical emptiness.

Use bounded symbolic domain/singularity analysis where supported and split known
poles before connecting line segments. Large jumps and midpoint disagreement can
request refinement but cannot establish continuity. If analysis is inconclusive,
record unknown coverage; if a budget is exhausted, return partial data with a
visible warning. Never label such output complete or certified.
`1/x`, `tan(x)`, removable holes, cusps, narrow peaks and high-frequency waves all
need separate tests. Existing eager simplification can erase a removable hole;
plot the resulting value faithfully and document that source-domain provenance
is not currently retained. Do not silently change scalar simplification semantics.

No finite sampler can guarantee detection of all features: `sin(1/x)` accumulates
oscillations near zero, and a regular grid can alias `sin(200x)` to misleading
values. Expose sample/budget diagnostics, refine deterministically and permit future
explicit exclusions/domain subdivision. A smooth-looking curve is not an oracle.

## Renderer comparison and dependencies

| Candidate | Fit and limitations | Proposed role |
| --- | --- | --- |
| Matplotlib | Explicit Figure/Axes API; headless canvas; static output; dependency and font environment must be pinned | First optional host renderer |
| Plotly | Browser pan/zoom/hover; offline HTML can embed JS; larger artifacts and separate static-export dependencies | Later optional interactive adapter |
| SymPy plotting facade | Convenient expression plots and several backends; its sampling defaults/series contracts must not define Lemma semantics | Reference/spike only |

Matplotlib distinguishes explicit objects from `pyplot`'s implicit current figure
in its [API guide](https://matplotlib.org/stable/users/explain/figure/api_interfaces.html).
The [CanvasAgg example](https://matplotlib.org/stable/gallery/user_interfaces/canvasagg.html)
demonstrates Figure/canvas construction without `pyplot`. Prefer this host path with
explicit styles and no global configuration mutation. SVG/PNG exports, labels and
accessible text summaries are the first presentation targets; PDF can follow.

Plotly documents browser interaction and self-contained/offline HTML export, with
an embedded-JS size trade-off, in its [HTML export guide](https://plotly.com/python/interactive-html-export/).
Hosts must escape user-derived labels, avoid arbitrary HTML injection and make no
network request. Rendering a captured dataset does not resample when zooming;
adaptive viewport resampling is a later, explicit host request.

[SymPy plotting](https://docs.sympy.org/latest/modules/plotting.html) documents
2D/3D facilities and an adaptive algorithm using a random point near the midpoint.
Avoid inheriting randomness, unstable defaults, rendering side effects or generated
Python evaluation paths. Compare useful algorithms; own Lemma's data contract.

License sources checked: [SymPy BSD-style terms](https://raw.githubusercontent.com/sympy/sympy/master/LICENSE),
[Matplotlib license](https://raw.githubusercontent.com/matplotlib/matplotlib/main/LICENSE/LICENSE),
[Plotly.py MIT terms](https://github.com/plotly/plotly.py/blob/main/LICENSE.txt).
Retain required notices and audit transitive licenses for pinned releases in the
dependency ADR. No dependency is added or approved by this research.

## Future acceptance programs and oracles

Run each row in a fresh Session unless initialization is shown. These are future
spec fixtures: build parser/semantic goldens, numeric-data tests and host tests
before implementation. Screenshots alone never establish mathematical correctness.

| Future program | Required oracle |
| --- | --- |
| `plot(x^2)` | One curve, binder x, domain [-10,10]; samples agree with x*x within specified numeric tolerance |
| `f(x)=x^2` then `plot(f(x),x,-2,2)` | Same curve data as direct x^2 under identical policy |
| `plot([sin(x),cos(x)],x,-pi,pi)` | Two ordered curves; independent sample checks at 0 and endpoints; deterministic labels |
| `x=3` then `plot(x^2)` | Located zero-free-variable error; explicit-binder remedy; x stays 3 |
| `x=3` then `plot(x^2,x,-2,2)` | Nonconstant x^2 curve; x remains 3 after success or failure |
| `a=2`, `f(t)=a*t^2`, `p=plot(f(x),x,-2,2)`, `a=7`, `f(t)=t` | p retains 2*x^2; later definitions do not alter its data |
| `plot(x+y)` / `plot(a*x,x,-2,2)` | Ambiguous variable / unresolved parameter errors; never select an arbitrary variable |
| `plot(3,t,-2,2)` | Constant line, correct endpoints; no inference needed |
| `plot(sqrt(x),x,-1,1)` | Real segment for x>=0, domain gaps for x<0, no imaginary projection |
| `plot(1/x,x,-1,1)` | Pole/gap at zero; no line segment joins opposite sides |
| `plot(tan(x),x,-pi,pi)` | Known poles split curves; no false vertical bridges |
| `plot(sin(1/x),x,-1,1)` | Finite output, zero excluded, bounded work and incomplete-region diagnostics |
| `plot(sin(200x),x,0,2pi)` | Adversarial aliasing test against dense independent probes; warn if unresolved |
| `plot(x,x,2,2)` / `plot(x,x,2,1)` | Range error on offending bound; no Session mutation |
| `plot(x,x+1,0,1)` / `plot(x,x,0,a)` | Bare-name / unresolved-bound diagnostics with precise spans |

Pin diagnostic messages/suggestions in the future spec, including one-based Unicode
code-point coordinates, arity, invalid shapes, unsupported callable values, all-invalid
domains and exhausted budgets. Test silence, no filesystem writes, missing optional
renderer, render failures, deterministic data and unchanged existing result behavior.
Use numerical oracles at stated tolerances, analytical domain cases and cross-checks
independent of the sampler; pin images only within a controlled renderer/font setup.

## Delivery gates and later stages

1. Specify syntax, reserved-name compatibility, capture, diagnostics, public values
   and legacy fallback; record the boundary and dependency ADRs.
2. Implement scalar/list-of-scalar 2D data plus a minimal host rendering and export
   path. A user must actually see `plot(x^2)` end to end before adding breadth.
3. Measure cold import, curve construction, sampling and rendering separately;
   publish environment, sizes and warm p50/p95. Keep existing expression p95 < 200 ms;
   set and measure a separate plot workload budget. No timings have been measured here.
4. Add list/scatter and histogram after data/normalization semantics are specified;
   then parametric/polar curves, legends, explicit styling and log axes.
5. Add contour/density, surfaces and vector/stream fields after multidimensional
   grids, coordinate conventions, masked domains and resource limits are specified.
6. Add optional Plotly interaction, units-aware axes, ODE solution curves and
   parameter exploration only after their underlying value semantics are stable.
