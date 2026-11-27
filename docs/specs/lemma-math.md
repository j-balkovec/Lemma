# Lemma Math: language spec v0 (draft)

> This is the original v0 spec. The current language is specified in [kernel/specs/v0.2.md](../../kernel/specs/v0.2.md) and [kernel/specs/v0.3.md](../../kernel/specs/v0.3.md), which extend it.

Lemma Math is a small language for writing math the way you would on a whiteboard. It is a **front end for SymPy**, not a new computer algebra system. Design goal: if a math student types it without reading docs, it should mostly just work.

## Design rules

1. Whiteboard notation over function-call notation. `f'(x)` beats `diff(f(x), x)`.
2. Implicit multiplication where unambiguous: `2x`, `x sin(x)`, `2(x+1)`.
3. One statement per line. A line is either a definition or an expression to evaluate.
4. Every result renders as typeset math.
5. When ambiguous, error with a suggestion instead of guessing silently.

## Input is plain ASCII

Everything in Lemma Math is typeable on a normal keyboard. **No feature ever requires a special character**, and error messages never suggest one. Pretty symbols are the job of the rendered output, not the source. See ADR 0002.

- Identifiers: single letters (`x`, `y`, `t`) and multi-letter names (`alpha`, `velocity`).
- Symbols by name: Greek letters (`alpha`, `beta`, `theta`, `pi`), `inf`, `sqrt`. Rendered output shows them as α, β, θ, π, ∞, √.
- Numbers: `3`, `3.14`, `1e-3`. Exact by default (`1/3` stays `1/3`).
- Comments: `# like this`
- Pasted Unicode (`π`, `θ`, `∞`, `√`) is tolerated and normalized to the ASCII name. It is a convenience for pasting, not a way of writing Lemma Math.

## LaTeX: output always, input as a small alias set

LaTeX is how results are **displayed** (SymPy's LaTeX printer). Lemma Math does **not** parse general LaTeX: LaTeX describes how math looks, not what it means (`f(x)` could be a call or `f` times `x`, `\frac{dy}{dx}` could be a derivative or a fraction, `e` could be Euler's number or a variable).

For muscle memory and pasting from notes, a fixed set of LaTeX spellings is accepted as aliases for Lemma syntax (planned, not in v0):

| LaTeX alias | Lemma equivalent |
|---|---|
| `\alpha`, `\pi`, `\theta`, ... (Greek letters) | `alpha`, `pi`, `theta` |
| `\infty` | `inf` |
| `\sin \cos \tan \exp \ln \log` | `sin cos tan exp ln log` |
| `\sqrt{x}` | `sqrt(x)` |
| `\frac{a}{b}` | `(a)/(b)` |
| `\cdot`, `\times` | `*` |
| `\left(` `\right)` | `(` `)` |
| `{ ... }` after `^` or `_` | grouping, so `x^{10}` = `x^(10)` |

Any other backslash command is an error that names the Lemma equivalent if one exists (`\int` -> "use `integrate ... dx`"). The alias set only grows by updating this table.


## Statements

### Definitions

```lemma
a = 3
f(x) = x^2 + a x
g(x, y) = x y^2
```

Redefining a name later in the document shadows it for the lines below.

### Evaluation

Any line that is not a definition is evaluated and its result displayed.

```lemma
f(2)          # 4 + 2a, which with a = 3 is 10
f(x)          # x^2 + 3x
```

## v0 operations

| You type | Meaning | SymPy |
|---|---|---|
| `f'(x)`, `f''(x)` | Derivative of a defined function | `diff` |
| `d/dx x^3` | Derivative of an expression | `diff(expr, x)` |
| `d/dx f(x)` | Same, with defined function | `diff` |
| `integrate x^2 dx` | Indefinite integral | `integrate(expr, x)` |
| `integrate x^2 dx from 0 to 1` | Definite integral | `integrate(expr, (x, 0, 1))` |
| `lim x->0 sin(x)/x` | Limit | `limit` |
| `solve x^2 - 4 = 0 for x` | Solve equation | `solve` |
| `simplify expr` | Simplify | `simplify` |
| `expand expr`, `factor expr` | Expand / factor | `expand`, `factor` |
| `approx expr` or `N(expr)` | Numeric value | `evalf` |
| `sum k^2, k = 1..n` | Summation | `summation` |

Built-in functions: `sin cos tan exp ln log sqrt abs` plus their inverses (`asin` etc.).
Constants: `pi`, `e`, `i`, `inf`.

## Grammar sketch

```
line        := definition | expression | command | comment
definition  := name "=" expr | name "(" params ")" "=" expr
command     := "integrate" expr "d" name ["from" expr "to" expr]
             | "solve" equation ["for" name]
             | "lim" name "->" expr expr
             | ("simplify" | "expand" | "factor") expr
             | "sum" expr "," name "=" expr ".." expr
expr        := standard precedence: + - < * / implicit-mul < unary - < ^ (right assoc) < postfix '
```

Implementation: hand-written Pratt parser in Python. No parser-generator dependency for v0.

## Open questions

- Should there be a "convert LaTeX to Lemma" tool (LaTeX alias set + best-effort translation, shown for confirmation)? Proposal: yes, later; LaTeX is never evaluated implicitly.
- Is `e` always Euler's number, or can it be a variable? (Proposal: constant unless redefined, with a warning.)
- Does `f'` without arguments mean the derivative function? (Proposal: yes, `g = f'` defines `g`.)
- Implicit multiplication of multi-letter names: is `xy` one name or `x*y`? (Proposal: one name; write `x y` for the product. Error if `xy` is undefined but `x` and `y` are, suggesting `x y`.)
- Display: show only the result, or `input = result`? (Proposal: `input = result`, toggleable.)
