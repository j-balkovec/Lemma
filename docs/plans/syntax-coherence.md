# Syntax coherence review

Status: **review for owner decisions**, 2026-12-01. This proposes no change by
itself. It inventories syntax as implemented at commit `a9f00e2`, frames each
inconsistency as a decision, and recommends a set of language-wide rules.

**Method.** Every "today" example below was executed against `Session`; the
text after `=>` is the actual result or error message. Proposed syntax is
marked _proposed_ and was **not** executed. Sources read: `kernel/lemma_math/`
(`lexer.py`, `pratt.py`, `parser.py`, `forms.py`, `evaluator.py`,
`rendering.py`), `kernel/lemma_tooling/catalog.json`,
`extensions/vscode/syntaxes/lemma.tmLanguage.json`, `docs/reference/`,
`docs/examples/` and `kernel/examples/*.lemma` (read only).

Migration counts are tracked lines matching a pattern (`git grep -c`) and are
approximate; "docs" excludes historical plans, research and benchmarks.

**How to use this.** Sections D1–D12 each end in one decision. The ordered
decision list at the end is the one-sitting agenda; the proposed rules and the
two rewritten example files show where the recommendations lead together.

---

## D1. Statements versus calls

**Today.** Two operations exist only as statements, five exist as both, and the
statement forms cannot be bound to a name.

```text
Solve x^2 = 4 for x                 => x = -2, x = 2
s = Solve x^2 = 4 for x             => ERROR: A command cannot be used as an expression.
Solve(x^2 = 4, x)                   => ERROR: Expected ')'.
DSolve(y' = y, y)                   => ERROR: Expected ')'.

Integrate x^2 dx                    => x^3/3
Integrate x^2 dx from 0 to 1        => 1/3
Integrate(x^2, x)                   => x^3/3
Integrate(x^2) dx                   => x^3/3          (hybrid "grouped legacy" form)
F = Integrate x^2 dx                => ERROR: A command cannot be used as an expression.
d/dx x^3                            => 3*x^2
d/d x x^3                           => 3*x^2
Limit x->0 Sin(x)/x                 => 1
Sum k^2, k = 1..3                   => 14
Sum(k^2), k = 1..3                  => 14           (hybrid)
Simplify (x+1)^2 - x^2              => 2*x + 1
Approx pi                           => Approx(3.141592653589793)
```

Half-removed lowercase forms fail in two different ways, one of them silent:

```text
integrate x^2 dx                    => dx*integrate*x^2      (silent implicit multiplication)
lim x->0 Sin(x)/x                   => ERROR: Unexpected input after expression.
```

