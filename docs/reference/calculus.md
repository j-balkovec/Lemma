# Calculus

SymPy calculus and summation, with Lemma-owned parsing, variable scope and domain checks. Invalid arity, variables, unsupported conditional values, and invalid bounds produce located errors; see [diagnostics](errors.md).

Each `lemma` block is independent; the comment after `=>` is the exact text result.

Calculus on unresolved piecewise or conditional inputs is restricted; symbolic variables are not implicitly real.

Results are always Lemma values ([v0.11](../specs/v0.11.md)). Infinite bounds
and limit points use `infinity`. A result valid only under a convergence
condition carries that condition as a requirement and says what happens
outside it; several closed forms on complementary conditions form a case split
whose branch is selected with `At`. Unevaluated integrals and sums print in
Lemma syntax, and a condition that cannot be stated in Lemma is a located error.
Scalar case splits also support the bounded numeric arithmetic in
[v0.13](../specs/v0.13.md).

```lemma
Integrate(Exp(-a*x), x, 0, infinity) # => 1/a where a > 0 (diverges for a <= 0)
```

`f'(x)` and repeated primes differentiate a defined one-parameter function;
primes on a multivariable function are ambiguous. Use `Diff(expr,x)` for a
partial derivative, `Diff(expr,x,2)` or `Diff(expr,x,y)` for higher and mixed
orders, and `Gradient`, `Hessian` or `Jacobian` for derivative vectors and
matrices. Whiteboard statements
include `d/dx expr`, `Integrate expr dx`, `Limit x->point expr`, and
`Sum expr, k=lower..upper`; composable forms require touching parentheses.
One-sided limit syntax and higher-order `d^2/dx^2` statement syntax are not
supported; use `Diff(expr, x, 2)`.
Calculus maps over supported scalar leaves of collections, preserving shape.

## `Diff`

<!-- catalog: Diff -->

**Signature:** `Diff(expr, x, ...)`. **Category:** function.

Differentiate with local scalar variables, applied in order. A positive integer
literal directly after a variable is that variable's order, so `Diff(f, x, 2)`
is a second derivative and `Diff(f, x, y)` a mixed partial. At least two
arguments; every variable is a locally bound bare name, and a list `[x, y]` names several
variables in order (`Diff(f, [x, y])` is `Diff(f, x, y)`); total order is at most 64.

**Backing:** SymPy calculus and summation, with Lemma-owned parsing, variable scope and domain checks.

**Related errors:** `Incorrect number of arguments for {name}.`, `A calculus variable must be a bare name.` or `A derivative order must be a positive integer literal after a variable.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
Diff(x^3,x) # => 3*x^2
Diff(x^3*y^2, x, 2, y) # => 12*x*y
```

## `DSolve`

<!-- catalog: DSolve -->

**Signature:** `DSolve(ode, y(a) == b, ..., y(t))`. **Category:** keyword.

Solve one linear ordinary differential equation exactly. Inside the call,
`y`, `y'`, `y''` and `y(t)`, `y'(t)` denote the unknown and its derivatives;
equations such as `y(0) == 0` or `y'(0) == 1` are initial conditions. The
statement sugar `DSolve ode, y(0) = 0 for y(t)` evaluates the same call. The
explicit solution must use elementary functions and is verified by
substitution. The result is a function value; `y = DSolve(...)` binds it
(v0.12: nothing is bound implicitly), so later lines can evaluate `y(1)` or
`y'(t)`. Integration constants are fresh names `C₁`, `C₂`, ... (also spelled
`C1`, `C2`) that skip names already bound; parameter denominators in the
solution become requirements. Numerical ODEs are out of scope.

**Backing:** SymPy `dsolve` and `checkodesol`, with Lemma-owned syntax, linearity, elementary-form and verification checks.

**Related errors:** `No closed-form solution was found.`, `Only linear ODEs are supported.` or `The solution needs special functions ({names}).`; see [diagnostics](errors.md) for causes and repairs.

```lemma
DSolve y'' + 4*y = Sin(t), y(0) = 0, y'(0) = 1 for y(t) # => y(t) = Sin(t)/3 + Sin(2*t)/3
y = DSolve(y' == k*y, y(t)) # => y(t) = C₁*Exp(k*t)
y(Ln(2)/k) # => 2*C₁ where k != 0
At(y(t), C1=3) # => 3*Exp(k*t)
```

## `Gradient`

<!-- catalog: Gradient -->

