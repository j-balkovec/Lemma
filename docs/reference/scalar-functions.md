# Scalar Functions

SymPy scalar functions; Lemma performs argument and structured-value checks. Wrong arity or kind and undefined results produce located errors; see [diagnostics](errors.md).

Each `lemma` block is independent; the comment after `=>` is the exact text result.

Capitalized scalar built-ins are reserved and can be captured as unary function
values. Lowercase names are available for user definitions; a scalar binding is
not callable.
The principal complex branches apply; exact undefined results produce errors.
Plain scalar names are not silently assumed real.

## `Sin`

<!-- catalog: Sin -->

**Signature:** `Sin(x)`. **Category:** function.

Sine of a scalar, vector or matrix (entrywise for numeric structures). Unary; numeric vectors and matrices are mapped entrywise.

**Backing:** SymPy scalar functions; Lemma performs argument and structured-value checks.

**Related errors:** `Incorrect number of function arguments.` or `The expression is undefined.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
Sin(pi/2) # => 1
```

## `Cos`

<!-- catalog: Cos -->

**Signature:** `Cos(x)`. **Category:** function.

Cosine; exact symbolic arithmetic is preserved. Unary; numeric vectors and matrices are mapped entrywise.

**Backing:** SymPy scalar functions; Lemma performs argument and structured-value checks.

**Related errors:** `Incorrect number of function arguments.` or `The expression is undefined.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
Cos(pi) # => -1
```

## `Tan`

<!-- catalog: Tan -->

**Signature:** `Tan(x)`. **Category:** function.

Tangent; poles remain domain errors. Unary; numeric vectors and matrices are mapped entrywise; undefined poles error.

**Backing:** SymPy scalar functions; Lemma performs argument and structured-value checks.

**Related errors:** `Incorrect number of function arguments.` or `The expression is undefined.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
Tan(pi/4) # => 1
```

## `Asin`

<!-- catalog: Asin -->

**Signature:** `Asin(x)`. **Category:** function.

Principal inverse sine. Principal branch; unary scalar or numeric structure.

**Backing:** SymPy scalar functions; Lemma performs argument and structured-value checks.

**Related errors:** `Incorrect number of function arguments.` or `The expression is undefined.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
Asin(1) # => pi/2
```

## `Acos`

<!-- catalog: Acos -->

**Signature:** `Acos(x)`. **Category:** function.

Principal inverse cosine. Principal branch; unary scalar or numeric structure.

**Backing:** SymPy scalar functions; Lemma performs argument and structured-value checks.

**Related errors:** `Incorrect number of function arguments.` or `The expression is undefined.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
Acos(1) # => 0
```

## `Atan`

<!-- catalog: Atan -->

**Signature:** `Atan(x)`. **Category:** function.

Principal inverse tangent. Principal branch; unary scalar or numeric structure.

**Backing:** SymPy scalar functions; Lemma performs argument and structured-value checks.

**Related errors:** `Incorrect number of function arguments.` or `The expression is undefined.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
Atan(1) # => pi/4
```

## `Exp`

<!-- catalog: Exp -->

**Signature:** `Exp(x)`. **Category:** function.

Exponential function. Unary scalar or numeric structure.

**Backing:** SymPy scalar functions; Lemma performs argument and structured-value checks.

**Related errors:** `Incorrect number of function arguments.` or `The expression is undefined.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
Exp(0) # => 1
```

## `Ln`

<!-- catalog: Ln -->

**Signature:** `Ln(x)`. **Category:** function.

Natural logarithm. One argument; natural logarithm; undefined results error.

**Backing:** SymPy scalar functions; Lemma performs argument and structured-value checks.

**Related errors:** `Incorrect number of function arguments.` or `The expression is undefined.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
Ln(e) # => 1
```

## `Log`

<!-- catalog: Log -->

**Signature:** `Log(x)`. **Category:** function.

Natural logarithm; this release accepts one argument. One argument only; same natural logarithm as ln.

**Backing:** SymPy scalar functions; Lemma performs argument and structured-value checks.

**Related errors:** `Incorrect number of function arguments.` or `The expression is undefined.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
Log(e) # => 1
```

## `Sqrt`

<!-- catalog: Sqrt -->

**Signature:** `Sqrt(x)`. **Category:** function.

Principal square root; symbols stay complex unless explicitly assumed. Principal square root; symbols are complex unless explicitly constrained.

**Backing:** SymPy scalar functions; Lemma performs argument and structured-value checks.

**Related errors:** `Incorrect number of function arguments.` or `The expression is undefined.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
Sqrt(4) # => 2
```

## `Abs`

<!-- catalog: Abs -->

**Signature:** `Abs(x)`. **Category:** function.

Absolute value. Unary absolute value; symbols may remain complex.

**Backing:** SymPy scalar functions; Lemma performs argument and structured-value checks.

**Related errors:** `Incorrect number of function arguments.` or `The expression is undefined.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
Abs(-3) # => 3
```
