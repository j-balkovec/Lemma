# Roadmap

Build a scientific language in which a derivation, numerical solution, plot and
data analysis compose in one program. Python and SymPy remain the core
([ADR 0003](decisions/0003-python-sympy-core.md)). Wolfram supplies the breadth and
coherence benchmark; Lemma keeps its own syntax and specified semantics.

Updated **2026-11-29: S0/S1 and two S2 packets are delivered; the editor-first host direction is accepted**. The six L2
regressions are fixed; real 2D plots export through an optional Matplotlib host.
v0.5 adds comparisons, booleans and scalar piecewise functions; v0.6 adds scoped
finite-real/sign/integer assumptions and conditional scalar results. Remaining S2 and
S3–S6 are proposed. See the [conditions guide](guides/conditions.md) and
[first S2 record](plans/s2-conditions.md) for the exact scope and limits.
The [assumptions guide](guides/assumptions.md) and
[v0.6 record](plans/s2-assumptions.md) cover retained requirements and decision changes.
See the [implementation record](plans/s0-s1-implementation.md) and
[plotting guide](guides/plotting.md). The detailed
[scientific-language plan](plans/scientific-language.md) owns dependencies,
acceptance criteria, risks and the decision backlog. Research:
[plotting](research/plotting.md), [physics and numerics](research/physics-and-numerics.md),
[statistics and data](research/statistics-and-data.md).

The owner prioritized the editor experience before further solver breadth. The
local VS Code extension provides `.lemma` editing, IntelliSense, navigation,
help, parse-only diagnostics, explicit execution and a session inspector for
definitions and values. The first run always starts from a fresh session;
automatic re-execution and inline plot images remain future work. See the
[VS Code guide](guides/vscode.md), [editor-first host decision](decisions/0010-editor-first-host.md)
and [session inspector decision](decisions/0011-vscode-session-inspector.md).
Language semantics remain v0.6.

## Already built

| Milestone                          | Current state                                                                                                                                       |
| ---------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| L0: v0 language                    | Definitions, exact algebra, calculus, scalar solve, transformations and located errors                                                              |
| L1: v0.2 foundation                | Typed values, eager capture, reusable derivative functions, composable calculus and simultaneous substitution                                       |
| L2: v0.3 structured math           | Lists, vectors, matrices, indexing, broadcasting, bilinear products and restricted exact linear solving; the six known regressions were fixed in S0 |
| S1: v0.4 plots                     | Captured scalar curves, finite real sampling with gaps/warnings, optional PNG/SVG host and process deadlines                                        |
| First S2 slice: v0.5 conditions    | Explicit predicates, unknown truth, logic, guarded scalar piecewise functions, conditional plots and versioned calculus/domain limits               |
| Second S2 packet: v0.6 assumptions | Scoped real/sign/integer facts, conditional scalars, requirement-preserving arithmetic/calls/substitution and domain-filtered plots                 |
| Editor host                        | Local VSIX, language intelligence, explicit active-buffer execution, Explorer inspector, offline math rendering and located runtime errors          |

Matrices and `linsolve` are not future work from scratch. Today `linsolve(A,b)`
requires a square, provably invertible matrix and matching vector/matrix RHS.
General symbolic systems, least squares, eigenproblems and numerical conditioning
remain extensions. Existing `mean` and `total` are reductions, not a full
statistics package. See [v0.3](../kernel/specs/v0.3.md).

## Recommended delivery order

| Stage                            | User-visible outcome                                                   | Depends on                                       | Exit gate                                                                                                                                          |
| -------------------------------- | ---------------------------------------------------------------------- | ------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| S0: close L2                     | A trustworthy baseline                                                 | Existing core                                    | Fix the six known regressions; clean pytest, formatter, lint and strict typing; preserve all working examples                                      |
| S1: plot first                   | `plot(x^2)` and `plot(f(x))` reach an actual visible/exported plot     | S0; plotting spec and public-value/host decision | Deterministic 2D data, correct domains/gaps, eager capture, headless renderer and a minimal host work end to end                                   |
| S2: scientific foundations       | Reusable calculations with explicit conditions                         | S0; can overlap S1 after boundaries are frozen   | Scoped assumptions, relations/piecewise, sets/conditional results, strings/options/namespaces and local/module semantics have conformance fixtures |
| S3: numerical computation        | Root finding, integration, ODEs, decompositions and fitting primitives | S2; use S1 for visualization                     | Exact/numeric boundary, precision, tolerances, residuals, solver statuses and cancellation demonstrated on analytical references                   |
| S4: quantities and physics       | Constants with units; dimensional checks; mechanics workflows          | S2; numerical physics uses S3                    | Versioned constants, exact/measured metadata, unit-safe oscillator/projectile/mode examples and plots                                              |
| S5: statistics and data          | Summaries, distributions, sampling and inference with plots            | S2; numerical parts use S3 and S1                | Defined axes/missing-data/variance conventions, reproducible RNG, validated probability and fit results                                            |
| S6: advanced scientific packages | Selected transforms, fields, PDEs, tensors and research workflows      | Relevant earlier stages                          | One bounded problem family per package; residual, convergence and domain evidence, not a universal solver claim                                    |

