# Algebra

SymPy symbolic transforms and solve, with Lemma-owned form and scope checks. Invalid arity, ambiguous solve variables, invalid bindings, or unsupported values produce located errors; see [diagnostics](errors.md).

Each `lemma` block is independent; the comment after `=>` is the exact text result.

`Solve` is a statement, not a composable `Solve(...)` function. It solves one
scalar equation over the default complex domain; an explicit `for x` selects
the target. `At` evaluates replacement expressions in the outer environment,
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
Expand((x+1)^2) # => x**2 + 2*x + 1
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
Approx(1/2) # => 0.500000000000000
```

## `Solve`

<!-- catalog: Solve -->

**Signature:** `Solve lhs = rhs for x`. **Category:** keyword.

Legacy scalar equation solving over the default complex domain. Statement form for a scalar equation; ambiguous variables and identities error; default complex domain.

**Backing:** SymPy symbolic transforms and solve, with Lemma-owned form and scope checks.

**Related errors:** `The Solve variable is ambiguous.` or `The equation is an identity.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
Solve x^2=4 for x # => x = -2, x = 2
```

## `for`

<!-- catalog: for -->

**Signature:** `for x`. **Category:** keyword.

Choose the variable in a solve command. Only in a solve statement; target must be a bare name.

**Backing:** SymPy symbolic transforms and solve, with Lemma-owned form and scope checks.

**Related errors:** `The Solve variable is ambiguous.` or `The equation is an identity.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
Solve x=1 for x # => x = 1
```
