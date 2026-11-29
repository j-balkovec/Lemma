# 0013: Schedule trusted editor runs

Status: Accepted by owner direction.

## Decision

This supersedes the explicit-action-only clause of ADR 0010 and ADR 0011.
The extension runs whole documents in a fresh session only in trusted
workspaces. `lemma.autoRun` supports `off`, `onSave`, and `onType`, with
`onSave` the default. `onType` debounces edits by `lemma.autoRunDelay` (400 ms
by default). Run File remains available in all modes. A newer run cancels the
owned execution worker, and results from older revisions are discarded. The
whole-run deadline remains in force. While a run is pending or running, the
Infoview retains the previous results and identifies them as updating.

Once per-line snapshot caching ships, the default becomes `onType`: until then,
expensive lines such as symbolic determinants would otherwise rerun on every
pause in typing. Incremental caching and per-line deadlines are future work.
