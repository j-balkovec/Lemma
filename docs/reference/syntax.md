# Syntax and precedence

A program consists of one statement per physical line. Blank lines and text
from `#` to the end of a line are ignored. Positions are one-based Unicode code
points; tabs count as one position. A syntax or evaluation error is reported for
that line; later lines are still evaluated. A definition commits only after its
right side has evaluated and rendered successfully.

Names follow `[A-Za-z_][A-Za-z_0-9]*` and are case-sensitive; subscript digits
are pasted spellings of ASCII digits, so `C₁` is the name `C1`. The lexer accepts
pasted `π`, `θ`, `∞`, and `√` as aliases for `pi`, `theta`, `infinity`, and `Sqrt`;
this is not general Unicode identifier or LaTeX input support. Decimal and
scientific numbers, such as `1.25`, `.5`, and `1e-3`, are parsed as exact
rationals. Use `Approx` for numeric output.

```lemma
0.5+1/3 # => 5/6
```

`a = expression` defines a value; `f(x,y) = expression` defines a function with
one or more distinct bare-name parameters. An expression alone is evaluated.
Under the [v0.12 rules](../decisions/0016-v012-syntax-rules.md), `=` only
introduces names (definitions and `At` bindings) while `==` states every
relation, including equations passed to `Solve(...)` and `DSolve(...)`; the
`Solve` and `DSolve` statements accept `=` as whiteboard sugar. Everything that
produces a value is a call, nothing binds implicitly, and several variables are
always written as a list `[x, y]`.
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

Constants `pi`, `e`, `i`, `infinity`, the words `for`, `from`, `to`, `true`,
`false`, `not`, `and`, `or` and `where`, the declaration words `real`,
`positive`, `negative` and `integer`, and the capitalized built-ins listed in the
reference are reserved. The lookalikes `Pi`, `PI`, `True`, `False`, `oo`,
`Infinity` and `inf` are "did you mean" errors; `E` and `I` are ordinary names.
Lowercase names such as `sin`, `exp` and `vector` are ordinary user names, but a
lowercase command word such as `integrate` followed by an operand is an error
rather than a product. `**` is an error; use `^`.

```lemma
exp(x)=x+1 # => exp(x) = x + 1
exp(2) # => 3
```
