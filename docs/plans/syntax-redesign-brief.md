Historical record. Superseded by v0.9 and ADR 0012. Not current syntax or instructions.

# Syntax redesign brief

Status: **brief**, 2026-11-29. Records the owner's goals and the open
questions. Nothing here is decided. The next step is a proposal that answers
these questions with options and a recommendation, written after the
[language reference](todo.md#next-language-docs-then-syntax) exists.

## Owner goals

1. **Capitalized built-ins**, so built-in operations are visually distinct
   from user names.
2. **User-defined and overridable functions**, e.g. a user's own `exp`.
3. **More mathematical operations** (linear algebra and beyond).
4. **Good documentation first**, so changes are made against an accurate
   picture of the current language.

## What exists today (v0.7)

57 catalog names (`kernel/lemma_tooling/catalog.json`):

| Group | Names |
| --- | --- |
| Scalar functions | `sin cos tan asin acos atan exp ln log sqrt abs` |
| Calculus | `diff integrate limit lim sum` (plus `f'` and `d/dx`) |
| Algebra | `solve simplify expand factor approx N at` |
| Structures | `vector matrix dot matmul transpose conjugate asrow ascolumn row column linsolve total mean length shape map` |
| Logic and domains | `piecewise assuming true false not and or real positive negative integer` |
| Constants | `pi e i inf` |
| Keywords | `for from to` |

Note: `transpose` already exists (v0.3). Goal 3 partly overlaps with
features that are implemented but undiscoverable, which is the case for
documentation first.

## Open questions

### Capitalization

- **Wolfram style** (`Sin`, `Exp`, `Integrate`): built-ins live in their own
  namespace, so user names can never collide with them. This also solves
  most of the override question below.
- **Cost:** it conflicts with the "whiteboard notation" principle. Students
  type `sin(x)`, not `Sin(x)`, and every existing program breaks.
- Options to evaluate:
  1. Capitalized only (breaking; one migration).
  2. Both spellings accepted, capitalized canonical (no break, but two ways
     to write everything, which works against "precise semantics").
  3. Lowercase stays; capitalization only for commands like `Solve`,
     `Integrate`, while math functions (`sin`, `exp`) stay lowercase like
     on a whiteboard.
- What does the LaTeX output and Infoview tag show in each case?

### Defining and overriding functions

- Users can already define functions (`f(x) = ...`). The question is
  whether a user definition may **replace a built-in name**.
- Risk: in a language that promises precise semantics, a silently
  redefined `exp` changes the meaning of every later line.
- Options: forbid; allow with a visible warning and an Infoview marker;
  allow only if built-ins are capitalized (no collision possible);
  allow scoped overrides only.
- How do calculus and hover help treat an overridden name?

### New operations

Candidates to evaluate, grouped. Each needs exact semantics, domains and
error behavior, and a SymPy backing:

- Linear algebra: determinant, inverse, trace, rank, identity/zero matrices,
  eigenvalues/eigenvectors, norms, cross product, null space.
- Calculus: higher-order and partial derivative notation (`d^2/dx^2`),
  gradient, Jacobian, Taylor series.
- Number theory and discrete: factorial, binomial, gcd, lcm, mod,
  floor/ceil.
- More functions: hyperbolic, reciprocal trig, inverse hyperbolic.

### Process

- Syntax changes are a new spec version (v0.8) with a migration section.
- Do the operation additions separately from the naming change, so each
  can be reviewed on its own.
