# 0002: Explicit structured values and shape-aware evaluation

Status: Accepted by the session lead under the Milestone 2 delegation.

## Context

The [v0.3 specification](../v0.3.md) and five [research notes](../../../docs/research/structured-math/README.md)
compare conventions that disagree on indexing, rank promotion, conjugation, and
linear solves. Language semantics must be chosen before selecting backend behavior.

## Decision

Own immutable ListValue, VectorValue and MatrixValue types with scalar leaves and
explicit dimensions. Lists remain generic/ragged, numeric structures explicit.
Use 1-based exact indexing and no implicit flattening. Distinguish algebraic
products from dotted elementwise operators; use same-rank singleton broadcasting.
Keep vectors rank one and orientation conversions explicit. Dot is bilinear.

Validate kinds/shapes before transient lowering to SymPy ImmutableMatrix. Reject
non-square, singular, or undecidably invertible solves. Map scalar calculus and
simultaneous scalar substitutions over leaves; never inject arrays into scalar CAS
expressions. The backend probes demonstrated that such replacements are unsafe.

Structured functions capture AST plus immutable free bindings and specialize on
actual argument kinds. Scalar calculus parameters use hygienic symbolic slots
before substituting actual scalar values. Preserve the scalar v0.2 compilation
path and the display API. No protocol, host, or I/O responsibilities enter the core.

Diagnostics retain existing start fields, adding half-open end locations and
labeled operand spans. The spec owns exact texts; a diagnostics module centralizes
their construction. Parser, value/operation, and diagnostic interfaces are declared
by the lead before workers implement them.

## Alternatives and consequences

Implicitly interpreting every list as an array would hide raggedness/rank changes.
NumPy-style or Julia-style missing-axis promotion would choose opposing meanings
for the same vector/matrix expression. Fully abstract MatrixSymbol types would
require symbolic dimension and tensor-derivative semantics beyond this milestone.
Own entries plus a small shape algebra keep exact results and errors predictable.

Deferred features include slicing, negative/fancy indexing, tensor rank >2,
automatic least squares, conditional symbolic solves, and vector Jacobians.
New reserved names and the 100000-entry allocation bound are explicit compatibility
and resource decisions. See the v0.3 decisions table for each disagreement.
