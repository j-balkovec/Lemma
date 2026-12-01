# Migrating to v0.12

v0.12 makes the syntax coherent under the rules in
[ADR 0016](../decisions/0016-v012-syntax-rules.md) and the
[v0.12 specification](../specs/v0.12.md). It is a breaking release with **no
silent changes**: every removed spelling is a located error whose suggestion
names the replacement. Edit each flagged line as in the tables below; nothing
is rewritten automatically.

## Old to new

### Names and constants

| v0.11                                                   | v0.12                                     |
| ------------------------------------------------------- | ----------------------------------------- |
| `Infinity`                                              | `infinity`                                |
| `inf`                                                   | `infinity`                                |
| `oo` (an ordinary name)                                 | `infinity`                                |
| `Pi`, `PI` (ordinary names)                             | `pi`                                      |
| `True`, `False` (ordinary names)                        | `true`, `false`                           |
| `Linsolve`                                              | `LinSolve`                                |
| `Asrow`                                                 | `AsRow`                                   |
| `Ascolumn`                                              | `AsColumn`                                |
| `Log(x)`                                                | `Ln(x)`                                   |
| —                                                       | `Log(x, b)` (base `b`)                    |
| `real`, `positive`, `negative`, `integer` as user names | another name; these are declaration words |
| `E`, `I`                                                | unchanged: ordinary user names            |

### Operators and indexing

| v0.11                                            | v0.12                                             |
| ------------------------------------------------ | ------------------------------------------------- |
| `Matmul(A, B)`                                   | `A @ B`                                           |
| `A * B` (two matrices, or a matrix and a vector) | `A @ B`                                           |
| `u * v` (two vectors)                            | `Dot(u, v)` or `u .* v`                           |
| `2**3`                                           | `2^3`                                             |
| `M^2` (error)                                    | `M^2`, any exact integer power of a square matrix |
| `M[i]` (error)                                   | row `i` as a vector; `M[i][j]` equals `M[i, j]`   |

### Solving and substitution

| v0.11                                        | v0.12                                                                 |
| -------------------------------------------- | --------------------------------------------------------------------- |
| `Solve fx = 0, fy = 0 for x, y`              | `Solve fx = 0, fy = 0 for [x, y]`                                     |
| `Solve ... for real(x), real(y)`             | `Solve ... for [real(x), real(y)]`                                    |
| `s = Solve x^2 = 4 for x` (error)            | `s = Solve(x^2 == 4, x)`                                              |
| result `(x, y) = (0, 0), (1, 1)`             | result `{x = 0, y = 0}, {x = 1, y = 1}`                               |
| `At(H, x=1, y=1)` retyped from a result      | `At(H, points[2])`                                                    |
| `DSolve y' = y for y(t)` (binds `y`)         | `y = DSolve(y' == y, y(t))`; the statement no longer binds            |
| constants `C1`, `C2`                         | `C₁`, `C₂` (also typed `C1`, `C2`), fresh names that skip bound names |
| `Det(A) = 0` (reported `'Det' is reserved.`) | `Det(A) == 0`, or `Solve Det(A) = 0 for a`                            |
| `At(x^2, x=2, z=5)`                          | `At(x^2, x=2)`; every binding must occur                              |
| `Diff(f, x, y)`                              | unchanged; `Diff(f, [x, y])` is also accepted                         |

### Removed forms

| v0.11                                                 | v0.12                                          |
| ----------------------------------------------------- | ---------------------------------------------- |
| `Integrate(f) dx`                                     | `Integrate(f, x)` or `Integrate f dx`          |
| `Sum(f), k = 1..3`                                    | `Sum(f, k, 1, 3)` or `Sum f, k = 1..3`         |
| `integrate x^2 dx`, `lim x->0 ...` (read as products) | `Integrate x^2 dx`, `Limit x->0 ...`           |
| `x where x > 0` (read as a product)                   | `Assuming(x, positive(x))` or `Piecewise(...)` |

### Display

