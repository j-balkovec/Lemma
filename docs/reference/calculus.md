# Calculus

SymPy calculus and summation, with Lemma-owned parsing, variable scope and domain checks. Invalid arity, variables, unsupported conditional values, and invalid bounds produce located errors; see [diagnostics](errors.md).

Each `lemma` block is independent; the comment after `=>` is the exact text result.

Calculus on unresolved piecewise or conditional inputs is restricted; symbolic variables are not implicitly real.

Results are always Lemma values ([v0.11](../specs/v0.11.md)). Infinite bounds
and limit points use `Infinity`. A result valid only under a convergence
condition carries that condition as a requirement and says what happens
outside it; several closed forms on complementary conditions form a case split
whose branch is selected with `At`. Unevaluated integrals and sums print in
Lemma syntax, and a condition that cannot be stated in Lemma is a located error.

```lemma
Integrate(Exp(-a*x), x, 0, Infinity) # => 1/a where a > 0 (diverges for a <= 0)
```

`f'(x)` and repeated primes differentiate a defined one-parameter function;
primes on a multivariable function are ambiguous. Use `Diff(expr,x)` for a
partial derivative and nest calls for higher orders. Whiteboard statements
include `d/dx expr`, `Integrate expr dx`, `Limit x->point expr`, and
`Sum expr, k=lower..upper`; composable forms require touching parentheses.
One-sided limit syntax and higher-order `d^2/dx^2` syntax are not supported.
Calculus maps over supported scalar leaves of collections, preserving shape.

## `Diff`

<!-- catalog: Diff -->

**Signature:** `Diff(expr, x)`. **Category:** function.

Differentiate with a local scalar variable. Nest diff calls for higher derivatives. Exactly two arguments; the variable is a locally bound bare name; nest calls for higher derivatives.

**Backing:** SymPy calculus and summation, with Lemma-owned parsing, variable scope and domain checks.

**Related errors:** `Incorrect number of arguments for {name}.` or `A calculus variable must be a bare name.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
Diff(x^3,x) # => 3*x^2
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
Limit(Exp(-2*x), x, Infinity) # => 0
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
