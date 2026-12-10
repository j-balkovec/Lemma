# Logic Domains

Lemma controls evaluation and retained requirements; SymPy supplies predicates, Piecewise and assumption reasoning. Invalid conditions, declarations, incompatible assumptions, or unsupported consumers produce located errors; see [diagnostics](errors.md).

Each `lemma` block is independent; the comment after `=>` is the exact text result.

`==` and `!=` support complex equality; ordering comparisons require real
operands when their non-realness is known. Unknown predicates remain symbolic.
Logic uses true, false and unresolved values with left-to-right short circuit:
false `and` and true `or` skip the right side. Numbers are not implicitly
Booleans. `Piecewise` selects in source order and evaluates only branches that
may be active; its final fallback is mandatory. `Assuming` introduces local
facts and preserves unresolved requirements in the result, including through
supported arithmetic and transformations. It does not change global bindings
or silently make all symbols real. Conditional results may guard a scalar,
Boolean, list, vector or matrix as a whole; collection literals cannot contain
conditional elements. See [working with requirements](../guides/requirements.md)
for supported consumers, calculus results, case splits and solving restrictions.

## `Piecewise`

<!-- catalog: Piecewise -->

**Signature:** `Piecewise(value, condition, ..., fallback)`. **Category:** function.

Ordered scalar branches with an explicit fallback; known inactive branches are skipped. Odd argument count, at least three; at most 64 branch pairs; conditions are checked in order and inactive branches skipped.

**Backing:** Lemma controls evaluation and retained requirements; SymPy supplies predicates, Piecewise and assumption reasoning.

**Related errors:** `Invalid Piecewise form.` or `A Boolean condition is required.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
Piecewise(2,x>0,0) # => Piecewise(2, x > 0, 0)
```

## `Assuming`

<!-- catalog: Assuming -->

**Signature:** `Assuming(expr, real(x), ...)`. **Category:** function.

Scope finite-real/sign/integer facts and retain unresolved requirements. One expression and 1–32 contextual declarations; retained unknown facts are limited to 128.

**Backing:** Lemma controls evaluation and retained requirements; SymPy supplies predicates, Piecewise and assumption reasoning.

**Related errors:** `Invalid assumption declaration.`, `Contradictory assumptions.`, or `Assumption violated: {fact}.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
Assuming(Sqrt(x^2),positive(x)) # => x where x > 0
```

## `true`

<!-- catalog: true -->

**Signature:** `true`. **Category:** constant.

Boolean true, distinct from numeric 1. Boolean value, distinct from numeric 1.

**Backing:** Lemma controls evaluation and retained requirements; SymPy supplies predicates, Piecewise and assumption reasoning.

**Related errors:** `A Boolean value cannot be used as a mathematical operand.`; see [diagnostics](errors.md).

```lemma
true # => true
```

## `false`

<!-- catalog: false -->

**Signature:** `false`. **Category:** constant.

Boolean false, distinct from numeric 0. Boolean value, distinct from numeric 0.

**Backing:** Lemma controls evaluation and retained requirements; SymPy supplies predicates, Piecewise and assumption reasoning.

**Related errors:** `A Boolean value cannot be used as a mathematical operand.`; see [diagnostics](errors.md).

```lemma
false # => false
```

## `not`

<!-- catalog: not -->

**Signature:** `not condition`. **Category:** keyword.

Boolean negation; unresolved predicates remain explicit. Boolean operand only; unknown predicates stay symbolic.

**Backing:** Lemma controls evaluation and retained requirements; SymPy supplies predicates, Piecewise and assumption reasoning.

**Related errors:** `A Boolean condition is required.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
not true # => false
```

## `and`

<!-- catalog: and -->

**Signature:** `a and b`. **Category:** keyword.

Short-circuit conjunction with three-valued logic. Boolean operands; left-to-right short circuit on false.

**Backing:** Lemma controls evaluation and retained requirements; SymPy supplies predicates, Piecewise and assumption reasoning.

**Related errors:** `A Boolean condition is required.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
true and false # => false
```

## `or`

<!-- catalog: or -->

**Signature:** `a or b`. **Category:** keyword.

Short-circuit disjunction with three-valued logic. Boolean operands; left-to-right short circuit on true.

**Backing:** Lemma controls evaluation and retained requirements; SymPy supplies predicates, Piecewise and assumption reasoning.

**Related errors:** `A Boolean condition is required.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
true or false # => true
```

## `real`

<!-- catalog: real -->

**Signature:** `real(x)`. **Category:** declaration.

Contextual real declaration inside Assuming(...); this is not a global builtin function. Contextual declaration only: finite real, with one bare name.

**Backing:** Lemma controls evaluation and retained requirements; SymPy supplies predicates, Piecewise and assumption reasoning.

**Related errors:** `Invalid assumption declaration.`, `Contradictory assumptions.`, or `Assumption violated: {fact}.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
Assuming(Sqrt(x^2),real(x)) # => Abs(x) where real(x)
```

## `positive`

<!-- catalog: positive -->

**Signature:** `positive(x)`. **Category:** declaration.

Contextual positive declaration inside Assuming(...); this is not a global builtin function. Contextual declaration only: strictly positive finite real, with one bare name.

**Backing:** Lemma controls evaluation and retained requirements; SymPy supplies predicates, Piecewise and assumption reasoning.

**Related errors:** `Invalid assumption declaration.`, `Contradictory assumptions.`, or `Assumption violated: {fact}.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
Assuming(Sqrt(x^2),positive(x)) # => x where x > 0
```

## `negative`

<!-- catalog: negative -->

**Signature:** `negative(x)`. **Category:** declaration.

Contextual negative declaration inside Assuming(...); this is not a global builtin function. Contextual declaration only: strictly negative finite real, with one bare name.

**Backing:** Lemma controls evaluation and retained requirements; SymPy supplies predicates, Piecewise and assumption reasoning.

**Related errors:** `Invalid assumption declaration.`, `Contradictory assumptions.`, or `Assumption violated: {fact}.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
Assuming(Sqrt(x^2),negative(x)) # => -x where x < 0
```

## `integer`

<!-- catalog: integer -->

**Signature:** `integer(x)`. **Category:** declaration.

Contextual integer declaration inside Assuming(...); this is not a global builtin function. Contextual declaration only: exact integer, with one bare name.

**Backing:** Lemma controls evaluation and retained requirements; SymPy supplies predicates, Piecewise and assumption reasoning.

**Related errors:** `Invalid assumption declaration.`, `Contradictory assumptions.`, or `Assumption violated: {fact}.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
Assuming(Sqrt(x^2),integer(x)) # => Abs(x) where integer(x)
```
