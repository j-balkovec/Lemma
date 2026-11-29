# Cursor-following info panel

Status: **Partially delivered**. The editor-group Infoview and Explorer inspector run the active buffer explicitly; see [ADR 0011](../decisions/0011-vscode-session-inspector.md).

Phase 2a adds one reusable editor-group panel beside the active Lemma editor,
keeping the Explorer inspector. Cursor movement reads the latest run without
executing; switching to a non-Lemma editor preserves the last panel state.
The panel shows the cursor result, source-order binding deltas and all results.
A whole-run timeout reports “Run timed out” and marks its lines not run; it does
not imply that the worker returned partial results. Pinning and pause are deferred.

The `.lemma` file is the only source of truth. Execution follows source order in a fresh session. Under [ADR 0010](../decisions/0010-editor-first-host.md), execution remains an explicit user action; automatic re-evaluation on edit is an open question.

## Proposed protocol and view

- The worker returns a source revision hash and ordered results, with AST-derived operation labels and successful binding deltas. It sends one whole-run response under one deadline; a timeout yields no partial results. The host must mark the run timed out and lines without results not run.
- Fold deltas from line 1 through cursor line N in the extension. Show the result at N and bindings in scope after N, with name, value, linked defining line and shadowing marked. Exclude later definitions. Empty lines have no result.
- Render LaTeX with KaTeX bundled locally in the webview, with plain text available if rendering fails. The Infoview follows the cursor and retains the last view when a non-Lemma editor becomes active.
- Show located errors and suggestions at their line. Show timeouts clearly and distinguish unavailable subsequent results from successful ones; never present stale results as current. Exact continuation behavior after an error requires design against the existing execution contract.
- Later, cache per-line snapshots and re-evaluate from the first edited line k. Add streaming and per-line deadlines alongside caching, cancel work when a new revision arrives, and discard responses for older revisions.

Open questions include automatic re-evaluation versus explicit run, and inline end-of-line result hints. Neither changes the current explicit-run rule.
