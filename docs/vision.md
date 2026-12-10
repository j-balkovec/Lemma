# Vision

## One line

A precise language for exact calculation in a plain-text editor, with clear feedback alongside the program.

## The experience

Lemma is a mathematical language used in VS Code. The `.lemma` file is the program and the only source of truth: evaluation follows source order in a fresh session, with no hidden persistent kernel state or out-of-order execution. The extension is the primary host; the Python/SymPy core remains independent and owns language semantics.

Today the extension offers editing, parse-only diagnostics and automatic or explicit execution of the active buffer. Its Infoview shows results, definitions and errors from the latest run, marking them stale after edits. It renders math locally with a plain-text fallback.

The Lean-inspired Infoview sits beside the source editor and follows its cursor. At line N, it shows that line's result as rendered LaTeX with a plain-text fallback, and bindings in scope after N, including each name, value and linked defining line. Shadowed bindings are dimmed; later definitions are absent. The extension folds the worker's binding deltas from line 1 through N and renders using locally bundled KaTeX.

Per-line snapshot caching reuses the unchanged prefix after an edit. Trusted workspaces rerun after a typing pause by default; [ADR 0013](decisions/0013-automatic-editor-runs.md) also defines on-save and manual modes. Cancellation discards the worker and its cache. An optional per-line deadline can stop a run while preserving completed streamed results; the whole-run deadline remains in effect. See the [roadmap](roadmap.md) and [info panel plan](plans/info-panel.md).

## Principles

- **Whiteboard notation:** familiar mathematical syntax such as `f'(x)` and `2x`.
- **Precise semantics:** ambiguity produces a useful error; arithmetic is exact by default.
- **Errors are values:** include a location and suggestion, not a crash or stack trace.
- **Plain text is truth:** programs are readable, diffable and reproducible.
- **Own the meaning, borrow the algebra:** Lemma defines semantics and SymPy supplies algebra ([ADR 0003](decisions/0003-python-sympy-core.md)).
- **Local and calm:** no accounts, cloud or telemetry; a focused interface keeps the mathematics visible.
- **Fast feedback:** established scalar acceptance cases stay under 200 ms p95 in a warm process. Expensive computations need explicit limits.

## Scope

S0 correctness and the S2 conditions and scoped-assumptions packets are delivered. v0.7 removes the former S1 visualization features. The [roadmap](roadmap.md) and [scientific-language plan](plans/scientific-language.md) distinguish implemented capabilities from proposals. Each supported problem family needs mathematical validation, clear domains and explicit limitations.

## Non-goals

- Jupyter and `.ipynb` workflows.
- Plotting and visualizations.
- Lean-style proof checking or formal soundness guarantees.
- Building a computer algebra system from scratch or full Wolfram compatibility.
- A standalone graphical editor, arbitrary Python execution, cloud, accounts or telemetry.

Adding anything from this list requires editing this file first.