**Where.** `parser.py`: `_Parser.statement`, `_grouped_legacy_command`,
`_integral`, `_derivative`, `_limit`, `_summation`, `_solve`, `_dsolve`;
`forms.py`: `FORMS`, `lower_call`; `pratt.py`: `_prefix` ("A command cannot be
used as an expression"); `lexer.py`: `KEYWORDS`. Catalog marks `Diff`,
`Integrate`, `Limit`, `Sum`, `Simplify`, `Approx` as _function_ and `Solve`,
`DSolve` as _keyword_; the grammar colours all of them `keyword.control`.

**Options**, same program each time:

- **A. Status quo.** Solve/DSolve statements only; calculus has both.
  ```text
  Solve x^2 = 4 for x
  F(x) = Integrate(x^2, x)
  ```
- **B. Everything that returns a value is a call; statement forms are sugar for
  an exact call** and may be bound with `=`. _(proposed)_
  ```text
  roots = Solve(x^2 == 4, x)
  Solve x^2 = 4 for x                  # sugar, identical to Solve(x^2 == 4, x)
  F = Integrate x^2 dx                 # sugar allowed on a right-hand side
  ```
- **C. Calls only.** Remove every statement form, including `d/dx`. _(proposed)_
  ```text
  roots = Solve(x^2 == 4, x)
  F = Integrate(x^2, x)
  ```

**Recommendation: B.** Whiteboard sugar is the product's identity, but a
result you cannot name forces copy-paste (the critical points in `calc.lemma`
are retyped into `At`). Remove the hybrids (`Integrate(f) dx`,
`Sum(f), k = ...`) and make the old lowercase spellings a located "did you mean
`Integrate`?" error rather than silent multiplication.

**Migration.** Adds call forms for `Solve`, `DSolve`; no existing statement
breaks under B. Removing hybrids touches `_grouped_legacy_command` and 4 test and doc
lines. C would rewrite ~100 test lines (`Integrate`/`Limit`/`Sum`/`d/d`/transform
statements), ~40 doc lines and `main.lemma`.

---

## D2. `=` versus `==`: equations, definitions, comparisons

**Today.** `=` both defines and states an equation (only inside `Solve` /
`DSolve` statements and `At` bindings); `==` is a comparison. They are not
interchangeable anywhere:

```text
x == 3                              => x == 3
Solve y == 3 for y                  => ERROR: Expected '='.
Piecewise(1, y = 0, 2)              => ERROR: Expected ')'.
Piecewise(1, y == 0, 2)             => Piecewise(1, y == 0, 2)
Det(A) = 0                          => ERROR: 'Det' is reserved.        (parsed as a definition)
Det(A) == 0                         => 5*a - 2 == 0
Solve y^2 = 4 and y > 0 for y       => ERROR: A Boolean condition is required.
```

`Det(A) = 0` is the natural mistake and gets a misleading error.

**Where.** `parser.py` `_Parser.statement` (`left = right` → `_definition`),
`_solve`, `_dsolve`; `pratt.py` `_binding_power` (`==` at power 5);
`pratt.py` `_substitution` (`At` bindings use `=`).

**Options:**

- **A. Status quo**: `=` in statements, `==` in expressions.
- **B. `=` binds, `==` relates.** Definitions and `At` bindings use `=`;
  every equation or condition, including inside `Solve`/`DSolve`, uses `==`.
  The statement sugar keeps accepting `=` as a whiteboard alias. _(proposed)_
  ```text
  Solve(x^2 + y^2 == 1, x == y, [x, y])
  Piecewise(1, y == 0, 2)
  ```
- **C. `=` means equation inside equation-taking forms** (`Solve(...)`,
  `Piecewise`), `==` elsewhere. _(proposed)_ Conflicts with `At(x, x=1)`.

**Recommendation: B.** It is the only option that makes call forms of `Solve`
(D1) unambiguous next to `At` bindings. Improve the `Det(A) = 0` error to
"did you mean `Solve Det(A) = 0 for a` or `Det(A) == 0`?".

**Migration.** None if the statement sugar keeps `=`; ~62 test lines and ~43
doc lines use `Solve ... = ...` and keep working. New call forms only.

---

## D3. How unknowns and variables are named

**Today.** Six spellings for "the variable(s) of this operation":

```text
Diff(x^3, x)                        => 3*x^2          positional bare name
Diff(x^3, x, 2)                     => 6*x            positional name + order
Limit x->0 Sin(x)/x                 => 1              arrow
Sum k^2, k = 1..3                   => 14             binding + range
Integrate x^2 dx from 0 to 1        => 1/3            differential + from/to
Solve x + y = 1, x - y = 0 for x, y => (x, y) = (1/2, 1/2)
Solve x^2 = 4 for positive(x)       => x = 2          for + declaration
DSolve y' = k*y for y(t)            => y(t) = C1*Exp(k*t)
Hessian(x^3 - 3*x*y + y^3, [x, y])  => Matrix([[6*x, -3], [-3, 6*y]])
```

The forms do not accept each other's spellings:

```text
Gradient(x^2*y, x, y)               => ERROR: Incorrect number of arguments for Gradient.
Diff(x^2*y, [x, y])                 => ERROR: A calculus variable must be a bare name.
Solve x^2 = 4 for [x]               => ERROR: Expected a variable name.
Solve x + y = 1, x - y = 0 for (x, y)  => ERROR: Expected a variable name.
DSolve y' = y for y                 => ERROR: Expected '('.
```

`real(x)` is a declaration in `Solve` and `Assuming` even after the user
defines a function named `real` or `positive`:

```text
positive(x) = 1                     => positive(x) = 1
Solve x^2 = 4 for positive(x)       => x = 2
```

**Where.** `forms.py` `_variable`, `_variable_list`, `_derivatives`;
`parser.py` `_solve_variable`, `_dsolve`, `_limit`, `_summation`,
`_integral`; catalog signatures of `Diff`, `Gradient`, `Hessian`, `Jacobian`,
`Solve`, `for`, `DSolve`.

**Options:**

- **A. Status quo.**
- **B. One variable is a bare name; several are a bracketed list everywhere;
  declarations may appear inside the list.** _(proposed)_
  ```text
  Diff(f, x)          Diff(f, [x, y])          Diff(f, x, 2)
  Gradient(f, [x, y]) Solve(eqs, [real(x), real(y)])
  Solve fx = 0, fy = 0 for [x, y]           # sugar
  DSolve(ode, y(t))
  ```
- **C. Variadic everywhere** (`Gradient(f, x, y)`, `Solve(..., x, y)`);
  lists only for data. _(proposed)_ Conflicts with `Diff(f, x, 2)` orders
  and with `Integrate(f, x, a, b)` bounds.

**Recommendation: B.** A list is already how Lemma spells "several", it
separates variables from bounds and orders, and `for x, y` can stay as sugar.
Keep `y(t)` for function unknowns; it is the one place the variable _is_ the
point.

**Migration.** Additive if `for x, y` stays; `Diff(f, [x, y])` is new.
Reserving declaration words (D5) changes `positive(x) = ...` from allowed to an
error; `test_assumptions.py`, `test_conditions.py` and the
`fixtures/programs/conditions.txt` program define `positive(x)=x>0` and would
need renaming.

---

## D4. Bounds, ranges and approach points

**Today.**

```text
Integrate(f, x, 0, 1)        Integrate f dx from 0 to 1
Sum(k^2, k, 1, 3)            Sum k^2, k = 1..3
Limit(f, x, 0)               Limit x->0 f
k = 1..3                     => ERROR: Unexpected input after expression.
Limit x->0+ 1/x              => ERROR: Ambiguous limit bound. (one-sided: not specified)
```

`..` exists only in the `Sum` statement; `from ... to ...` only in the
`Integrate` statement; `->` only in the `Limit` statement.

**Options:** A. status quo; B. calls keep positional bounds, sugar keeps its
own words _(proposed)_; C. a shared range value `a..b` usable as
`Integrate(f, x, 0..1)` and `Sum(k^2, k, 1..n)` _(proposed)_.

**Recommendation: A for now**, revisit with one-sided limits. These are
whiteboard idioms that read well and do not collide; unify only if a range
value is needed for another feature.

**Migration.** None.

---

## D5. Capitalization and reserved names

**Today.** Operations are capitalized and reserved; constants, declarations
and grammar words are lowercase; lookalikes are silently ordinary symbols.

```text
pi => pi      Pi => Pi      PI => PI      e => e      E => E      i => i      I => I
Infinity => Infinity        inf => Infinity           infinity => infinity      oo => oo
True => True                1 < 2 And 2 < 3 => ERROR: Chained comparisons are not supported.
sin(pi)   => ERROR: 'sin' is not a defined function.
Not(1 > 2) => ERROR: 'Not' is not a defined function.
Assuming(Sqrt(x^2), Real(x)) => ERROR: Invalid assumption declaration.
```

Reservation is uneven:

```text
pi = 3   => ERROR: 'pi' is reserved.       Pi = 3 => Pi = 3
e = 2    => ERROR: 'e' is reserved.        E = 2  => E = 2
Sin = 2  => ERROR: 'Sin' is reserved.      sin(x) = x^2 => sin(x) = x^2   (allowed by v0.9)
Det = 2  => ERROR: 'Det' is reserved.      D = 2  => D = 2
real(x) = x => real(x) = x                 positive = 3 => positive = 3
I = Integrate(Exp(-a*x), x, 0, Infinity) => I = 1/a where a > 0 (diverges for a <= 0)
```

Compound names follow two styles: `NullSpace`, `ColumnSpace`, `DSolve`
(inner capitals) versus `Linsolve`, `Asrow`, `Ascolumn`, `Matmul` (one word).
`Log` is a second name for the natural log (`Log(100) => Ln(100)`;
`Log(8, 2) => ERROR: Incorrect number of function arguments.`).

**Where.** `evaluator.py` `constant`, `builtin`, `validate_variable`;
`lexer.py` `KEYWORDS`, `_pasted_alias`; `vocabulary.py` `STRUCTURED_NAMES`;
grammar `constant.language.math` (`pi|e|i|inf|Infinity`); catalog kinds
`constant`, `declaration`; [ADR 0014](../decisions/0014-v08-syntax.md) keeps
constants lowercase, [ADR 0015](../decisions/0015-calculus-results.md) makes
`Infinity` the exception.

**Options:**

- **A. Status quo.**
- **B. Mathematical constants stay lowercase (`pi`, `e`, `i`, `infinity`);
  capitalized lookalikes (`Pi`, `E`, `I`, `PI`, `True`, `Infinity`) are
  reserved and give "did you mean" errors.** _(proposed)_
- **C. Every built-in is capitalized** (`Pi`, `E`, `I`, `Infinity`, `Real(x)`,
  `True`, `And`). _(proposed)_ Mathematica-like, least whiteboard.

In every option, reserve declaration words and make lookalikes errors rather
than silent symbols, and rename one-word compounds to the inner-capital style
(`LinSolve`, `AsRow`, `AsColumn`) or the reverse.

**Recommendation: B, plus reserved lookalikes.** Constants are notation, not
operations; the silent `E`/`Pi`/`True` symbols are the real hazard. This
reverses the `Infinity` spelling the owner chose last packet, so it is an
explicit owner decision; keeping `Infinity` as the canonical exception is
a reasonable alternative.

**Migration.** B: `Infinity` → `infinity` in ~42 test lines, the calculus
docs, `docs/examples/calculus.lemma` and `calc.lemma`; grammar and catalog.
Lookalike reservation: new errors only. Renaming `Linsolve`/`Asrow`/`Ascolumn`:
~33 test lines, ~30 doc lines, `main.lemma`, `lin_alg.lemma`, grammar, catalog
and the v0.9 migration table.

---

## D6. Logical words and conditions in input

**Today.** `and`, `or`, `not` are lowercase words; symbols are errors; a
misspelled connective silently becomes multiplication:

```text
1 < 2 and 2 < 3       => true
not 1 > 2             => true
1 < 2 && 2 < 3        => ERROR: Unexpected character '&'.
x <> 1                => ERROR: Expected an expression.
x where x > 0         => where*x^2 > 0          (silent)
```

**Recommendation.** Keep the words. Make `where` a reserved word that gives
"conditions are written `Assuming(...)` or with `Piecewise`" (it is printed in
results, D7, so users will type it). No other decision needed.

**Migration.** One reserved word; no current program uses `where` as a name in
tests or examples.

---

## D7. How results print conditions and solutions

**Today.** Four spellings of a requirement and three of a solution set. None
of them is valid input.

```text
Inverse(A)                          => Matrix(...) where a != 2/5
Rank(A)                             => 3 where a != 2/5; 2 where a == 2/5
Assuming(1/a, positive(a))          => 1/a where positive(a)
Integrate(Exp(-a*x), x, 0, Infinity)=> 1/a where a > 0 (diverges for a <= 0)
Solve x^2 = 4 for x                 => x = -2, x = 2
Solve x + y = 1, x - y = 0 for x, y => (x, y) = (1/2, 1/2)
DSolve y' = k*y for y(t)            => y(t) = C1*Exp(k*t)
Eigenvalues(H00)                    => λ₁ = -3, λ₂ = 3
ev = Eigenvalues(...)               => ev = λ₁ = 1, λ₂ = 3
y                                   => (t) -> C1*Exp(k*t)
f(x) = x^2 + a                      => f(x) = a + x^2
```

Separators differ (`,` between requirements, `;` between cases); LaTeX says
`where` for scalars and `valid for` for vectors/matrices. A named result
doubles `=` (`ev = λ₁ = 1`).

**Where.** `rendering.py` `render_value` (cases `ConditionalValue`,
`CaseSplitValue`, `EigenvaluesValue`, `SolutionValue`,
`SystemSolutionValue`, `ODESolutionValue`, `FunctionValue`), `_container`;
`values.py` `DomainAssumption.text`.

**Options:**

- **A. Status quo.**
- **B. Display is math, not input:** keep `where`, but print every requirement
  as a relation in Lemma syntax (`positive(a)` → `a > 0`), use `;` only between
  cases, and print named results as `ev: λ₁ = 1, λ₂ = 3`. _(proposed)_
- **C. Every result text is valid input** that reproduces the value
  (`[x == -2, x == 2]`, `Piecewise(3, a != 2/5, 2)`, `Exp(k*t)` with
  requirements in `Assuming(...)`). _(proposed)_ Round-trips, reads worse.

**Recommendation: B.** The Infoview LaTeX is the primary display; text should
read like a whiteboard and be unambiguous, but forcing round-trip makes common
answers ugly. Keep round-trip for plain scalars, vectors and matrices (already
tested in `test_display_roundtrip.py`).

**Migration.** `positive(a)`-style text: ~27 test lines and ~9 lines in the
guides and reference. `ev:` prefix: 1 test.

---

## D8. Substitution, evaluation and binding

**Today.** Expressions use `At`; functions use calls; a matrix built from an
expression cannot be called; `DSolve` is the only statement that silently
binds a name; `At` ignores names that do not occur.

```text
f(2)                                => a + 4
At(f(x), x=2)                       => a + 4
At(f, x=2)                          => ERROR: A function cannot be used as a scalar.
At(x^2, x=2, z=5)                   => 4            (unused binding accepted)
H = Hessian(x^3 - 3*x*y + y^3, [x, y])
At(H, x=1, y=1)                     => Matrix([[6, -3], [-3, 6]])
H(1, 1)                             => ERROR: 'H' is not a defined function.
DSolve y' = k*y for y(t)            => y(t) = C1*Exp(k*t)      (binds y)
y(Ln(2)/k)                          => 2*C1 where k != 0
At(y(t), t=Ln(2)/k)                 => 2*C1 where k != 0
x = 3
Solve x^2 = 4 for x                 => x = -2, x = 2           (does not bind x)
```

**Where.** `pratt.py` `_substitution`; `evaluator.py` `_substitute`,
`_apply_function`; `session.py` `_evaluate` (`DSolve` case assigns
`self._environment[...]`); `lemma_tooling/execution.py` special-cases the
`DSolve` binding.

**Options:**

- **A. Status quo.**
- **B. Only `=` introduces names.** `DSolve` returns a function value that the
  user binds: `y = DSolve(y' == k*y, y(t))`; the statement sugar does not bind.
  `At` on an unused name is an error. _(proposed)_
- **C. Solving statements bind their unknowns** (`Solve ... for x` would bind
  `x` to the solution list). _(proposed)_ Breaks every later use of `x` as a
  symbol.

**Recommendation: B.** Implicit binding is invisible in the source and is the
only exception to "the `.lemma` file is the source of truth" read top to
bottom. Making `At` strict catches typos (`At(H, x=1, z=1)`).

**Migration.** `DSolve` binding: the ~21 `DSolve` test lines (most then call
`y`), the calculus guide and reference, both calculus examples. Strict `At`: audit ~137 `At(` test lines
(most bind used names).

---

## D9. Integration constants and other generated names

**Today.** `DSolve` introduces `C1`, `C2`, … as ordinary symbols that ignore,
and visually collide with, user bindings:

```text
C1 = 5                              => C1 = 5
DSolve y' = y for y(t)              => y(t) = C1*Exp(t)
y(0)                                => C1            (not 5)
At(y(t), C1=3)                      => 3*Exp(k*t)    (after DSolve y' = k*y)
```

**Options:** A. status quo; B. fresh names that avoid existing bindings
(`C3` if `C1`, `C2` are bound) _(proposed)_; C. reserve `C1…C9` _(proposed)_.

**Recommendation: B.** Cheap, keeps `At(y(t), C1=3)` working, removes a
confusing display.

**Migration.** `odes.py` only; no test binds `C1`.

---

## D10. Collections and operators

**Today.** Lists are data; `Vector`/`Matrix` are math; operators disagree on
what `*` means:

```text
[1,2] + [3,4]                       => ERROR: Operation + does not accept a list.
Matrix([[1,2],[3,4]]) @ [1,1]       => ERROR: Operation @ does not accept a list.
Jacobian([x^2*y, Sin(x*y)], [x, y]) => Matrix([[2*x*y, x^2], [y*Cos(x*y), x*Cos(x*y)]])
Det([[1,2],[3,4]])                  => ERROR: Invalid arguments for Det.
M * M                               => Matrix([[7, 10], [15, 22]])   (matrix product)
M @ M                               => Matrix([[7, 10], [15, 22]])
Matmul(M, Vector([1,1]))            => Vector([3, 7])
Vector([1,2]) * Vector([3,4])       => ERROR: Operator * is ambiguous for two vectors.
M^2                                 => ERROR: Invalid arguments for ^.
M .* M  => Matrix([[1, 4], [9, 16]])      M .^ 2 => Matrix([[1, 4], [9, 16]])
2**3                                => ERROR: Expected an expression.
2x => 2*x      x y => x*y      xy => xy
```

**Options:** A. status quo; B. `@` is the only matrix product, `*` is scalar
or elementwise-with-scalar only, drop `Matmul`, allow `M^n` for square `M`
_(proposed)_; C. `*` is the matrix product (as today for matrices), `@` and
`Matmul` removed _(proposed)_.

**Recommendation: B.** Two spellings of the same product plus a third named
function is the clearest redundancy in the language, and `*` already refuses
vectors. Make `**` a "did you mean `^`" error.

**Migration.** `test_structured_conformance.py` parametrizes the matrix
product over `*`, `@` and `matmul`; `Matmul` appears in 7 test lines, 8 doc
lines and `main.lemma`; catalog, grammar, migration table.

---

## D11. Indexing

**Today.** One-based, comma-separated for matrices, chained for nested lists:

```text
v[1] => 10        v[0] => ERROR: Index 0 is out of bounds ... Indices start at 1
v[-1] => ERROR    v[1:2] => ERROR: Index ranges are not supported in v0.3.
M[1, 2] => 2      M[1][2] => ERROR: Expected 2 indices for shape (2, 2); got 1.
ev[1] => [1, 1]   ev[1][1] => 1
```

**Recommendation.** Keep one-based; decide whether `M[1]` is the first row
(consistent with list chaining) or stays an error. Fix the "v0.3" text.

**Migration.** Either way, additive.

---

## D12. Lines, comments and derivatives notation

**Today.** One statement per physical line; no continuation; `#` comments
only; three derivative notations with different reach.

```text
f(x) = x +            => ERROR: Expected an expression.      (no continuation)
// c                  => ERROR: Expected an expression.
x = 1 # note          => x = 1
f'(x) => 2*x          f'' => (x) -> 2       d/dx x^3 => 3*x^2
g'(x, y)              => ERROR: Primes on a multi-variable function are ambiguous.
d^2/dx^2 x^3          => ERROR: Derivative order syntax is not specified.
DSolve y'' + 4*y = Sin(t), ...   (bare y'' means y''(t) only inside DSolve)
```

**Recommendation.** Keep all three derivative notations (prime for functions,
`d/dx` sugar, `Diff` call) and add multiline only together with the info-panel
protocol work already planned. No decision needed now beyond confirming that.

---

## Proposed language-wide rules

| #   | Rule                                                                                                                                                                                                                      | Current violations                                                                                                                                                                         |
| --- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| R1  | Everything that produces a value is a call; statement forms are sugar for one exact call and can appear on the right of `=`.                                                                                              | `Solve`, `DSolve` (no call form); `F = Integrate x^2 dx` rejected; hybrids `Integrate(f) dx`, `Sum(f), k = ...`                                                                            |
| R2  | `=` introduces names (definitions, `At` bindings); `==` states every relation, including equations. Sugar may accept `=` for equations.                                                                                   | `Solve`/`DSolve` equations; `Det(A) = 0` parsed as a definition                                                                                                                            |
| R3  | Only `=` introduces names. No statement binds implicitly.                                                                                                                                                                 | `DSolve` binds `y`                                                                                                                                                                         |
| R4  | One variable is a bare name; several are a bracketed list; declarations (`real(x)`) may appear wherever a variable is named.                                                                                              | `Solve ... for x, y` (unbracketed), `Diff` (no list form)                                                                                                                                  |
| R5  | Built-in operations are capitalized and reserved; constants, declarations and grammar words are lowercase and reserved; capitalized or lowercase lookalikes of either are errors with a suggestion, never silent symbols. | `Pi`, `E`, `I`, `PI`, `True`, `infinity` (silent symbols); `Infinity` (capitalized constant); `real`, `positive`, … (not reserved); lowercase `integrate`, `where` (silent multiplication) |
| R6  | Compound built-in names use inner capitals.                                                                                                                                                                               | `Linsolve`, `Asrow`, `Ascolumn`, `Matmul`                                                                                                                                                  |
| R7  | One spelling per operation.                                                                                                                                                                                               | `Log` = `Ln`; `Matmul` = `@` = `*` on matrices; `inf` = `Infinity`                                                                                                                         |
| R8  | Results print requirements as relations in Lemma syntax, `,` between requirements and `;` between cases; plain values round-trip.                                                                                         | `positive(a)`; `ev = λ₁ = …`; LaTeX `where` vs `valid for`                                                                                                                                 |
| R9  | Generated names never collide with or ignore user bindings.                                                                                                                                                               | `DSolve` constants `C1`, `C2`                                                                                                                                                              |
| R10 | `At` is strict: every binding must name a free variable of the expression.                                                                                                                                                | `At(x^2, x=2, z=5) => 4`                                                                                                                                                                   |

---

## The owner's examples under the recommended rules

Proposed syntax, **not executed**. Lines without changes are kept.

### `kernel/examples/lin_alg.lemma`

| Current                                  | Recommended                              |
| ---------------------------------------- | ---------------------------------------- |
| `A = Matrix([[2,1,0],[1,3,1],[0,1,a]])`  | `A = Matrix([[2,1,0],[1,3,1],[0,1,a]])`  |
| `b = Vector([1,2,3])`                    | `b = Vector([1,2,3])`                    |
| `Det(A)`                                 | `Det(A)`                                 |
| `Trace(A)`                               | `Trace(A)`                               |
| `Solve Det(A) = 0 for a`                 | `critical = Solve(Det(A) == 0, a)`       |
| `Ainv = Inverse(A)`                      | `Ainv = Inverse(A)`                      |
| `Simplify(A @ Ainv)`                     | `Simplify(A @ Ainv)`                     |
| `Linsolve(At(A,a=2),b)`                  | `LinSolve(At(A, a=2), b)`                |
| `x = Linsolve(A,b)`                      | `x = LinSolve(A, b)`                     |
| `Simplify(A @ x)`                        | `Simplify(A @ x)`                        |
| `Acritical = At(A,a=2/5)`                | `Acritical = At(A, a=critical[1])`       |
| `n = NullSpace(Transpose(Acritical))[1]` | `n = NullSpace(Transpose(Acritical))[1]` |
| `Transpose(Acritical) @ n`               | `Transpose(Acritical) @ n`               |
| `Dot(n,b)`                               | `Dot(n, b)`                              |
| `Det(Transpose(A)) == Det(A)`            | `Det(Transpose(A)) == Det(A)`            |

The substantive change is that the singular value is computed once and reused
instead of retyped as `2/5`.

### `kernel/examples/calc.lemma`

| Current                                                   | Recommended                                                           |
| --------------------------------------------------------- | --------------------------------------------------------------------- |
| `f(x, y) = x^3 - 3*x*y + y^3`                             | `f(x, y) = x^3 - 3*x*y + y^3`                                         |
| `fx = Diff(f(x, y), x)`                                   | `fx = Diff(f(x, y), x)`                                               |
| `fy = Diff(f(x, y), y)`                                   | `fy = Diff(f(x, y), y)`                                               |
| `Solve fx = 0, fy = 0 for x, y`                           | `points = Solve(fx == 0, fy == 0, [x, y])`                            |
| `Solve fx = 0, fy = 0 for real(x), real(y)`               | `real_points = Solve(fx == 0, fy == 0, [real(x), real(y)])`           |
| `H = Hessian(f(x, y), [x, y])`                            | `H = Hessian(f(x, y), [x, y])`                                        |
| `H00 = At(H, x=0, y=0)`                                   | `H00 = At(H, x=real_points[1, 1], y=real_points[1, 2])`               |
| `H11 = At(H, x=1, y=1)`                                   | `H11 = At(H, x=real_points[2, 1], y=real_points[2, 2])`               |
| `Det(H00) < 0`                                            | `Det(H00) < 0`                                                        |
| `Det(H11) > 0 and H11[1, 1] > 0`                          | `Det(H11) > 0 and H11[1, 1] > 0`                                      |
| `Eigenvalues(H00)`                                        | `Eigenvalues(H00)`                                                    |
| `Eigenvalues(H11)`                                        | `Eigenvalues(H11)`                                                    |
| `Gradient(f(x, y), [x, y])`                               | `Gradient(f(x, y), [x, y])`                                           |
| `F(x, y) = Vector([x^2*y, Sin(x*y)])`                     | `F(x, y) = Vector([x^2*y, Sin(x*y)])`                                 |
| `Jacobian(F(x, y), [x, y])`                               | `Jacobian(F(x, y), [x, y])`                                           |
| `DSolve y'' + 4*y = Sin(t), y(0) = 0, y'(0) = 1 for y(t)` | `y = DSolve(y'' + 4*y == Sin(t), y(0) == 0, y'(0) == 1, y(t))`        |
| `DSolve y' = k*y for y(t)`                                | `g = DSolve(g' == k*g, g(t))`                                         |
| `y(Ln(2)/k)`                                              | `g(Ln(2)/k)`                                                          |
| `I = Integrate(Exp(-a*x), x, 0, Infinity)`                | `I = Integrate(Exp(-a*x), x, 0, infinity)` _(only under D5 option B)_ |
| `At(I, a=2)`                                              | `At(I, a=2)`                                                          |

Statement sugar (`Solve fx = 0, fy = 0 for [x, y]`) would remain valid for
display-only lines; the rewrite uses calls only where a result is reused.
Indexing a solution set as `points[1, 2]` assumes solution sets become a
list of points, which is part of decision 1.

---

## Decisions for the owner, most consequential first

1. **Composable `Solve`/`DSolve` (D1).** Do value-returning statements get an
   exact call form that can be bound, and what value does a solution set
   become (a list of points, a list of `x == v` relations)?
2. **`=` versus `==` for equations (D2).** Is `==` the relation everywhere in
   expressions, with `=` kept only as statement sugar?
3. **Implicit binding (D8).** Should `DSolve` stop binding `y`, and should `At`
   reject unused names?
4. **Variable lists (D3).** Is `[x, y]` the one spelling for several
   variables, with declarations allowed inside it?
5. **Constants and reserved lookalikes (D5).** Lowercase constants with
   reserved capitalized lookalikes, or capitalize every built-in? Keep
   `Infinity` as an exception? Reserve declaration words?
6. **Operator redundancy (D10).** `@` only for matrix products, drop
   `Matmul`, allow `M^n`?
7. **Built-in naming (D5, R6–R7).** Rename `Linsolve`/`Asrow`/`Ascolumn`;
   drop `Log` or give it a base argument.
8. **Result display (D7).** Relations everywhere in requirement text,
   named-result prefix, one LaTeX wording.
9. **Legacy hybrids and silent traps (D1, D6).** Remove `Integrate(f) dx` and
   `Sum(f), k = ...`; reserve `where`; make lowercase command spellings and
   `**` located errors.
10. **Generated constants (D9)** and **indexing `M[1]` (D11).** Small,
    independent clean-ups.

## Owner decisions (2026-12-01)

The owner accepted the review with the following decisions, implemented as
[v0.12](../specs/v0.12.md) under
[ADR 0016](../decisions/0016-v012-syntax-rules.md):

1. **Composable `Solve`/`DSolve` (D1).** Both get call forms that can be bound
   (`points = Solve(...)`). A solution set is a list of solutions and each
   solution is a set of bindings; `At(H, points[1])` accepts a solution.
   Single-variable solutions index naturally. Conditions and case splits from
   v0.10 carry through.
2. **Relations (D2).** `==` is the relation in every expression, including
   equations passed to calls; `=` only introduces names (definitions and `At`
   bindings). Statement sugar keeps `=`: `Solve fx = 0, fy = 0 for [x, y]`
   stays valid and desugars to exactly one call.
3. **Binding (D8).** `DSolve` no longer binds implicitly; `y = DSolve(...)`
   binds explicitly. `At` is strict: every binding names a free variable.
4. **Variable lists (D3).** Several variables are always `[x, y]`, with
   declarations allowed inside (`[real(x), real(y)]`); `Diff` gets the list
   form.
5. **Constants and lookalikes (D5).** Constants are lowercase: `pi`, `e`, `i`,
   `infinity`. Reserve declaration and grammar words. `Pi`, `PI`, `Infinity`,
   `True`, `False`, `inf` and `oo` give "did you mean" errors. `E` and `I`
   stay ordinary user names (energy, current, an integral named `I`).
6. **Operators (D10).** `@` is the matrix product; `M * M` on two matrices is
   an error suggesting `@`; `M^n` works for square `M` and integer `n`
   (negative `n` via `Inverse`, carrying its condition). `Matmul` is dropped.
7. **Naming (D5, R6–R7).** `LinSolve`, `AsRow`, `AsColumn`. `Ln` is the only
   natural logarithm; `Log(x, b)` requires a base.
8. **Display (D7).** Requirements print as relations in Lemma syntax (`a > 0`,
   never `positive(a)`), `,` between requirements, `;` between cases, one
   LaTeX wording. Every plain result's text round-trips as valid input.
9. **Silent traps (D1, D6).** Lowercase command words, `where` and `**` are
   located errors; the hybrids `Integrate(f) dx` and `Sum(f), k = 1..3` are
   removed. `Det(A) = 0` says "use == for an equation".
10. **Generated constants (D9) and indexing (D11).** Integration constants get
    fresh names that never collide with user bindings and render as `C₁`,
    `C₂`; the `M[1][2]` versus `M[1, 2]` inconsistency is fixed.
