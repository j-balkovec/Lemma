# Constants

SymPy exact constants. Reserved-name definitions produce a located error; see [diagnostics](errors.md).

Each `lemma` block is independent; the comment after `=>` is the exact text result.

## `pi`

<!-- catalog: pi -->

**Signature:** `pi`. **Category:** constant.

Exact circle constant. Exact mathematical constant, reserved.

**Backing:** SymPy exact constants.

**Related errors:** `{name!r} is reserved.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
pi # => pi
```

## `e`

<!-- catalog: e -->

**Signature:** `e`. **Category:** constant.

Euler's number, the exact base of the natural logarithm, is reserved; output
uses `E`. This is not the Euler–Mascheroni constant.

**Backing:** SymPy exact constants.

**Related errors:** `{name!r} is reserved.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
e # => e
```

## `i`

<!-- catalog: i -->

**Signature:** `i`. **Category:** constant.

Imaginary unit. Exact imaginary unit, reserved; output uses I.

**Backing:** SymPy exact constants.

**Related errors:** `{name!r} is reserved.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
i # => i
```

## `inf`

<!-- catalog: inf -->

**Signature:** `inf`. **Category:** constant.

Positive infinity. Positive infinity, reserved; output uses oo.

**Backing:** SymPy exact constants.

**Related errors:** `{name!r} is reserved.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
inf # => inf
```
