# ADR 0016: v0.12 language-wide syntax rules

Status: **Accepted by owner decision**, 2026-12-01. Supersedes the conflicting
parts of [ADR 0014](0014-v08-syntax.md) and
[ADR 0015](0015-calculus-results.md) noted below.

## Context

The [syntax coherence review](../plans/syntax-coherence.md) found that
packet-by-packet growth left Lemma with two relation spellings for equations,
six ways to name variables, statements whose results cannot be named, implicit
bindings, silent implicit-multiplication traps and three spellings of the
matrix product. The owner's decisions are recorded at the end of that review.

## Decision

Lemma follows these rules from [v0.12](../specs/v0.12.md):

1. Everything that produces a value is a call. Statement forms are sugar for
   exactly one call and keep their whiteboard spelling.
2. `=` introduces names (definitions, `At` bindings); `==` states every
   relation, including equations passed to calls. Statement sugar may write
   equations with `=`.
3. Only `=` introduces names; no statement or call binds implicitly.
4. One variable is a bare name; several are a bracketed list. Declarations
   (`real(x)`) may appear wherever a variable is named.
5. Built-in operations are capitalized and reserved. Constants (`pi`, `e`,
   `i`, `infinity`), declaration words and grammar words are lowercase and
   reserved. Listed lookalikes are "did you mean" errors, never silent
   symbols. `E` and `I` stay ordinary names.
6. Compound built-in names use inner capitals; each operation has one
   spelling.
7. Results print requirements as relations in Lemma syntax; plain results
   round-trip as input.
8. Generated names never collide with user bindings.
9. `At` is strict: each explicit binding names a free variable.

## Supersedes

- ADR 0014's lowercase-constant rule stands; its keep-all-aliases approach is
  replaced by rule 5 (old spellings become located errors).
- ADR 0015's capitalized `Infinity` exception and the `inf` compatibility
  spelling are withdrawn: the constant is `infinity`.
- The v0.11 rule that `DSolve` binds its unknown is withdrawn (rule 3).

## Consequences

This is a breaking release: v0.11 programs using `Infinity`, `inf`,
`Linsolve`, `Asrow`, `Ascolumn`, `Matmul`, `Log(x)`, `M * M`, bare
`for x, y` lists, implicit `DSolve` bindings or hybrid forms need the
mechanical edits listed in the
[v0.12 migration guide](../guides/migrating-to-v0.12.md). Each old spelling
reports a located error naming its replacement.
