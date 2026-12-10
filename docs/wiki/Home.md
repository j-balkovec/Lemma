# Lemma

Lemma is an exact-calculation language for mathematical work in a plain-text
editor. Write a `.lemma` file, work from top to bottom, and see results beside
your source in VS Code. Numbers are exact by default; approximation is explicit.

```text
1/3 + 1/2                  # 5/6
f(x) = x^2 + 3*x
Diff(f(x), x)              # 2*x + 3
Solve x^2 = 4 for x        # x = -2, x = 2
```

## Start here

1. [Install and run Lemma in VS Code](https://github.com/j-balkovec/Lemma/blob/main/docs/guides/vscode.md).
2. [Learn the language with examples](https://github.com/j-balkovec/Lemma/blob/main/docs/guides/language.md).
3. [Explore calculus workflows](https://github.com/j-balkovec/Lemma/blob/main/docs/guides/calculus.md) and [requirements and case splits](https://github.com/j-balkovec/Lemma/blob/main/docs/guides/requirements.md).

## Language reference

| Looking for | Reference |
| --- | --- |
| Names, scope, operators and precedence | [Syntax](https://github.com/j-balkovec/Lemma/blob/main/docs/reference/syntax.md) |
| Trigonometry, logarithms and scalar functions | [Scalar functions](https://github.com/j-balkovec/Lemma/blob/main/docs/reference/scalar-functions.md) |
| Simplification, substitution and solving | [Algebra](https://github.com/j-balkovec/Lemma/blob/main/docs/reference/algebra.md) |
| Derivatives, integrals, limits, sums and ODEs | [Calculus](https://github.com/j-balkovec/Lemma/blob/main/docs/reference/calculus.md) |
| Lists, vectors, matrices and linear algebra | [Structures](https://github.com/j-balkovec/Lemma/blob/main/docs/reference/structures.md) |
| Units, dimensional arithmetic and conversion | [Exact mechanical quantities](https://github.com/j-balkovec/Lemma/blob/main/docs/reference/quantities.md) |
| Conditions, piecewise expressions and assumptions | [Logic and domains](https://github.com/j-balkovec/Lemma/blob/main/docs/reference/logic-domains.md) |
| Constants and error messages | [Constants](https://github.com/j-balkovec/Lemma/blob/main/docs/reference/constants.md) · [Diagnostics](https://github.com/j-balkovec/Lemma/blob/main/docs/reference/errors.md) |

The reference describes language **v0.17**, which is distinct from the VS Code
extension version. Each reference example shows its expected result. The
[documentation index](https://github.com/j-balkovec/Lemma/blob/main/docs/README.md)
links to specifications, migration guides and the roadmap.

## What Lemma does—and does not do

Lemma combines whiteboard-style notation, exact symbolic calculation, scoped
assumptions, structured linear algebra and bounded mechanical quantities. It reports unsupported cases and
retains requirements where supported; it does not promise a closed form for
every problem. Plotting, notebooks, arbitrary Python execution and formal proof
checking are outside its current scope. See the
[vision](https://github.com/j-balkovec/Lemma/blob/main/docs/vision.md).
