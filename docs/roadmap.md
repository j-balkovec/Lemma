# Roadmap

Lemma focuses on exact calculation in a plain-text language with a VS Code host.
Python and SymPy remain the core ([ADR 0003](decisions/0003-python-sympy-core.md)).
[v0.7](../kernel/specs/v0.7.md) removes the former S1 visualization feature;
S1 is a historical milestone, not a supported workflow. The S0 correctness
fixes, v0.5 conditions and v0.6 scoped assumptions remain supported.
[v0.9](specs/v0.9.md) ships capitalized built-ins and reserves lowercase names
for users without legacy aliases.

## Current editor priority

The extension supports editing, parse-only diagnostics, automatic and manual execution and a
[cursor-following info panel](plans/info-panel.md).
The [UX review](plans/extension-ux-review.md) guides the next work:

1. Return ordered per-line results and binding deltas (delivered).
2. Follow the cursor and fold deltas into scope through that line (delivered).
3. Render results with locally bundled KaTeX and a plain-text fallback (delivered).
4. Add per-line snapshots and cancellation for new revisions (delivered; per-line deadlines remain planned).

[ADR 0013](decisions/0013-automatic-editor-runs.md) defaults to rerunning after a typing pause. Inline result hints remain open.

## Calculation milestones

| Stage | Status or goal |
| --- | --- |
| L0–L2 | Scalar algebra and calculus; functions; lists, vectors, matrices and restricted exact linear solves are implemented. |
| S0 | Six structured-math regressions fixed. |
| S1 | Historical visualization milestone; removed in v0.7 under [ADR 0012](decisions/0012-exact-calculation-only.md). |
| S2 | Conditions, piecewise functions and scoped assumptions are implemented; conditional solution sets, precision, options and modules remain planned. |
| S3 | Numerical root finding, integration, ODEs, decompositions and fitting; requires explicit accuracy and residual contracts. |
| S4 | Quantities, constants, dimensional checks and bounded physics calculations. |
| S5 | Statistical summaries, distributions, reproducible random generation and inference with explicit conventions. |
| S6 | Selected transforms, fields, PDEs and tensors, each with independently validated boundaries. |

The [scientific-language plan](plans/scientific-language.md) records additional
research and dependencies. Precision, exactness, error reporting and independent
mathematical validation take precedence over breadth. No calendar dates are
committed before feasibility work.
