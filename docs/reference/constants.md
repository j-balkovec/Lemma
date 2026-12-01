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

## `Infinity`

<!-- catalog: Infinity -->

**Signature:** `Infinity`. **Category:** constant.

Positive real infinity, reserved; `-Infinity` is negative infinity. Use it as
an integral or sum bound or a limit point. `oo` is not a Lemma spelling, and
undefined arithmetic such as `Infinity - Infinity` is an error. Results print
`Infinity` and typeset as `\infty`.

**Backing:** SymPy exact constants.

**Related errors:** `{name!r} is reserved.` or `The expression is undefined.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
Integrate(Exp(-2*x), x, 0, Infinity) # => 1/2
```

## `inf`

<!-- catalog: inf -->

**Signature:** `inf`. **Category:** constant.

Compatibility input spelling of `Infinity`, kept from v0.4; results print
`Infinity`. The pasted symbol `∞` also means `Infinity`.

**Backing:** SymPy exact constants.

**Related errors:** `{name!r} is reserved.`; see [diagnostics](errors.md) for causes and repairs.

```lemma
inf # => Infinity
```
