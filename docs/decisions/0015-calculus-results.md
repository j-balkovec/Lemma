# ADR 0015: calculus results as Lemma values

Status: **Accepted by owner direction**, 2026-12-01 (v0.11 calculus packet).

## Context

Calculus answers leaked SymPy objects: `Infinity` was an ordinary symbol, so
`Integrate(Exp(-2*x), x, 0, Infinity)` printed `1/2 - Exp(-2*Infinity)/2`,
and parameter-dependent integrals printed SymPy `Piecewise` objects with
conditions such as `Abs(arg(a)) < pi/2`. The v0.10 specification describes a
`CaseSplitValue`, but no implementation existed. ADR 0014 keeps constants
lowercase; the owner asked for a capitalized `Infinity`.

## Decision

- Add `Infinity` as a reserved capitalized constant. `inf` remains an input
  spelling for compatibility; `oo` stays an ordinary name. This is a deliberate
  exception to ADR 0014's lowercase-constant rule, limited to `Infinity`.
- Add `lemma_math/calculus.py`, a semantics module that converts each backend
  calculus answer into a scalar, a `ConditionalValue`, a `CaseSplitValue` or a
  located error. Syntax modules remain SymPy-free.
- Extend `DomainAssumption` with a `predicate` kind (explicit comparisons and
  and/or combinations) and an optional `Otherwise` statement explaining what
  the operation yields outside the requirement.
- Add the public `CaseSplitValue`/`CaseBranch` types for the scalar subset of
  the v0.10 case-split contract. Only `At` consumes case splits; every other
  consumer rejects them with a located error.
- State complex-analysis convergence conditions as sufficient real-line
  predicates, using only the rewrites listed in [v0.11](../specs/v0.11.md).

## Consequences

Results never show raw backend spellings, and requirements stay explicit and
retained. Real-line restatement can reject a valid nonreal parameter value
(conservative, never wrong). Divergence is claimed only when certified by
evaluating the complement. Matrix `Rank`/`NullSpace` case splits were later
implemented under v0.10 with these types.
