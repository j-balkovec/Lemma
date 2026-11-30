# Backlog

Status: working list, updated 2026-11-29. Not a commitment; the
[roadmap](../roadmap.md) owns milestones. Order within each section is
the recommended order.

## In progress

- **Per-line snapshot caching.** Re-run only from the first edited line;
  stream per-line results; timeouts mark only unfinished lines "not run".
  Uncommitted work exists (`kernel/lemma_tooling/snapshot_cache.py`).
  When it lands with a real speedup, switch `lemma.autoRun` default to
  `onType` as ADR 0013 anticipates.

## Next: language docs, then syntax

Documentation first, so syntax changes are made against an accurate picture
of the current language. See the [syntax redesign brief](syntax-redesign-brief.md).

1. Complete language reference (every form, built-in, operator, reserved
   word and error), with every example executed by tests.
2. Syntax redesign proposal answering the brief's open questions.
3. Owner decision, then a versioned spec (v0.8) and implementation.

## Editor and Infoview

- Pin and pause in the Infoview (deferred from Phase 2b).
- Interpreter validation: check the selected Python is executable, 3.11+,
  with SymPy, and say exactly which check failed (UX review #1).
- Specific setup errors: bad path vs missing SymPy vs untrusted workspace.
- Stale state: show which lines changed since the last run.
- Long values: matrices and long expressions overflow; add a copyable
  plain-text form.
- Notation help: examples in completion and hover for first-time users.
- Explain eager capture next to results that depend on a changed definition.
- Measure Infoview rendering on long files before optimizing.

## Verification gaps

- Untrusted-workspace behavior has only been tested in a trusted profile.
- Nobody has automated a visual check of the rendered webview; every release
  so far relied on the owner looking at it.

## Housekeeping

- `kernel/examples/main.lemma` (owner scratch file) is tracked; untrack and
  gitignore it.
- Delete leftover iCloud copies in `~/Desktop/Lemma`.
- Resync the Claude Project docs (stale since the plot removal).

## Language roadmap

Remaining S2 work (conditional solution sets, precision/options,
local/module semantics) and S3+ stay as planned in the roadmap, minus any
visualization deliverables removed by ADR 0012.
