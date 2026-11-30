# ADR 0014: v0.8 naming, piecewise forms and exact operations

Status: **Accepted as a specification**, 2026-11-30; implementation pending.

## Context

The owner wants recognizable built-ins, user-owned lowercase names, optional
settings, readable piecewise functions and a small batch of exact operations.
The [redesign brief](../plans/syntax-redesign-brief.md),
[proposal](../plans/syntax-redesign-proposal.md), and
[implemented v0.7 reference](../reference/index.md) record the prior options
and behavior. This decision governs the [v0.8 specification](../specs/v0.8.md);
it does not itself claim implementation.

## Decision

- Canonical built-in operations are capitalized and reserved. v0.8 retains old
  lowercase spellings as located-warning aliases with quick-fixes, removed in
  v0.9; `N` is also deprecated in favor of `Approx`. User-defined lowercase
  names shadow those aliases in source order, with an Infoview marker and eager
  capture. Existing mathematical LaTeX is unchanged.
- Keep constants, Boolean and logical words, connective grammar words and
  contextual assumption declarations lowercase. Retain prime and `d/dx`
  notation without warnings. Use `Limit` for both limit forms.
- Allow named settings only on explicitly documented operations; `At` retains
  its distinct simultaneous-substitution grammar. `Approx` gains `digits`;
  composable `Solve` gains `domain` and keeps the statement form.
- Add multiline and single-line block piecewise syntax equivalent to the call
  form; ordered branches allow overlaps. An omitted fallback is a partial form
  and fails on no match or an unresolved condition. Rendering uses cases.
- Specify `Det`, `Trace`, `Inverse`, `Gcd`, structure-preserving approximation
  of solution values including complex roots, and corresponding Infoview labels.
  Implement these in a later pass.
- Provide an explicit parser-aware file migration command with a reviewable diff;
  no silent migration. The guide describes the v0.8 warning and v0.9 removal.

## Alternatives and consequences

Capitalized-only immediately would break existing programs without a transition;
permanent aliases would leave two competing conventions. A mixed lowercase
math-function/capitalized-command scheme would leave ambiguous boundaries.
Forbidding lowercase overrides would break established user behavior; silent
fallback from a scalar user binding to a built-in would misrepresent resolution.
Treating every `name=value` as an option would break `At` substitutions.
An implicit zero fallback for a missing piecewise branch would invent a value;
this decision instead reports a missing or unresolved match. Automatic solving
in only the real domain would lose complex roots; silently projecting them during
approximation would be mathematically wrong. An immediate implementation would
mix language behavior changes with a specification review.

The spec contains the normative grammar, precise semantics, error cases, limits,
migration collisions and open questions. This ADR supersedes earlier naming
rules only for the specified v0.8 target; the v0.7 reference continues to describe
the currently implemented release.
