# Working with requirements and case splits

Some exact answers are valid only under a condition. Lemma keeps that condition
with the answer instead of silently assuming it. Other answers have several
cases; these are distinct from a single value with a requirement.

Each example below runs in a fresh session. The comments show the expected
plain-text results.

## Requirements

```lemma
I = Integrate(Exp(-a*x), x, 0, infinity) # => I = 1/a where a > 0 (diverges for a <= 0)
At(I, a=2) # => 1/2
```

Here `a > 0` is part of the result, not a global assumption about `a`.
`At` substitutes into requirements as well as the value: it discharges a
proved requirement, retains an unresolved one, and reports a violated one.
An ordered requirement is on the real line; substituting a nonreal value can
produce an ordered-comparison error.

Requirements can guard a scalar, Boolean, list, vector or matrix as a whole.
Supported arithmetic, indexing, transformations and structured operations
retain them. For example, an inverse of a symbolic matrix can carry a
nonzero-determinant requirement, even if a later product simplifies to the
identity. This is not a promise that every operation accepts every conditional
value: an unsupported consumer reports an error instead of dropping the guard.
Collection literals cannot contain conditional elements; a supported operation
may instead return a collection guarded as a whole.

| Situation | Behavior |
| --- | --- |
| `At` on a guarded value | Checks and substitutes the requirements and value. |
| Supported arithmetic, indexing and transforms | Preserve the requirements. |
| `Inverse` or `LinSolve` with an unknown determinant | May return an exact result guarded by a nonzero condition. |
| `Solve` with a requirement on a parameter | Guards the solution set and extracted solutions. A requirement involving a solve variable is rejected; a solve-variable declaration may express a restriction. |
| Calculus on conditional or unresolved piecewise input | Restricted; do not assume arbitrary conditional inputs are accepted. Calculus can itself *produce* guarded answers. |
| Conditional entries in a collection literal | Rejected; substitute first or work with an operation that guards the whole result. |

See [structures](../reference/structures.md), [algebra](../reference/algebra.md)
and [calculus](../reference/calculus.md) for individual operations and limits.
The contract for structured requirements is in [v0.10](../specs/v0.10.md),
with later syntax changes in [v0.12](../specs/v0.12.md).

## Case splits

```lemma
C = Integrate(x^k, x) # => C = x^(k + 1)/(k + 1) where k != -1; Ln(x) where k == -1
At(C, k=-1) # => Ln(x)
```

The result has separate branches rather than one answer with a single guard.
`At` can select a branch or retain unresolved branches. Scalar case splits also
support `+`, `-` and `*` with an ordinary exact, finite numeric scalar on either
side; each branch retains its condition. Division, powers, symbolic or
conditional operands, calls, calculus, collection entries and other unsupported
consumers reject a case split; select a branch first. See [v0.13](../specs/v0.13.md)
for the exact boundary. `Rank` and `NullSpace` can also return certified
case splits for a bounded class of symbolic matrices, not arbitrary symbolic
matrices. See [calculus results](../specs/v0.11.md) and
[structured linear algebra](../specs/v0.10.md#symbolic-rank-and-null-space-case-splits).

`where` is output notation, not input syntax. To introduce assumptions in
source use `Assuming`; to express ordered alternatives use `Piecewise`.
See [logic and domains](../reference/logic-domains.md).
