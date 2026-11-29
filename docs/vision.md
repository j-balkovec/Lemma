# Vision

## One line

A precise language for computing mathematics in a plain-text editor, with clear feedback alongside the program.

## The experience

Lemma is a mathematical language used in VS Code. The `.lemma` file is the program and the only source of truth: evaluation follows source order in a fresh session, with no hidden persistent kernel state or out-of-order execution. The extension is the primary host; the Python/SymPy core remains independent and owns language semantics.

Today the extension offers editing, parse-only diagnostics and explicit execution of the active buffer. Its inspector shows results, definitions and errors from the latest run, marking them stale after edits. It renders math locally with a plain-text fallback. Plot values currently show summaries; the optional host can export images.

The planned experience is inspired by Lean's infoview: a source editor beside a cursor-following info panel. At line N, the panel shows that line's result as rendered LaTeX with a plain-text fallback, and bindings in scope after N, including each name, value and linked defining line. Shadowed bindings are marked; definitions after N are absent. The kernel will return per-line results and binding deltas, and the extension will fold deltas from line 1 through N. The panel will use locally bundled KaTeX and show plots as images.

Later, per-line snapshot caching should allow an edit at line k to re-evaluate from k, with per-line deadlines and cancellation when a new revision arrives. Execution remains an explicit user action under [ADR 0010](decisions/0010-editor-first-host.md); automatic re-evaluation is an open question, not the current contract. See the [roadmap](roadmap.md) and [info panel plan](plans/info-panel.md).

## Principles

- **Whiteboard notation:** familiar mathematical syntax such as `f'(x)` and `2x`.
- **Precise semantics:** ambiguity produces a useful error; arithmetic is exact by default.
- **Errors are values:** include a location and suggestion, not a crash or stack trace.
- **Plain text is truth:** programs are readable, diffable and reproducible.
- **Own the meaning, borrow the algebra:** Lemma defines semantics and SymPy supplies algebra ([ADR 0003](decisions/0003-python-sympy-core.md)).
- **Local and calm:** no accounts, cloud or telemetry; a focused interface keeps the mathematics visible.
- **Fast feedback:** established scalar acceptance cases stay under 200 ms p95 in a warm process. Plot capture, sampling, rendering and cold start have [separate measured scopes](benchmarks/s1-integration.md); expensive computations need explicit limits.

## Scope

S0 correctness, S1 plotting, and the S2 conditions and scoped-assumptions packets are delivered. The [roadmap](roadmap.md) and [scientific-language plan](plans/scientific-language.md) distinguish implemented capabilities from proposals. Each supported problem family needs mathematical validation, clear domains and explicit limitations.

## Non-goals

- Jupyter and `.ipynb` workflows.
- Lean-style proof checking or formal soundness guarantees.
- Building a computer algebra system from scratch or full Wolfram compatibility.
- A standalone graphical editor, arbitrary Python execution, cloud, accounts or telemetry.

Adding anything from this list requires editing this file first.
