# Syntax and precedence

A program consists of one statement per physical line. Blank lines and text
from `#` to the end of a line are ignored. Positions are one-based Unicode code
points; tabs count as one position. A syntax or evaluation error is reported for
that line; later lines are still evaluated. A definition commits only after its
right side has evaluated and rendered successfully.

Names follow `[A-Za-z_][A-Za-z_0-9]*` and are case-sensitive. The lexer accepts
pasted `π`, `θ`, `∞`, and `√` as aliases for `pi`, `theta`, `inf`, and `sqrt`;
this is not general Unicode identifier or LaTeX input support. Decimal and
scientific numbers, such as `1.25`, `.5`, and `1e-3`, are parsed as exact
rationals. Use `N` or `approx` for numeric output.

```lemma
0.5+1/3 # => 5/6
```

`a = expression` defines a value; `f(x,y) = expression` defines a function with
one or more distinct bare-name parameters. An expression alone is evaluated.
Reassigning a name shadows its previous binding; definitions evaluate eagerly,
and a function captures free bindings when defined. Function parameters and
calculus/substitution variables have local scope. Calls require the opening
parenthesis immediately after the name: `f(x)` calls, whereas `f (x)` is parsed
as multiplication. Bare unbound names become symbolic scalars; calling an
undefined function is an error. Function values can be aliased and unary user
functions differentiated with primes.

A multi-letter name is one identifier: `xy` is not automatically `x*y`. If an
undefined joined name can be split into two already-defined names, Lemma reports
an ambiguity and asks for an explicit product. Calls, definitions and local
parameters may shadow earlier names according to source order.

Implicit multiplication is allowed in forms such as `2x` and `(x+1)(x-1)`;
adjacent numbers and ambiguous implicit multiplication after division are
rejected. Use explicit parentheses for clarity. Lists require explicit
operators and are distinct from vectors and matrices.

```lemma
2x+3x # => 5*x
```

```lemma
a=2 # => a = 2
f(x)=a*x # => f(x) = 2*x
a=5 # => a = 5
f(3) # => 6
```

## Precedence

From strongest to weakest; operators at the same level associate left to right
unless stated otherwise.

| Level | Forms | Notes |
| --- | --- | --- |
| Postfix | calls, primes, indexing `[]` | Call parentheses touch the name; indices are one-based. |
| Power | `^`, `.^` | Right associative. |
| Unary | `-` | Less binding than exponentiation. |
| Product | `*`, `/`, `@`, `.*`, `./`, implicit multiplication | Implicit multiplication after unparenthesized division is rejected. |
| Sum | `+`, `-`, `.+`, `.-` | Dotted operators provide explicit elementwise broadcasting. |
| Comparisons | `==`, `!=`, `<`, `<=`, `>`, `>=` | Do not chain comparisons. |
| Logical | `not`, `and`, `or` | In descending order. |

```lemma
-2^2 # => -4
```

## Reserved spellings

Constants `pi`, `e`, `i`, `inf`; syntax words `for`, `from`, `to`, `integrate`,
`solve`, `lim`, `sum`, `simplify`, `expand`, `factor`, `approx`, `diff`, `limit`,
`at`, `true`, `false`, `not`, `and`, `or`, `piecewise`, `assuming`; structured
names `vector`, `matrix`, `dot`, `matmul`, `transpose`, `conjugate`, `asrow`,
`ascolumn`, `row`, `column`, `linsolve`, `total`, `mean`, `length`, `shape`,
`map`; and `N` cannot be defined. Scalar function names such as `sin` and `exp`
are not in this reserved-name check; see [scalar functions](scalar-functions.md)
for the consequences of defining them. A user definition of such a name replaces
the built-in lookup in that session, including for calls. `real`, `positive`, `negative`, and
`integer` are contextual declarations inside `assuming`, not globally reserved.

```lemma
exp(x)=x+1 # => exp(x) = x + 1
exp(2) # => 3
```