**Signature:** `Gradient(f, [x, y])`. **Category:** function.

Vector of first partial derivatives of a scalar expression, in variable-list
order. The list holds 1 to 16 distinct bare names, bound locally.

**Backing:** SymPy differentiation, with Lemma-owned variable scope and shape checks.

**Related errors:** `Gradient requires a scalar expression.` or `Expected a list of variable names.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
Gradient(x^3 - 3*x*y + y^3, [x, y]) # => Vector([3*x^2 - 3*y, -3*x + 3*y^2])
```

## `Hessian`

<!-- catalog: Hessian -->

**Signature:** `Hessian(f, [x, y])`. **Category:** function.

Square matrix whose entry `(i, j)` is `Diff(f, xi, xj)` for a scalar expression.

**Backing:** SymPy differentiation, with Lemma-owned variable scope and shape checks.

**Related errors:** `Hessian requires a scalar expression.` or `Repeated variable in the list.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
Hessian(x^3 - 3*x*y + y^3, [x, y]) # => Matrix([[6*x, -3], [-3, 6*y]])
```

## `Jacobian`

<!-- catalog: Jacobian -->

**Signature:** `Jacobian(F, [x, y])`. **Category:** function.

Matrix whose entry `(i, j)` is `Diff(Fi, xj)`. `F` is a list literal or a
vector or flat list value of scalar components, such as a vector-valued
function call `F(x, y)`.

**Backing:** SymPy differentiation, with Lemma-owned variable scope and shape checks.

**Related errors:** `Jacobian requires a flat list or vector of scalar components.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
Jacobian([x^2*y, Sin(x*y)], [x, y]) # => Matrix([[2*x*y, x^2], [y*Cos(x*y), x*Cos(x*y)]])
```

## `Integrate`

<!-- catalog: Integrate -->

**Signature:** `Integrate(expr, x, lower?, upper?)`. **Category:** function.

Indefinite integration with 2 arguments, or definite integration with 4. Exactly two or four arguments; the variable is local; bounds use the outer environment.

**Backing:** SymPy calculus and summation, with Lemma-owned parsing, variable scope and domain checks.

**Related errors:** `Incorrect number of arguments for {name}.` or `A calculus variable must be a bare name.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
Integrate(x,x,0,2) # => 2
Integrate(x^k, x) # => x^(k + 1)/(k + 1) where k != -1; Ln(x) where k == -1
```

## `Limit`

<!-- catalog: Limit -->

**Signature:** `Limit(expr, x, point)`. **Category:** function.

Two-sided finite limit; infinite points use their inherent direction. Exactly three arguments; finite points are two-sided.

**Backing:** SymPy calculus and summation, with Lemma-owned parsing, variable scope and domain checks.

**Related errors:** `Incorrect number of arguments for {name}.` or `A calculus variable must be a bare name.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
Limit(Sin(x)/x,x,0) # => 1
Limit(Exp(-2*x), x, infinity) # => 0
```

## `Sum`

<!-- catalog: Sum -->

**Signature:** `Sum(expr, k, lower, upper)`. **Category:** function.

Inclusive summation; the index is local. Four arguments, inclusive endpoints; index is local; unsupported bounds or reversed concrete ranges error.

**Backing:** SymPy calculus and summation, with Lemma-owned parsing, variable scope and domain checks.

**Related errors:** `Invalid summation bound.` or `Reversed summation bounds are not specified.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
Sum(k,k,1,3) # => 6
```

## `from`

<!-- catalog: from -->

**Signature:** `from lower to upper`. **Category:** keyword.

Specify definite integration bounds. Only in the statement form of definite integration; both bounds are required.

**Backing:** SymPy calculus and summation, with Lemma-owned parsing, variable scope and domain checks.

**Related errors:** `Missing integration differential.` or an expected-token diagnostic; see [diagnostics](errors.md) for causes and repairs.

```lemma
Integrate x dx from 0 to 1 # => 1/2
```

## `to`

<!-- catalog: to -->

**Signature:** `to upper`. **Category:** keyword.

Upper definite integration bound. Only after from in the statement form of definite integration.

**Backing:** SymPy calculus and summation, with Lemma-owned parsing, variable scope and domain checks.

**Related errors:** `Missing integration differential.` or an expected-token diagnostic; see [diagnostics](errors.md) for causes and repairs.

```lemma
Integrate x dx from 0 to 1 # => 1/2
```
