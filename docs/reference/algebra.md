# Algebra

SymPy symbolic transforms and solve, with Lemma-owned form and scope checks. Invalid arity, ambiguous solve variables, invalid bindings, or unsupported values produce located errors; see [diagnostics](errors.md).

Each `lemma` block is independent; the comment after `=>` is the exact text result.

`Solve(...)` is a composable call; the statement form is equivalent sugar.
Equations in a call use `==`; statements accept `=` or `==`. It solves one
scalar equation over the default complex domain; an explicit `for x` selects
the target. Several comma-separated equations form a polynomial system solved
for every exact point, certified complete ([v0.11](../specs/v0.11.md)); real
points are listed before nonreal ones, and declarations such as `real(x)` in
the variable list keep only matching solutions. `At` evaluates replacement expressions in the outer environment,
then applies them simultaneously. Already captured definitions do not become
deferred; binding targets do not mutate session state. Transforms preserve
explicit retained assumption requirements.

## `At`

<!-- catalog: At -->

**Signature:** `At(expr, x=value, ...)`. **Category:** function.

Simultaneous scoped substitution into values and retained requirements. One expression and one or more distinct name=value bindings; replacements are simultaneous and scalar.

**Backing:** SymPy symbolic transforms and solve, with Lemma-owned form and scope checks.

**Related errors:** `Repeated substitution target.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
At(x^2,x=3) # => 9
```

## `Simplify`

<!-- catalog: Simplify -->

**Signature:** `Simplify(expr)`. **Category:** function.

Simplify a mathematical expression. One expression; retains conditional requirements.

**Backing:** SymPy symbolic transforms and solve, with Lemma-owned form and scope checks.

**Related errors:** `Incorrect number of arguments for {name}.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
Simplify((x^2-1)/(x-1)) # => x + 1
```

## `Expand`

<!-- catalog: Expand -->

**Signature:** `Expand(expr)`. **Category:** function.

Expand a mathematical expression. One expression; retains conditional requirements.

**Backing:** SymPy symbolic transforms and solve, with Lemma-owned form and scope checks.

**Related errors:** `Incorrect number of arguments for {name}.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
Expand((x+1)^2) # => x^2 + 2*x + 1
```

## `Factor`

<!-- catalog: Factor -->

**Signature:** `Factor(expr)`. **Category:** function.

Factor a mathematical expression. One expression; retains conditional requirements.

**Backing:** SymPy symbolic transforms and solve, with Lemma-owned form and scope checks.

**Related errors:** `Incorrect number of arguments for {name}.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
Factor(x^2-1) # => (x - 1)*(x + 1)
```

## `Approx`

<!-- catalog: Approx -->

**Signature:** `Approx(expr, digits?)`. **Category:** function.

`Approx(expr)` uses the existing 15-digit behavior and retains supported
conditional requirements. `Approx(expr, digits)` requests 2–100 decimal digits
of working precision for a direct exact finite real expression; bindings,
nested special forms, approximate inputs and symbolic values are rejected.
The requested precision is not a certified error bound. See
[v0.14](../specs/v0.14.md) for the restrictions and round-trip display.

**Backing:** SymPy symbolic transforms and solve, with Lemma-owned form and scope checks.

**Related errors:** `Incorrect number of arguments for {name}.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
Approx(1/2) # => Approx(0.5)
Approx(1/2, 30) # => Approx(1/2, 30)
```

## `Solve`

<!-- catalog: Solve -->

**Signature:** `Solve(eq, ..., [x, y])`. **Category:** keyword.

Call form `Solve(eq1, eq2, [x, y])` with `==` equations, or statement sugar
`Solve eq1, eq2 for [x, y]` with `=` or `==`; both evaluate the same call and
neither binds a name. The result is a solution set: `points = Solve(...)`,
`points[1]` is a solution and `At(expr, points[1])` substitutes it; a
single-variable set indexes to values. Several variables are always a list.
Solve one equation over the default complex domain, or a system of polynomial
or rational equations with rational coefficients for all exact solution points.
System results are certified complete; infinitely many solutions, roots without
radical closed forms, parameters and transcendental systems are located errors.
Declarations `real(x)`, `positive(x)`, `negative(x)` or `integer(x)` in the
variable list keep only solutions with that property.

**Backing:** SymPy symbolic transforms, solve and Groebner bases, with Lemma-owned form, scope and completeness checks.

**Related errors:** `The Solve variable is ambiguous.`, `The equation is an identity.`, `The system has infinitely many solutions.` or `Could not find every solution exactly.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
Solve x^2=4 for x # => x = -2, x = 2
Solve x + y = 1, x - y = 0 for [x, y] # => {x = 1/2, y = 1/2}
Solve 3*x^2 = 3*y, 3*y^2 = 3*x for [real(x), real(y)] # => {x = 0, y = 0}, {x = 1, y = 1}
points = Solve(x^2 + y^2 == 2, x == y, [x, y]) # => points: {x = -1, y = -1}, {x = 1, y = 1}
At(x*y + 1, points[2]) # => 2
roots = Solve(x^2 == 4, x) # => roots: x = -2, x = 2
roots[1] # => -2
```

## `RootBracket`

<!-- catalog: RootBracket -->

**Signature:** `RootBracket(expr, x, lower, upper, steps)`. **Category:** function.

Bisect a restricted rational-coefficient polynomial on an exact rational
interval. Returns `[estimate, absolute_residual, lower, upper]` as exact
rationals. A sign-changing bracket certifies at least one real root, not
uniqueness; the residual is not a certified distance bound. The expression,
bounds and step count are deliberately restricted; see [v0.15](../specs/v0.15.md).

**Backing:** exact polynomial evaluation and rational bisection.

**Related errors:** invalid polynomial, precision, bounds or sign bracket; see [diagnostics](errors.md).

```lemma
RootBracket(x^2-2, x, 1, 2, 2) # => [11/8, 7/64, 5/4, 3/2]
RootBracket(x-1, x, 0, 2, 5) # => [1, 0, 1, 1]
```

## `for`

<!-- catalog: for -->

**Signature:** `for [x, y]`. **Category:** keyword.

Choose the variables in a solve statement: one bare name, one declaration such as `real(x)`, or a bracketed list `[x, real(y)]`.

**Backing:** SymPy symbolic transforms and solve, with Lemma-owned form and scope checks.

**Related errors:** `The Solve variable is ambiguous.` or `The equation is an identity.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
Solve x=1 for x # => x = 1
Solve x^2 = 4 for positive(x) # => x = 2
```
