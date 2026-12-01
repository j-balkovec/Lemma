Historical record. Superseded by v0.9 and ADR 0012. Not current syntax or instructions.

# Syntax redesign proposal

Status: **proposal**, 2026-11-30. This does not change the v0.7 specification or
implementation. The [owner brief](syntax-redesign-brief.md) asks for a naming
and extensibility decision after the [current reference](../reference/index.md).
The language and editor versions are separate. A future v0.8 specification and
migration guide must precede any syntax implementation.

## Current behavior to preserve in the discussion

Scalar built-in names already can be overridden: `exp(x)=x+1` followed by
`exp(2)` evaluates to `3`. The evaluator checks the session environment before
falling back to scalar built-ins. A scalar binding `sin=3` makes `sin(2)` an
undefined-function error rather than calling the built-in. Special forms,
constants, `N`, and structured operation names are reserved. Definitions capture
free bindings eagerly. This corrects the brief's implication that all overrides
are merely a future possibility; there is no current warning or Infoview marker.

## Capitalization

| Option | Benefits | Costs and migration | Rendering and Infoview |
| --- | --- | --- | --- |
| Capitalized only (`Sin`, `Integrate`) | Visually distinct, frees lowercase user names; one canonical spelling. | Breaks existing source and muscle memory; less whiteboard-like. Must specify capitalization and namespace for *every* family, including existing `N`, constants and syntax keywords. | Typeset mathematical meaning as ordinary `\\sin`, etc.; show operation label derived from the AST, not source spelling. |
| Both spellings, capitalized canonical | Existing files keep running while users learn the new spelling. | Two spellings increase teaching and completion complexity; lowercase aliases still collide with user definitions unless lookup priority is explicit. | Identical math and operation labels for equivalent resolved operations. |
| Mathematical functions lowercase; commands capitalized | Familiar `sin(x)` notation and visibly distinct `Solve`/`Integrate` commands. | Mixed convention; not all forms are cleanly commands (`diff` composes), and lowercase scalar override collisions remain. | Preserve conventional mathematical rendering; tags remain uppercase operation names. |

**Recommendation:** choose both spellings only as an explicitly time-bounded
migration, not as a permanent vague namespace. For v0.8, specify whether an
unqualified capitalized spelling is reserved before implementation; preserve
existing lowercase meaning during the transition, warn at the precise source
location, and provide an opt-in migration tool that shows a diff. Treat this as
an owner decision, not a promise of automatic removal. This balances readable
whiteboard notation and compatibility with the goal of visually identifiable
operations, at the cost of temporary duplicate spellings.

### Migration estimate and limits

A reproducible lexical inventory of the current tracked tree counted **lines
mentioning** candidate names, not a proven set of safe rewrites. It used
case-sensitive ASCII identifier boundaries over tracked `kernel/examples/*.lemma`,
`kernel/tests/*.py`, and `kernel/tests/fixtures/programs/*.txt`; a line counts
once per row even if it mentions several names. Comments, Python strings,
expected outputs, local names and shadowed built-ins can be counted, so test
figures are review candidates and can overstate actual edits. Untracked scratch
files and downstream users are excluded. Counts are a snapshot, not a promise
that a regex rewrite is safe.

| Candidate rename set | Tracked example lines | Python test lines | Test fixture lines |
| --- | ---: | ---: | ---: |
| Scalar built-ins (`sin` through `abs`) | 2 | 123 | 11 |
| Command/form spellings (`diff`, `integrate`, `limit`, `lim`, `sum`, `at`, `simplify`, `expand`, `factor`, `approx`, `solve`) | 4 | 328 | 21 |
| Both sets plus structured names, `piecewise`, and `assuming` | 8 | 939 | 53 |

Capitalized-only potentially touches the last row; the hybrid starts with the
command row. Keeping aliases need not change any of those lines initially, but
adds compatibility and documentation maintenance. Exact migration counts require
a parser-aware audit that distinguishes user shadowing and generated test data.

## Defining and overriding functions

| Option | Trade-off |
| --- | --- |
| Forbid overrides | Easy-to-predict built-ins, but breaks existing legal scalar definitions. |
| Allow with warning and Infoview marker | Preserves current programs and makes changed lookup visible; warnings must distinguish intentional use and be suppressible. |
| Capitalized built-ins only | Separates spellings if the namespace is actually reserved; does not decide what lowercase aliases mean during migration. |
| Scoped overrides only | Limits surprise but requires new scope syntax, visibility and capture semantics; unavailable today. |

**Recommendation:** preserve current scalar overrides for compatibility, but add
an explicit diagnostic or non-blocking warning and a visible definition marker
in a separately specified editor change. Do not silently reinterpret existing
programs. The parser and evaluation order remain authoritative: calculus
operates on the resolved captured function, including primes, while hover and
completion must identify whether the current source-order binding or a built-in
would be used. Later reassignments do not retroactively alter an eager capture.
A new scoping mechanism should be considered separately, with its own spec and
migration plan.

## New operations: first batch

Add operations separately from capitalization. Each proposed signature below is
illustrative, subject to a new spec and owner acceptance. Unless stated otherwise,
accept only unconditional values, preserve exact arithmetic and the existing
100,000-entry allocation budget, return located errors with actionable fixes,
and never silently approximate or discard domain requirements.
All four proposed names are currently ordinary user identifiers. Reserving them
would break definitions or calls using those spellings, so a v0.8 proposal must
specify collision handling and migration before adding any of them.

1. **`det(A)`**: A must be a nonempty square matrix of scalar entries. Return
   its exact scalar determinant; reject other ranks, nonsquare shapes and
   conditional inputs. Use `SymPy.ImmutableMatrix.det`. Symbolic determinants
   are valid; zero is a valid result. No `0×0` matrix exists in v0.7.
2. **`trace(A)`**: A must be a nonempty square matrix; return the exact sum of
   diagonal scalar entries. Reject other ranks, nonsquare matrices and
   conditional inputs. Use Lemma's scalar addition or SymPy trace with the same
   result; no implicit flattening.
3. **`inverse(A)`**: A must be a nonempty square matrix whose determinant is
   provably nonzero. Return the exact matrix inverse; singular or symbolically
   undecidable invertibility produces distinct located errors as `linsolve`
   does today. Reject conditional values and oversized results. Use SymPy's
   matrix solving against an identity matrix, with explicit verification tests.
4. **`gcd(a,b)`**: Require two concrete exact integers; return the nonnegative
   integer greatest common divisor, with `gcd(0,0)=0`. Reject approximate,
   symbolic, Boolean, structured and conditional arguments. Use `sympy.gcd`
   after Lemma's argument validation.

This batch improves exact linear algebra and discrete arithmetic without
introducing new syntax. Follow with identity/zero constructors after specifying
size and empty-shape rules; rank and null space after symbolic undecidability
and return representations are settled; eigenvalues/eigenvectors after
multiplicity, ordering and complex-domain rules; norms and cross product after
orientation and conjugation are specified. Higher/partial derivatives,
gradients, Jacobians and Taylor series need variable, order and shape contracts.
Factorial, binomial, lcm, mod, floor/ceil, hyperbolic and reciprocal/inverse
trigonometric functions need explicit domains and branch conventions before
prioritization. No implementation or syntax change is authorized by this page.
