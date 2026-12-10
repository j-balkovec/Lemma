# 0020: Exact mechanical quantities as distinct values

Status: implemented for the bounded v0.17 slice.

Quantities are not scalar symbols. The initial representation carries an
exact rational SI magnitude and bounded integer exponents for length, mass and
time in a distinct immutable value. An explicit contextual unit grammar uses
an offline table of exact multiplicative factors. It never consults user
bindings, and ordinary unit names remain user-owned outside that context.
Dimensionless results become ordinary scalars. No dependency is added.

Only audited arithmetic and explicit conversion consume quantities; every
other consumer rejects them with a located error rather than stripping units.
Conditional/approximate quantities, arrays, user-function parameters, affine
units and measured constants require later contracts. See [v0.17](../specs/v0.17.md).