S1 shipped without waiting for all of S2, a complete editor host or PDE support.
Descriptive statistics can start
after S2; units/constants and statistics can proceed in parallel once their shared
value contracts are stable. Existing `TODO(L3)` references still mean symbolic
programming, now covered by S2; stage labels do not silently rename that milestone.

## Current priority and next S2 packet

The next milestone is the planned [cursor-following info panel](plans/info-panel.md).
The [extension UX review](plans/extension-ux-review.md) prioritizes setup,
results, errors and performance improvements:


1. Extend the execution protocol to return per-line results and binding deltas.
2. Follow the cursor and fold deltas from line 1 through the cursor line to show scope.
3. Render results with bundled local KaTeX and plot images. KaTeX already serves the current inspector; plot images are planned.
4. Add per-line snapshots so edits at line k re-evaluate from k, with deadlines and cancellation for new revisions.

Open questions: whether automatic re-evaluation on edit should replace explicit
run (which remains required by ADR 0010), and whether to add inline end-of-line
result hints. Full LSP interoperability, debugger support and richer plot
interaction remain future work. This milestone is independent of S2.

Specify conditional solution/result sets: finite, empty, infinite and unresolved
answers with explicit domains. These must preserve the requirements introduced by
[ADR 0007](decisions/0007-scoped-assumptions.md); do not flatten them into bare
expressions or silently return both roots of a positive-domain square.

v0.6 retains explicit scope facts, including facts erased from a simplified scalar
payload. It does not reconstruct every historical algebraic domain hole, replay
captured source branch order or establish piecewise boundary calculus. Conditional
calculus/structured algebra and discrete plotting remain explicit errors. Precision,
strings/options and local/module semantics are separate S2 packets.

## First usable plotting release

**Supported in v0.4:**

```text
plot(x^2)
f(x) = x^2 sin(x)
plot(f(x))
plot(f(x), x, -5, 5)
plot([sin(x), cos(x)], x, -pi, pi)
```

Shorthand infers exactly one free variable after existing bindings are captured.
The default interval is [-10,10] and is visible in the summary.
An already bound `x` is not magically restored: `x=3` followed by `plot(x^2)`
needs the explicit-binder form. No guessing parameters, joining across known
poles, or silently discarding imaginary parts. The
[v0.4 specification](../kernel/specs/v0.4.md) owns these edge cases.

The optional Matplotlib host exports static PNG/SVG. Plotly/interactive HTML remains
future work. The core returns mathematical plot values and sampled data; the host
owns files and process deadlines under [ADR 0004](decisions/0004-plot-values-and-host-rendering.md)
and [ADR 0005](decisions/0005-matplotlib-plot-host.md). The core's no-I/O contract remains.

## Usability runs through every stage

- S1 includes a minimal host, clean installation, useful plot errors and a short
  tutorial. Returning an undisplayable plot object does not complete S1.
- Add discoverable function signatures/help, searchable examples, stable release
  notes, a documented source-file format and host output contracts.
- Add data import/export at the host boundary, reusable scientific examples and
  reproducible environment/backend metadata as the relevant stages arrive.
- The first editor diagnostics/completion are delivered on the public API.
  Build the VS Code host on the public API; a standalone graphical editor remains a non-goal.
- Expand plots to scatter/histograms, parametric/polar, contours/surfaces and
  vector fields as the underlying value/data models mature.

## Planning discipline

Ship vertical workflows with explicit proof of completion. Preserve exact
arithmetic and existing output contracts; new domains/precision/options need a
versioned spec. Do not call a smooth plot a proof or numerical convergence an
exact solution. Keep heavier dependencies optional and review their pinned
licenses and platform costs before adoption.

No calendar estimates are committed before each stage's feasibility spike.
Profile before optimizing; native acceleration is governed by ADR 0003.
Full Wolfram compatibility, a new CAS, arbitrary Python execution, cloud services
and a custom graphical editor remain outside the [vision](vision.md).
