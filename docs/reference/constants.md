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

Euler's number, the exact base of the natural logarithm, is reserved and prints
as `e`. This is not the Euler–Mascheroni constant.

**Backing:** SymPy exact constants.

**Related errors:** `{name!r} is reserved.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
e # => e
```

## `i`

<!-- catalog: i -->

**Signature:** `i`. **Category:** constant.

Imaginary unit. Exact imaginary unit, reserved; output uses `i`.

**Backing:** SymPy exact constants.

**Related errors:** `{name!r} is reserved.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
i # => i
```

## `infinity`

<!-- catalog: infinity -->

**Signature:** `infinity`. **Category:** constant.

Positive real infinity, reserved; `-infinity` is negative infinity. Use it as
an integral or sum bound or a limit point. The pasted symbol `∞` means
`infinity`; `Infinity`, `inf` and `oo` are "did you mean infinity" errors
(v0.12). Undefined arithmetic such as `infinity - infinity` is an error.
Results print `infinity` and typeset as `\infty`.

**Backing:** SymPy exact constants.

**Related errors:** `{name!r} is reserved.` or `The expression is undefined.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
Integrate(Exp(-2*x), x, 0, infinity) # => 1/2
∞ # => infinity
```
