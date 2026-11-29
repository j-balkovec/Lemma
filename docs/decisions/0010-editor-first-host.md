# 0010: Make the VS Code extension Lemma's primary host

Status: Accepted by owner direction, 2026-11-29.

## Context

Lemma's current host work added both `.lemma` editing and a standard Jupyter
kernel. The owner now wants a focused, portable workflow centered on the editor:
write a program in one pane and inspect its variables, definitions and results
in another. Maintaining a second execution frontend adds dependencies and
workflow complexity before the editor experience is complete.

Lemma remains a Python/SymPy mathematical language. The host decision changes
how people use it; it does not change v0.6 semantics or promise Lean-style proof
checking.

## Decision

- The VS Code extension is the primary user-facing host. The standard `.lemma`
  source editor remains the source of truth.
- The target interaction is a source editor alongside a Lemma session panel.
  The panel should show executed definitions, their source locations and values,
  with mathematical rendering where supported and readable text as a fallback.
  Source-order suggestions and executed session state must remain distinguishable.
- The existing extension currently provides editing, navigation, help and
  parse-only diagnostics. Direct execution, session inspection and the two-pane
  workflow are follow-up implementation work, not capabilities claimed today.
- Any execution host must reuse `lemma_math.Session`, run only on explicit user
  action, and preserve the core's no-I/O/no-arbitrary-Python contract. Workspace
  Trust and bounded worker processes remain host responsibilities.
- `plot(...)` remains a pure Lemma expression that returns plot data. A host may
  render that value inline or offer an image export; plotting does not gain
  language-level file or UI side effects.
- Jupyter kernel integration is shelved. No maintained Jupyter runtime, setup
  flow, dependency extra or supported notebook workflow remains. The previous
  implementation is retained in Git history; edited example notebooks are kept
  only as explicitly unsupported historical material under `spikes/`.
- The core continues to expose plain-text and LaTeX presentations. A future
  editor renderer may use LaTeX, but rendering must not be required to inspect
  or use a value.
- Python 3.11+ and SymPy remain required. This is a focused editor workflow, not
  a self-contained native binary or a claim of cross-platform packaging.

## Consequences and open questions

The extension becomes the center of the product while the language remains
independent of VS Code. Jupyter dependencies and protocols no longer determine
the runtime or distribution surface. The two-pane session model is a direction,
not a completed UI contract: session lifetime, rerun/reset behavior, inspector
layout and the local math renderer need a small end-to-end prototype before
being frozen.

Lean is an inspiration for clarity and structured feedback only. Lemma does not
check proofs or provide Lean's soundness guarantees.

This decision supersedes [ADR 0008](0008-vscode-and-jupyter-hosts.md) and
[ADR 0009](0009-notebook-presentation.md) as the current host direction. Those
records remain for implementation history.
