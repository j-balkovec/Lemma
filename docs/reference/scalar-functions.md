# Scalar Functions

SymPy scalar functions; Lemma performs argument and structured-value checks. Wrong arity or kind and undefined results produce located errors; see [diagnostics](errors.md).

Each `lemma` block is independent; the comment after `=>` is the exact text result.

These lowercase scalar function names can be replaced by user definitions. A
call resolves the current binding before falling back to the built-in; a scalar
binding is not callable. Built-ins can be captured as unary function values.
The principal complex branches apply; exact undefined results produce errors.
Plain scalar names are not silently assumed real.

## `sin`

<!-- catalog: sin -->

**Signature:** `sin(x)`. **Category:** function.

Sine of a scalar, vector or matrix (entrywise for numeric structures). Unary; numeric vectors and matrices are mapped entrywise.

**Backing:** SymPy scalar functions; Lemma performs argument and structured-value checks.

**Related errors:** `Incorrect number of function arguments.` or `The expression is undefined.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
sin(pi/2) # => 1
```

## `cos`

<!-- catalog: cos -->

**Signature:** `cos(x)`. **Category:** function.

Cosine; exact symbolic arithmetic is preserved. Unary; numeric vectors and matrices are mapped entrywise.

**Backing:** SymPy scalar functions; Lemma performs argument and structured-value checks.

**Related errors:** `Incorrect number of function arguments.` or `The expression is undefined.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
cos(pi) # => -1
```

## `tan`

<!-- catalog: tan -->

**Signature:** `tan(x)`. **Category:** function.

Tangent; poles remain domain errors. Unary; numeric vectors and matrices are mapped entrywise; undefined poles error.

**Backing:** SymPy scalar functions; Lemma performs argument and structured-value checks.

**Related errors:** `Incorrect number of function arguments.` or `The expression is undefined.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
tan(pi/4) # => 1
```

## `asin`

<!-- catalog: asin -->

**Signature:** `asin(x)`. **Category:** function.

Principal inverse sine. Principal branch; unary scalar or numeric structure.

**Backing:** SymPy scalar functions; Lemma performs argument and structured-value checks.

**Related errors:** `Incorrect number of function arguments.` or `The expression is undefined.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
asin(1) # => pi/2
```

## `acos`

<!-- catalog: acos -->

**Signature:** `acos(x)`. **Category:** function.

Principal inverse cosine. Principal branch; unary scalar or numeric structure.

**Backing:** SymPy scalar functions; Lemma performs argument and structured-value checks.

**Related errors:** `Incorrect number of function arguments.` or `The expression is undefined.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
acos(1) # => 0
```

## `atan`

<!-- catalog: atan -->

**Signature:** `atan(x)`. **Category:** function.

Principal inverse tangent. Principal branch; unary scalar or numeric structure.

**Backing:** SymPy scalar functions; Lemma performs argument and structured-value checks.

**Related errors:** `Incorrect number of function arguments.` or `The expression is undefined.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
atan(1) # => pi/4
```

## `exp`

<!-- catalog: exp -->

**Signature:** `exp(x)`. **Category:** function.

Exponential function. Unary scalar or numeric structure.

**Backing:** SymPy scalar functions; Lemma performs argument and structured-value checks.

**Related errors:** `Incorrect number of function arguments.` or `The expression is undefined.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
exp(0) # => 1
```

## `ln`

<!-- catalog: ln -->

**Signature:** `ln(x)`. **Category:** function.

Natural logarithm. One argument; natural logarithm; undefined results error.

**Backing:** SymPy scalar functions; Lemma performs argument and structured-value checks.

**Related errors:** `Incorrect number of function arguments.` or `The expression is undefined.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
ln(e) # => 1
```

## `log`

<!-- catalog: log -->

**Signature:** `log(x)`. **Category:** function.

Natural logarithm; this release accepts one argument. One argument only; same natural logarithm as ln.

**Backing:** SymPy scalar functions; Lemma performs argument and structured-value checks.

**Related errors:** `Incorrect number of function arguments.` or `The expression is undefined.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
log(e) # => 1
```

## `sqrt`

<!-- catalog: sqrt -->

**Signature:** `sqrt(x)`. **Category:** function.

Principal square root; symbols stay complex unless explicitly assumed. Principal square root; symbols are complex unless explicitly constrained.

**Backing:** SymPy scalar functions; Lemma performs argument and structured-value checks.

**Related errors:** `Incorrect number of function arguments.` or `The expression is undefined.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
sqrt(4) # => 2
```

## `abs`

<!-- catalog: abs -->

**Signature:** `abs(x)`. **Category:** function.

Absolute value. Unary absolute value; symbols may remain complex.

**Backing:** SymPy scalar functions; Lemma performs argument and structured-value checks.

**Related errors:** `Incorrect number of function arguments.` or `The expression is undefined.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
abs(-3) # => 3
```
