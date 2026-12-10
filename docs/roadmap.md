# Roadmap

Lemma focuses on exact calculation in a plain-text language with a VS Code
host. Python and SymPy remain the core ([ADR 0003](decisions/0003-python-sympy-core.md)).
The current language is [v0.17](specs/v0.17.md). Plotting was removed in v0.7;
S1 is historical. S0 correctness fixes and the v0.5/v0.6 conditions and scoped
assumptions remain supported.

## Delivered language packets

- [v0.17](specs/v0.17.md) adds bounded exact mechanical quantities, dimensional
  arithmetic and explicit conversion, with unsupported consumers rejected.
- [v0.16](specs/v0.16.md) adds exact trapezoidal integration of a
  piecewise-linear interpolant through rational samples.
- [v0.15](specs/v0.15.md) adds certified bisection brackets for a restricted
  class of exact rational polynomials; general numerical solvers remain future work.
- [v0.14](specs/v0.14.md) adds explicit working precision for direct exact
  finite real expressions, without claiming certified numerical accuracy.
- [v0.13](specs/v0.13.md) adds bounded arithmetic between scalar case splits
  and ordinary exact finite numeric scalars, retaining all branch conditions.
- [v0.10](specs/v0.10.md) adds conditional structured linear algebra, exact
  eigenvalues and eigenspaces, and certified `Rank` and `NullSpace` results,
  including a bounded symbolic case split.
- [v0.11](specs/v0.11.md) adds multivariable derivatives, certified finite
  polynomial systems and supported closed-form linear ODEs. Its conflicting
  syntax is superseded by v0.12.
- [v0.12](specs/v0.12.md) makes `Solve` and `DSolve` composable, with solution
  sets and callable ODE solutions. It uses `LinSolve`, `AsRow`, `AsColumn`,
  `@` for matrix products, lowercase constants including `infinity`, relation
  printing for requirements, and located errors for specified syntax traps.
  These capabilities have the explicit limits in their specifications.

## Current editor priority

The extension provides parse-only and `lemma-run` diagnostics, a cursor-following
Infoview, on-type automatic runs by default, streaming and per-line snapshot
caching. Cancellation discards the worker and its cache. The portable 0.9.1
VSIX bundles the locked SymPy and mpmath dependencies; Python 3.11+ remains
required ([ADR 0017](decisions/0017-portable-python-runtime.md)).
Optional per-line deadlines are available; pin/pause controls and inline result hints remain open;
see the [info panel plan](plans/info-panel.md) and [backlog](plans/todo.md).

Next, dogfood Lemma on real problems and use the gaps found to select the next
math packet. S3–S6 remain proposals, not delivery commitments.

## Calculation milestones

| Stage | Status or goal |
| --- | --- |
| L0–L2 | Scalar algebra and calculus; functions; lists, vectors, matrices and restricted exact linear solves are implemented. |
| S0 | Six structured-math regressions fixed. |
| S1 | Historical visualization milestone; removed in v0.7 under [ADR 0012](decisions/0012-exact-calculation-only.md). |
| S2 | Conditions, scoped assumptions, bounded conditional structured results, solution sets and calculus packets are implemented; precision, options, modules and unsupported conditional consumers remain future work. |
| S3 | Numerical root finding, integration, ODEs, decompositions and fitting; requires explicit accuracy and residual contracts. |
| S4 | Quantities, constants, dimensional checks and bounded physics calculations. |
| S5 | Statistical summaries, distributions, reproducible random generation and inference with explicit conventions. |
| S6 | Selected transforms, fields, PDEs and tensors, each with independently validated boundaries. |

The [scientific-language plan](plans/scientific-language.md) records additional
research and dependencies. Precision, exactness, error reporting and independent
mathematical validation take precedence over breadth. No calendar dates are
committed before feasibility work.