| v0.11                                                 | v0.12                                                    |
| ----------------------------------------------------- | -------------------------------------------------------- |
| `x where positive(x)`                                 | `x where x > 0`                                          |
| `-x where negative(x)`                                | `-x where x < 0`                                         |
| LaTeX `valid for` on conditional vectors and matrices | `where`, as for scalars                                  |
| `zeta(p) where p > 1 (...)`, `Sqrt(pi)*erf(x)/2`      | unevaluated `Sum(...)`, `Integrate(...)` in Lemma syntax |
| `Integrate(1/(x^2+a), x, 0, Infinity)` (error)        | unevaluated `Integrate(1/(a + x^2), x, 0, infinity)`     |
| named solution sets                                   | `points: {x = 0, y = 0}, ...`                            |

### Python API

| v0.11                                     | v0.12                                                      |
| ----------------------------------------- | ---------------------------------------------------------- |
| `SolutionValue` (`variable`, `solutions`) | `SolutionSetValue` (`variables`, `points`, `requirements`) |
| `SystemSolutionValue`                     | `SolutionSetValue`; one solution is a `SolutionPoint`      |
| `ODESolutionValue`                        | `FunctionValue` with display-only `origin`                 |

## New error messages

Each message is located at the offending source and carries a suggestion.

| Message                                                      | When                                                                                               |
| ------------------------------------------------------------ | -------------------------------------------------------------------------------------------------- |
| `'{word}' is not a command.`                                 | A lowercase command word such as `integrate` is followed by an operand.                            |
| `'{name}' is not a defined function.`                        | An undefined lowercase command is called; the suggestion names the capitalized call.               |
| `'where' is not input syntax.`                               | `where` appears in input.                                                                          |
| `'**' is not an operator.`                                   | `**` is used for a power.                                                                          |
| `This hybrid form was removed in v0.12.`                     | `Integrate(f) dx` or `Sum(f), k = ...`.                                                            |
| `'{word}' is a declaration word.`                            | `real`, `positive`, `negative` or `integer` is used as a name or plain call.                       |
| `'{name}' is not a Lemma name.`                              | `Pi`, `PI`, `True`, `False`, `oo`, `Infinity`, `inf`, `Linsolve`, `Asrow`, `Ascolumn` or `Matmul`. |
| `This is an equation, not a definition.`                     | `=` has a built-in call or a non-name on its left, such as `Det(A) = 0` or `f(2) = 3`.             |
| `At binding {x} does not occur in the expression.`           | An `At` binding names no free variable.                                                            |
| `An equation needs = or ==.`                                 | A `Solve` or `DSolve` statement is given an inequality.                                            |
| `Inside a call, an equation is written with ==.`             | `=` appears inside a call, such as `Solve(x^2 = 4, x)`.                                            |
| `An equation argument is written lhs == rhs.`                | A `Solve` or `DSolve` argument is not an `==` relation.                                            |
| `Expected a variable, a declaration or a list.`              | A `Solve` variable argument is malformed.                                                          |
| `Several variables are written as a list.`                   | `for x, y` instead of `for [x, y]`.                                                                |
| `Solve needs at least one equation.`                         | `Solve(x)`.                                                                                        |
| `DSolve needs the unknown as its last argument.`             | `DSolve(...)` does not end with `y(t)`.                                                            |
| `A solution set is not a mathematical value.`                | A solution set is used in arithmetic.                                                              |
| `A solution is a set of bindings, not a mathematical value.` | A solution is used in arithmetic.                                                                  |
| `At expects name=value bindings or one solution.`            | `At` gets a value that is not a solution.                                                          |
| `A solution set takes one index.`                            | `points[1, 2]`.                                                                                    |
| `An equation carries a requirement on a solve variable.`     | An equation operand is conditional on the variable being solved.                                   |
| `The solution needs functions Lemma cannot write ({names}).` | A solution needs functions such as `LambertW`.                                                     |
| `* multiplies by a scalar only.`                             | `*` between two vectors or matrices.                                                               |
| `Matrix powers are limited to \|n\| <= 1000.`                | `M^n` with a very large exponent.                                                                  |
| `Log needs a base.`                                          | `Log(x)` or a bare `Log`.                                                                          |

The v0.9 renames remain in the [v0.9 migration guide](migrating-to-v0.9.md).
