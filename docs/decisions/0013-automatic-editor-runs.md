# 0013: Schedule trusted editor runs

Status: Accepted by owner direction.

Status update: per-line snapshot caching and streamed results are implemented;
the default is now `onType`. See the [cache benchmark](../benchmarks/snapshot-cache.md).

## Decision

This supersedes the explicit-action-only clause of ADR 0010 and ADR 0011.
The extension runs whole documents in a fresh session only in trusted
workspaces. `lemma.autoRun` supports `off`, `onSave`, and `onType`, with
`onType` the default. `onType` debounces edits by `lemma.autoRunDelay` (400 ms
by default). Run File remains available in all modes. A newer run cancels the
owned execution worker, and results from older revisions are discarded. The
whole-run deadline remains in force. While a run is pending or running, the
Infoview retains the previous results and identifies them as updating.

Before per-line caching, the default was `onSave`: expensive symbolic
calculations otherwise reran on every pause in typing. Per-line deadlines remain
future work; cancelling an in-flight run discards its worker and its cache.
