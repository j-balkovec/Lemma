# Language improvement program

This program follows the ten priorities discussed with the project owner. Each
phase is an independently specified and verified release slice, not a promise
that arbitrary problem classes are supported. Work in dependency order; update
the Wiki snapshots after the corresponding repository documentation lands.
Published documentation is the baseline; the remainder is proposed work.

1. **Documentation and discovery — baseline delivered.** Maintain the v0.12
   reference and Wiki, correct drift, and add runnable examples for each phase.
2. **Conditional composition — first slice implemented.** Support scalar case-split arithmetic with
   one ordinary scalar. Specify branch domains and failure behavior; preserve
   requirements, bound work and reject unsupported combinations. Expand only
   after this slice is proven safe.
3. **Per-line execution limits — implemented.** Design cancellation and deadlines across the
   worker and VS Code host; preserve completed results, fresh-session semantics,
   and safe cache invalidation. Exercise timeout and recovery in host tests.
4. **Precision and accuracy — first slice implemented.** Specify exact versus approximate inputs, working
   precision and output metadata before adding user-selectable numerical
   precision; retain the existing `Approx` behavior and verify error claims.
5. **Numerical roots and integration — initial slices implemented.** Certified
   rational polynomial brackets and exact sampled trapezoids are available;
   general function quadrature and numerical solvers still need convergence,
   tolerance, residual and failure contracts checked against independent cases.
6. **Units and dimensional analysis — first slice implemented.** Specify quantities, dimensions,
   conversions and errors; add a small exact unit set and test dimensional
   consistency and conversion round trips before expanding it.
7. **Reusable code and modules.** Specify deterministic imports, resolution,
   isolation, cycles and diagnostics while keeping filesystem access in the host;
   test reproducibility and editor behavior across files.
8. **Explanations and editor feedback.** Improve error context, requirement and
   eager-capture explanations, examples in help, and stale-result presentation;
   preserve parse-only analysis and Workspace Trust boundaries.
9. **Broader solving.** Use representative workloads to select bounded new
   equation classes and domains; distinguish complete, conditional, empty and
   unsupported results and validate completeness independently.
10. **Statistics and data.** Specify data shapes, conventions, exact summaries,
    distributions and reproducible randomness in small packets; verify against
    independent reference calculations and document numerical limitations.

For every phase: define a versioned contract and acceptance examples first;
add public-interface tests before implementation; update documentation; run
targeted and applicable full checks; review and commit logical changes. Never
silently discard conditions or claim numerical accuracy without evidence.
Time budgets, package and public-type decisions require the existing project
architecture and ADR process. Work that requires a new runtime dependency must
justify it in an ADR. The user authorized progressing through these phases;
genuine contradictions with the vision or an unresolvable external blocker are
reported rather than silently worked around.
