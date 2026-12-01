Historical record. Superseded by v0.9 and ADR 0012. Not current syntax or instructions.

# Backlog

Status: working list, updated 2026-11-29. Not a commitment; the
[roadmap](../roadmap.md) owns milestones. Order within each section is
the recommended order.

<a id="next-language-docs-then-syntax"></a>

## Language: v0.8

The v0.7 [reference](../reference/index.md), [redesign proposal](syntax-redesign-proposal.md)
and owner decisions are recorded. The [v0.8 specification](../specs/v0.8.md),
[ADR 0014](../decisions/0014-v08-syntax.md) and [migration guide](../guides/migrating-to-v0.8.md)
are specified; implementation remains separate work.

1. Implement naming, alias diagnostics, override resolution, options, block
   piecewise and a diff-first migration command against the spec.
2. Implement and test the new exact operations and solution approximation in a
   separately reviewable pass.
3. Update the language reference only when v0.8 ships; remove the deprecated
   aliases in v0.9.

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
