# 0007: Scoped assumptions with explicit conditional values

Status: Accepted by the language lead under owner delegation, 2026-11-28.

## Context

v0.5 conditions do not retain domain obligations erased by simplification. A
scientific result simplified under positive x must remain conditional when x
vanishes from its payload. Existing eager capture, canonical symbol identities,
pure library boundaries and unchanged unconditional results are constraints.

Installed SymPy probes showed that `refine` can consult global assumptions even
when passed explicit facts. Assumed Symbols with the same spelling are distinct
objects; leaving them in results causes ordinary substitution to miss them.

## Decision

[v0.6](../../kernel/specs/v0.6.md) introduces DomainAssumption and a flat
ConditionalValue around numeric/Boolean payloads. Facts are immutable and separate
from CAS simplification. Shared lifting helpers combine guards; false requirements
error, proved requirements discharge, and unknown requirements remain visible.
Aliases and functions capture values and guards together.

Use temporary fresh Dummy symbols with intrinsic real/positive/negative/integer
facts. Forward simultaneous substitution respects bound variables; restore exact
original symbols on exit. Never use global assumption contexts, `ask` or `refine`.
Existing numeric structures remain unchanged behind explicit conditional boundaries.

Lift scalar arithmetic, logic, scalar built-ins/functions, transforms and `at`.
Plot capture stores guards and sampling checks them before numeric evaluation.
Reject integer-constrained continuous curves. Reject unsupported conditional
calculus, equations and structured operations; later packets must specify their
domains and results before those guards can be removed safely.

## Options considered

| Approach | Benefit | Cost |
| --- | --- | --- |
| Add hidden fields to each existing value | Smaller public union | Existing constructors can silently drop requirements |
| Explicit conditional wrapper | Visible, auditable boundaries; old ordinary values unchanged | More lifting/consumer work |
| Global assumptions or assumed Symbols retained in values | Easy backend integration | Scope leakage and broken symbol identity |

Choose the explicit wrapper and local adapter. This borrows SymPy algebra rather
than implementing a CAS. It guarantees retention of explicit facts, not complete
domain inference or general theorem proving.

## Consequences and follow-ups

New public-value consumers must handle ConditionalValue. Conditional solver sets,
scientific precision/status metadata and quantities must compose with its guards.
Piecewise boundary calculus, conditional equations/structured algebra, discrete
plotting and general relational assumptions remain separate contracts. ADR 0006's
limits still apply to ordinary unwrapped v0.5 values; v0.6 addresses explicit scopes.

Sources: [SymPy symbol assumptions](https://docs.sympy.org/latest/guides/assumptions.html),
[refinement](https://docs.sympy.org/latest/modules/assumptions/refine.html).
