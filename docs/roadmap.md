# Roadmap

Build a scientific language in which a derivation, numerical solution, plot and
data analysis compose in one program. Python and SymPy remain the core
([ADR 0003](decisions/0003-python-sympy-core.md)). Wolfram supplies the breadth and
coherence benchmark; Lemma keeps its own syntax and specified semantics.

This is a **proposed delivery plan, 2026-11-27**, not an announcement of new
features. No implementation or dependency changes accompany it. The detailed
[scientific-language plan](plans/scientific-language.md) owns dependencies,
acceptance criteria, risks and the decision backlog. Research:
[plotting](research/plotting.md), [physics and numerics](research/physics-and-numerics.md),
[statistics and data](research/statistics-and-data.md).

## Already built

| Milestone | Current state |
| --- | --- |
| L0: v0 language | Definitions, exact algebra, calculus, scalar solve, transformations and located errors |
| L1: v0.2 foundation | Typed values, eager capture, reusable derivative functions, composable calculus and simultaneous substitution |
| L2: v0.3 structured math | Lists, vectors, matrices, indexing, broadcasting, bilinear products and restricted exact linear solving implemented; six known regressions keep this milestone open |

Matrices and `linsolve` are not future work from scratch. Today `linsolve(A,b)`
requires a square, provably invertible matrix and matching vector/matrix RHS.
General symbolic systems, least squares, eigenproblems and numerical conditioning
remain extensions. Existing `mean` and `total` are reductions, not a full
statistics package. See [v0.3](../kernel/specs/v0.3.md).

## Recommended delivery order

| Stage | User-visible outcome | Depends on | Exit gate |
| --- | --- | --- | --- |
| S0: close L2 | A trustworthy baseline | Existing core | Fix the six known regressions; clean pytest, formatter, lint and strict typing; preserve all working examples |
| S1: plot first | `plot(x^2)` and `plot(f(x))` reach an actual visible/exported plot | S0; plotting spec and public-value/host decision | Deterministic 2D data, correct domains/gaps, eager capture, headless renderer and a minimal host work end to end |
| S2: scientific foundations | Reusable calculations with explicit conditions | S0; can overlap S1 after boundaries are frozen | Scoped assumptions, relations/piecewise, sets/conditional results, strings/options/namespaces and local/module semantics have conformance fixtures |
| S3: numerical computation | Root finding, integration, ODEs, decompositions and fitting primitives | S2; use S1 for visualization | Exact/numeric boundary, precision, tolerances, residuals, solver statuses and cancellation demonstrated on analytical references |
| S4: quantities and physics | Constants with units; dimensional checks; mechanics workflows | S2; numerical physics uses S3 | Versioned constants, exact/measured metadata, unit-safe oscillator/projectile/mode examples and plots |
| S5: statistics and data | Summaries, distributions, sampling and inference with plots | S2; numerical parts use S3 and S1 | Defined axes/missing-data/variance conventions, reproducible RNG, validated probability and fit results |
| S6: advanced scientific packages | Selected transforms, fields, PDEs, tensors and research workflows | Relevant earlier stages | One bounded problem family per package; residual, convergence and domain evidence, not a universal solver claim |

S1 is the first new feature priority. Do not wait for all of S2, a full notebook,
or general PDE support to make a plot visible. Descriptive statistics can start
after S2; units/constants and statistics can proceed in parallel once their shared
value contracts are stable. Existing `TODO(L3)` references still mean symbolic
programming, now covered by S2; stage labels do not silently rename that milestone.

## First usable plotting release

**Proposed syntax, not supported today:**

```text
plot(x^2)
f(x) = x^2 sin(x)
plot(f(x))
plot(f(x), x, -5, 5)
plot([sin(x), cos(x)], x, -pi, pi)
```

Shorthand infers exactly one free variable after existing bindings are captured.
The candidate default interval is [-10,10] and must be visible to the user.
An already bound `x` is not magically restored: `x=3` followed by `plot(x^2)`
needs the explicit-binder form. No guessing parameters, joining across known
poles, or silently discarding imaginary parts. The
[plotting proposal](research/plotting.md) specifies these edge cases.

Recommend an optional Matplotlib host renderer first, then Plotly for interactive
HTML after static plotting is reliable. The core returns mathematical plot values
and sampled data; hosts own windows, browsers and exports. This needs
[proposed ADR 0004](decisions/0004-plot-values-and-host-rendering.md), not an
unreviewed change to the current library's no-I/O contract.

## Usability runs through every stage

- S1 includes a minimal host, clean installation, useful plot errors and a short
  tutorial. Returning an undisplayable plot object does not complete S1.
- Add discoverable function signatures/help, searchable examples, stable release
  notes, a documented source-file format and host output contracts.
- Add data import/export at the host boundary, reusable scientific examples and
  reproducible environment/backend metadata as the relevant stages arrive.
- Add editor diagnostics/completion and notebook integration on the public API;
  building a graphical editor remains a non-goal.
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
