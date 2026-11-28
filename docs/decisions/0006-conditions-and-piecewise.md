# 0006: Explicit predicates and ordered scalar piecewise expressions

Status: Accepted by the language lead under owner delegation, 2026-11-28.

## Context

Scientific programs need conditions without conflating assignment, structural
equality, numeric truthiness or undecided mathematics. Existing complex-default
symbols and eager immutable capture must remain. SymPy supplies useful relation
and piecewise objects, but its Python truth coercion and branchwise differentiation
are not suitable language defaults.

## Decision

[v0.5](../../kernel/specs/v0.5.md) adds BooleanValue with private predicate storage,
`truth: bool | None` and free-symbol names. Keep numeric MathValue unchanged.
The existing public result wrappers render predicates without exposing CAS types.
Use dedicated syntax nodes and AST templates for predicate/conditional functions,
retaining current captured bindings and local parameter hygiene.

Use SymPy constructors for mathematical comparisons, logical combinations and
scalar Piecewise. Evaluate conditions left to right; skip known inactive branches
and preserve unresolved predicates. Require an explicit final scalar fallback.
Numeric values never become conditions implicitly. No assumption context or
process-global state is introduced.

Ordered relations use the extended real order. Unassumed symbolic operands may
remain unresolved; known nonreal operands error. This does not infer or install
global real assumptions. Equality remains meaningful over complex scalars.

Captured values use canonical CAS expressions. Simultaneous `at` substitutions
do not replay the source's short-circuit order, and simplification can erase
domain obligations. Document and test these limits; complete domain-preserving
values/assumptions are a later S2 packet. Concrete template calls retain ordered
AST evaluation and are the preferred route for guarded computations.

Defer calculus/summation on remaining symbolic Piecewise expressions until
boundary semantics are specified. In particular, a ReLU branch derivative at zero
is not a classical derivative. Version this restriction explicitly, including
backend-generated Piecewise inputs. Keep transforms, numeric calls, substitution
and plotting supported. Split known switch points before joining plot segments;
finite sampling still makes no continuity certificate.

## Alternatives and consequences

Treating booleans as scalars would silently permit `true+1`; rejecting unresolved
conditions would block symbolic functions; treating unknown as false would lose
valid branches. Reusing ordinary eager function calls for piecewise would evaluate
inactive undefined arithmetic. Dedicated ASTs and a small backend adapter address
those problems without creating an algebra engine or adding dependencies.

New reserved words and the calculus restriction are v0.5 compatibility changes.
Lists/vectors/matrices retain their numeric contracts. Strings/options, scoped
assumptions, conditional solution sets and complete S2 remain future packets.

Backend references: [SymPy symbolic/fuzzy booleans](https://docs.sympy.org/latest/guides/booleans.html)
and [Piecewise](https://docs.sympy.org/latest/modules/functions/elementary.html#piecewise).

## Subsequent scoped-domain decision

[ADR 0007](0007-scoped-assumptions.md) adds v0.6 explicit assumptions and conditional
scalar values. Their facts survive simplification and composition. This addresses
explicit scopes while retaining this ADR's historical limits for unwrapped v0.5
values, captured-CAS substitution order and piecewise boundary calculus.
