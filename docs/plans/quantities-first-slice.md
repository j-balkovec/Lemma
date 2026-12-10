# Quantities: first implementation slice

Status: design in progress; no quantity syntax in this document is implemented.

## Goal

Support a small exact mechanics workflow without treating units as ordinary
symbols or silently dropping dimensions. A quantity needs its magnitude and
dimensions together throughout arithmetic and display. Multiplicative units
come first; affine temperatures and measured physical constants are excluded.

## Proposed contract to validate before implementation

- Use a distinct immutable quantity value, storing an exact canonical SI
  magnitude and integer exponents for length, mass and time. A fixed offline
  table supplies exact conversion factors for a small set of explicit units.
- Unit spellings are contextual within explicit construction and conversion
  forms; ordinary user variables such as `m`, `s` and `g` remain available.
  Compound units use multiplication, division and bounded integer powers.
- Addition and subtraction require identical dimensions. Multiplication and
  division combine dimensions; scalar scaling is explicit and division by zero
  is an error. Conversion requires equal dimensions and never changes the
  physical value. Dimensionless behavior must be specified rather than inferred.
- Unknown or incompatible units, unsupported consumers and conditional or
  approximate values without an explicit retention contract are located
  errors. Never strip units to satisfy an existing scalar-only operation.
- Output needs deterministic, parseable canonical unit notation and a LaTeX
  rendering. Arbitrary precision, uncertainty, affine units, user-defined
  units and arrays of quantities require separate decisions.

## Integration and verification

The specification and an ADR must settle unit spellings, dimensionless results,
resource limits, conversion syntax and requirement retention before code. The
implementation will affect the value union, evaluator, arithmetic dispatch,
rendering, catalog and editor help; audit every exhaustive consumer and prohibit
unsupported operations at explicit boundaries. Tests must cover compatible and
incompatible sums, products and powers, conversions, cancellation to
dimensionless, zero and negative values, exact round trips, variable-name
collisions, conditional values, shape consumers, session isolation and
independent dimensional oracles. Existing programs and diagnostics must stay
unchanged. Benchmark representative scalar and quantity calculations against
the vision's warm-process budget.
