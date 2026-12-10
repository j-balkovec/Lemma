# Exact mechanical quantities

Quantities carry an exact rational SI magnitude and length, mass and time
dimensions. They are distinct from ordinary scalars; unsupported operations
report errors instead of discarding units. The first slice does not support
conditional quantities, uncertainty, affine temperatures, arrays, comparisons,
calculus or quantities passed to user functions. See [v0.17](../specs/v0.17.md).

Unit spellings are contextual within `Quantity` and `InUnit`; the ordinary
names `meter`, `m`, `s` and `g` remain available outside those forms.
Supported unit words are `one`, `meter`, `kilometer`, `centimeter`, `kilogram`,
`gram`, `second`, `minute` and `hour`. Products, quotients and bounded literal
integer powers form compound units. Results display in canonical SI units.

Each block is an independent session; comments pin exact text results.

## `Quantity`

<!-- catalog: Quantity -->

**Signature:** `Quantity(value, unit)`. **Category:** function.

Construct a quantity from an unconditional exact rational magnitude and a
contextual unit expression. Compatible quantities can be added or subtracted;
products and quotients combine dimensions. Scalar multiplication and division,
unary minus and bounded integer powers are supported. Dimensionless results
become ordinary scalars.

**Backing:** Lemma-owned dimensions and exact SymPy rational arithmetic.

**Related errors:** incompatible dimensions, invalid units, unsupported values,
division by zero or resource limits; see [diagnostics](errors.md).

```lemma
Quantity(2,kilometer)+Quantity(500,meter) # => Quantity(2500, meter)
Quantity(10,meter)/Quantity(2,second) # => Quantity(5, meter*second^(-1))
Quantity(2,meter)/Quantity(4,meter) # => 1/2
```

## `InUnit`

<!-- catalog: InUnit -->

**Signature:** `InUnit(quantity, unit)`. **Category:** function.

Explicitly return an exact scalar magnitude in a compatible target unit. This
operation deliberately removes the unit wrapper; an incompatible dimension is
an error. A dimensionless scalar can be converted only to a dimensionless unit.

**Backing:** Lemma-owned dimensions and exact rational conversion factors.

**Related errors:** incompatible dimensions or invalid unit syntax; see
[diagnostics](errors.md).

```lemma
InUnit(Quantity(1500,meter),kilometer) # => 3/2
InUnit(Quantity(1,hour),minute) # => 60
```
