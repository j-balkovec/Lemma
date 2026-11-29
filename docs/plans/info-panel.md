# Cursor-following info panel

Status: **Partially delivered**. The editor-group Infoview runs the active buffer manually or automatically in trusted workspaces; see [ADR 0013](../decisions/0013-automatic-editor-runs.md).

Phase 2a adds one reusable editor-group panel beside the active Lemma editor,
replacing the Explorer inspector. Cursor movement reads the latest run without
executing; switching to a non-Lemma editor preserves the last panel state.
The panel shows the cursor result, source-order binding deltas and all results.
A whole-run timeout reports “Run timed out” and marks its lines not run; it does
not imply that the worker returned partial results. Pinning and pause are deferred.

The `.lemma` file is the only source of truth. Execution follows source order in a fresh session. Under [ADR 0013](../decisions/0013-automatic-editor-runs.md), the default is to rerun on save, with debounced on-type execution optional.

## Proposed protocol and view

- The worker returns a source revision hash and ordered results, with AST-derived operation labels and successful binding deltas. It sends one whole-run response under one deadline; a timeout yields no partial results. The host must mark the run timed out and lines without results not run.
- Fold deltas from line 1 through cursor line N in the extension. Show the result at N and bindings in scope after N, with name, value, linked defining line and shadowing marked. Exclude later definitions. Empty lines have no result.
- Render LaTeX with KaTeX bundled locally in the webview, with plain text available if rendering fails. The Infoview follows the cursor and retains the last view when a non-Lemma editor becomes active.
- Show located errors and suggestions at their line. Show timeouts clearly and distinguish unavailable subsequent results from successful ones; never present stale results as current. Exact continuation behavior after an error requires design against the existing execution contract.
- Later, cache per-line snapshots and re-evaluate from the first edited line k. Add streaming and per-line deadlines alongside caching, cancel work when a new revision arrives, and discard responses for older revisions.

Inline end-of-line result hints remain an open question.

## Per-line cache and streaming design

Status: the bounded cache and an opt-in worker streaming protocol are implemented;
the VS Code host does not yet use either, and the end-to-end behavior remains
undelivered.

- Keep the execution cache inside an owned, reusable execution worker, separate
  from parse-only workers. Associate each request with a document identity and
  revision. Reuse that worker after a successful run; cancellation, timeout,
  configuration changes and disposal terminate it and discard its cache.
- Cache each physical line, including blanks and comments, by its exact source
  and preceding snapshot identity. Each entry retains its line result, if any,
  and an immutable snapshot of bindings after the line. Reuse only the longest
  matching prefix for the same document; a changed line and every later line
  execute in source order. Successful definitions and function captures must
  match a fresh `Session`; failed lines retain the previous environment and
  subsequent lines continue. Identical source at a different line number must
  never reuse a diagnostic with the wrong coordinates.
- The tooling adapter owns snapshot capture and restoration; the mathematical
  core remains free of I/O and editor state. Binding objects and SymPy values
  must be immutable before sharing; restoring a snapshot creates a fresh
  environment mapping, not an alias to one mutated by a later run. The current
  Session exposes no public snapshot API, so any tooling access to its private
  environment must be isolated and covered by conformance tests.
- Bound both document count and retained memory, using least-recently-used
  document eviction and conservative accounting of retained object graphs.
  Oversized or unaccountable snapshots must be skipped or evicted rather than
  exceeding the configured budget. Eviction affects performance only, never
  results. The tooling prototype stores internally generated snapshots and
  result records as immutable serialized bytes; its budget accounts for those
  bytes and per-entry Python allocation overhead. Temporary serialization and
  the live session are outside the retained-cache budget. Include bounds, hits,
  misses and eviction behavior in tests.
- Stream ordered, bounded line-result messages carrying the request and revision
  identifiers, including reused prefix results, followed by a completion
  message. Validate message shape, ordering, and cumulative output limits in
  the host; discard events from cancelled or superseded revisions. The panel
  retains previous data while updating, replaces completed lines as progress
  arrives, and marks only unfinished lines not run after the whole-run timeout.
  Source coordinates and runtime diagnostics remain tied to their revision.
- Compare cached and fresh results across seeded edit sequences on examples,
  including inserted/deleted lines, errors, shadowing and function captures.
  Benchmark repeated edits below an expensive line using the same worker, and
  measure cancellations and cache loss under a described reproducible editing
  workload; report the workload and denominator rather than claiming telemetry
  about real users. Only switch the automatic-run default after evidence of a
  meaningful end-to-end benefit, as specified by ADR 0013.
