Historical record. Superseded by v0.9. Not current syntax or instructions.

# Migrating to Lemma v0.8

Status: **planned**, not yet implemented. Today the
[v0.7 reference](../reference/index.md) describes the running language;
the [v0.8 spec](../specs/v0.8.md) is the contract for a future release.

In v0.8, capitalized built-in names are canonical and old lowercase built-in
uses still run with a located warning and quick-fix. The legacy `N` also warns.
In v0.9, these aliases are removed; actual lowercase user definitions remain.
The warning is emitted only if the use resolves to the alias, not a user binding.
`sin`, `exp` and similar names are available for user definitions. Constants
`pi e i inf`, logical words, Boolean values, grammar words, contextual
assumption declarations, `f'` and `d/dx` remain lowercase or unchanged.

| v0.7 | v0.8 | Meaning |
| --- | --- | --- |
| `sin(pi/2)` | `Sin(pi/2)` | Built-in scalar function |
| `diff(x^3,x)` | `Diff(x^3,x)` | Named derivative |
| `lim x->0 sin(x)/x` | `Limit x->0 Sin(x)/x` | Statement limit |
| `N(1/3)` or `approx(1/3)` | `Approx(1/3, digits=5)` | Approximate, optionally with explicit precision |
| `at(x^2,x=2)` | `At(x^2,x=2)` | `x=2` is substitution, not an option |
| `solve x^2=4 for x` | `Solve x^2=4 for x` | Statement solve, complex domain |
| `piecewise(-1,x<0,1)` | `Piecewise(-1,x<0,1)` | Equivalent call; a block is optional |
| `assuming(sqrt(x^2),positive(x))` | `Assuming(Sqrt(x^2),positive(x))` | Declaration stays lowercase |

The composable v0.8 call `Approx(Solve(x^2=-1,x), digits=5)` preserves
solution structure and complex roots. `Solve(x^2=4,x,domain=Real)` selects a
real domain. Use a block when it helps readability:

```text
sgn(x) = {
  -1 if x < 0
   0 if x == 0
   1 otherwise
}
```

A missing fallback has the explicit partial-function behavior in the spec.
Existing user definitions take precedence over deprecated aliases: do not
rewrite a call to `exp` if it resolves to a user-defined `exp`. A scalar
`sin=3` also shadows the alias, so `sin(2)` is an error, not a built-in call.
The reserved capitalized names and new grammar words `if` and `otherwise` may
collide with old user names; rename those bindings and their resolved uses.

## Planned editor command

`Lemma: Migrate file to v0.8` parses the active file and resolves names in
source order, including local binders and eager capture. It proposes only
semantics-preserving changes to resolved deprecated built-in uses, including
legacy `N` and `lim`; it preserves comments, whitespace and user-defined names
where possible. It reports reserved-name collisions, parse failures and any
ambiguous or unsafe rewrite with source locations for manual review instead of
guessing. It does not execute the program, contact a service, or silently save.

The command opens a before/after diff, identifies unresolved issues, and applies
nothing until the user explicitly accepts the proposed edits. Cancel leaves the
file unchanged. If the buffer changes during review, recompute the proposal or
refuse to apply the stale diff. Ordinary quick-fixes are independently available
on each resolvable warning. This command and the quick-fixes are specified here,
not delivered yet.
