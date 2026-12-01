# Algebra

SymPy symbolic transforms and solve, with Lemma-owned form and scope checks. Invalid arity, ambiguous solve variables, invalid bindings, or unsupported values produce located errors; see [diagnostics](errors.md).

Each `lemma` block is independent; the comment after `=>` is the exact text result.

`Solve` is a statement, not a composable `Solve(...)` function. Its equations
may be written with `=` or, equivalently, the relation `==` (v0.12). It solves one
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

**Signature:** `Approx(expr)`. **Category:** function.

Approximate at 15 significant digits. 15 significant digits; conditional requirements are retained.

**Backing:** SymPy symbolic transforms and solve, with Lemma-owned form and scope checks.

**Related errors:** `Incorrect number of arguments for {name}.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
Approx(1/2) # => Approx(0.5)
```

## `Solve`

<!-- catalog: Solve -->

**Signature:** `Solve lhs = rhs, ... for x, ...`. **Category:** keyword.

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
Solve x + y = 1, x - y = 0 for x, y # => (x, y) = (1/2, 1/2)
Solve 3*x^2 = 3*y, 3*y^2 = 3*x for real(x), real(y) # => (x, y) = (0, 0), (1, 1)
```

## `for`

<!-- catalog: for -->

**Signature:** `for x, y`. **Category:** keyword.

Choose the variables in a solve command. Only in a solve statement; each target is a bare name or a declaration such as `real(x)`.

**Backing:** SymPy symbolic transforms and solve, with Lemma-owned form and scope checks.

**Related errors:** `The Solve variable is ambiguous.` or `The equation is an identity.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
Solve x=1 for x # => x = 1
Solve x^2 = 4 for positive(x) # => x = 2
```
