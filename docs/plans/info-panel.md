# Cursor-following info panel

Status: **Plan**, not an accepted decision or implemented protocol. The existing inspector runs the active buffer explicitly and shows the latest run; see [ADR 0011](../decisions/0011-vscode-session-inspector.md).

The `.lemma` file is the only source of truth. Execution follows source order in a fresh session. Under [ADR 0010](../decisions/0010-editor-first-host.md), execution remains an explicit user action; automatic re-evaluation on edit is an open question.

## Proposed protocol and view

- Return a revision identity and ordered per-line records: line number, result presentation (text and LaTeX where available), diagnostic or timeout, and binding deltas. A delta identifies each definition, its value and defining line, including enough identity to retain shadowed definitions. The precise wire format remains to be designed.
- Fold deltas from line 1 through cursor line N in the extension. Show the result at N and bindings in scope after N, with name, value, linked defining line and shadowing marked. Exclude later definitions. Empty lines have no result.
- Render LaTeX with KaTeX bundled locally in the webview, with plain text available if rendering fails. Render plots as images in the panel. The current inspector already bundles KaTeX; plot images and cursor following are planned.
- Show located errors and suggestions at their line. Show timeouts clearly and distinguish unavailable subsequent results from successful ones; never present stale results as current. Exact continuation behavior after an error requires design against the existing execution contract.
- Later, cache per-line snapshots and re-evaluate from the first edited line k. Apply per-line deadlines and cancel work when a new revision arrives; discard responses for older revisions.

Open questions include automatic re-evaluation versus explicit run, and inline end-of-line result hints. Neither changes the current explicit-run rule.
