---
name: lemma
description: Write, read, debug and check Lemma (.lemma) programs, the exact-calculation language in this repository. Use when asked to compute something "in Lemma", to write or fix a .lemma file, to translate a formula (calculus, linear algebra, ML losses, units) into Lemma, or to explain what Lemma can and cannot do yet.
---

# Writing Lemma

Lemma (language v0.17) is an exact, whiteboard-style calculation language backed
by SymPy. A `.lemma` file runs top to bottom in a fresh session, one statement
per line. Results are exact (`1/3`, `Ln(2)`, `pi`) until you ask for `Approx`.
Errors are values with a line, column and suggested repair; later lines still run.

This skill covers **using** the language. Changing it is a different job: the
language belongs to the language agent and the owner, and needs a versioned spec
first (see `docs/AGENTS.md`). If a calculation needs a missing feature, say so
and point to `docs/plans/ml-losses.md` or the backlog; do not invent syntax.

## Always check your program

Never hand over Lemma code you have not run. From `kernel/`:

```bash
uv run python ../.claude/skills/lemma/scripts/run_lemma.py path/to/program.lemma
```

or pipe lines with `-` as the path. Every value line prints `=> result`; errors
print `!!` with the message and hint, and the exit status is 1. Fix every `!!`
unless the error is the point of the example. Owner scratch files under
`kernel/examples/` are read-only for agents: write new programs under
`docs/examples/` (and add a test in `kernel/tests/` if they are documentation).

## The ten rules that matter most

1. **`=` defines, `==` compares.** `a = 3`, `f(x) = x^2`; `Solve(x^2 == 4, x)`,
   `Piecewise(1, x > 0, 0)`. Only the `Solve ... for` / `DSolve ... for`
   statement forms accept `=` inside equations.
2. **Built-ins are Capitalized**: `Sin`, `Ln`, `Exp`, `Sqrt`, `Diff`, `Vector`.
   Lowercase names (`sin`, `exp`, `sigma`) are free for your own definitions.
3. **Reserved names**: `pi e i infinity true false not and or for from to where
   real positive negative integer` plus every built-in. **Never use `i` as an
   index** — it is the imaginary unit. Use `k`, `n`, `j`.
4. **Calls touch their parenthesis**: `f(x)` calls; `f (x)` multiplies.
5. **`xy` is one name**, not `x*y`. Implicit products are fine for `2x` and
   `(x+1)(x-1)`; write `*` whenever it could be ambiguous.
6. **`Ln` is the natural log.** `Log(x, b)` always needs a base; `Log(x)` errors.
7. **Decimals are exact rationals**: `0.1` is `1/10`. Numbers appear only via
   `Approx(expr)` (15 digits) or `Approx(expr, digits)` (2–100 digits, literal
   expressions only — no bindings).
8. **Definitions capture eagerly.** `f(x) = a*x` uses the `a` bound *at that
   line*; redefining `a` later does not change `f`. Reassignment shadows.
9. **Several variables are a list**: `Gradient(f, [x, y])`, `Solve(..., [x, y])`.
10. **Symbols are complex by default.** `Sqrt(x^2)` stays `Sqrt(x^2)`; use
    `Assuming(expr, real(x))` / `positive(x)` for facts, and expect results
    with `where ...` requirements rather than silently dropped conditions.

Comments start with `#`. Operators: `^` power (right assoc.; `-2^2` is `-4`),
`* /` scalar, `@` matrix product, `.+ .- .* ./ .^` entrywise. `**` is an error.
Comparisons do not chain. Indexing is one-based: `v[1]`, `M[2, 1]`, `M[2]` (row).

## What you can compute today

| Area | Built-ins and forms |
| --- | --- |
| Scalars | `Sin Cos Tan Asin Acos Atan Exp Ln Log(x,b) Sqrt Abs Conjugate`; constants `pi e i infinity` |
| Algebra | `Simplify Expand Factor`, `At(expr, x=1, y=2)` (simultaneous substitution), `Approx` |
| Solving | `Solve(eq, x)`, systems `Solve(e1, e2, [x, y])`, filters `[real(x), positive(y)]`; result sets index as `S[1]`; `RootBracket(poly, x, lo, hi, steps)` |
| Calculus | `Diff(f, x)`, `Diff(f, x, 2)`, `Diff(f, x, y)`, `f'(x)`, `Integrate(f, x)` / `(f, x, a, b)`, `Limit(f, x, p)`, `Sum(f, k, a, b)`, `Gradient Hessian Jacobian`, `DSolve` (linear ODEs) |
| Statements | `d/dx x^3`, `Integrate x^2 dx`, `Integrate x dx from 0 to 1`, `Limit x->0 Sin(x)/x`, `Sum k^2, k=1..n`, `Solve x^2 = 4 for x`, `DSolve y'' + y = 0 for y(t)` |
| Structures | `[1,2]` lists (no arithmetic), `Vector([..])`, `Matrix([[..],[..]])`, `Dot Transpose Det Trace Inverse Rank NullSpace ColumnSpace Eigenvalues Eigenvectors Adjugate LinSolve AsRow AsColumn Row Column` |
| Reductions | `Total Mean Length Shape Map(f, v) Trapz(xs, ys)` |
| Logic | `Piecewise(v1, c1, ..., fallback)`, `Assuming(expr, real(x), ...)`, `and or not`, `true false` |
| Units | `Quantity(2, kilometer)`, `InUnit(q, minute)`; length, mass, time only |

Scalar functions (`Ln`, `Exp`, `Sin`, ...) map entrywise over numeric vectors and
matrices: `Ln(Vector([1, e]))` is `Vector([0, 1])`. `Map(f, v)` applies a unary
user function. `1 .- v` broadcasts a scalar; plain `+`/`-` work for equal shapes.

## Idioms

```lemma
f(x, y) = x^3 - 3*x*y + y^3
crit = Solve(Diff(f(x, y), x) == 0, Diff(f(x, y), y) == 0, [real(x), real(y)])
At(Hessian(f(x, y), [x, y]), crit[2])     # Hessian at a solved point

r = Solve(x^2 == 2, x)                    # solution set; nothing is bound implicitly
Approx(r[2])                              # 1.4142135623730951

y = DSolve(y' == k*y, y(t))               # binds a function with constant C1
At(y(t), C1=3)

I = Integrate(Exp(-a*x), x, 0, infinity)  # 1/a where a > 0 (diverges for a <= 0)
At(I, a=2)                                # requirement discharged: 1/2
```

### Data and machine-learning losses

Represent a data set as `Vector`s and write the loss with entrywise operators,
then reduce with `Mean` or `Total`. See `docs/examples/losses.lemma` (tested).

```lemma
t = Vector([1, 0, 1, 1])                       # labels
q = Vector([9/10, 1/5, 7/10, 3/5])             # predicted probabilities
bce = Mean(-(t .* Ln(q) + (1 .- t) .* Ln(1 .- q)))
Approx(bce)                                    # 0.2990011586691898

xs = Vector([0, 1, 2])
ys = Vector([0, 1, 1])
loss(w, b) = Mean(Ln(1 .+ Exp(w .* xs .+ b)) .- ys .* (w .* xs .+ b))
At(Gradient(loss(w, b), [w, b]), w=0, b=0)     # Vector([-1/2, -1/6])
```

Write reusable loss functions with dotted operators so they accept scalars
*and* vectors: `bv(y, p) = -(y .* Ln(p) + (1 .- y) .* Ln(1 .- p))` gives
`bv(1, 9/10)` and `Mean(bv(t, q))`. A function written with plain `*` rejects
vector arguments, and `Map` only takes unary functions.

Softmax cross-entropy for class `c`: `Ln(Total(Exp(z))) - z[c]`. KL divergence:
`Total(P .* Ln(P ./ Q))`. Entropy in bits: `-Total(P .* Log(P, 2))`.
MSE: `Mean((y .- yhat) .^ 2)`.

## Known gaps — work around, don't fake

| You want | What happens | Workaround |
| --- | --- | --- |
| `Sum(y[k], k, 1, n)` over data | Error: index must be a concrete integer | Entrywise ops + `Total`/`Mean` |
| `y_i`, `p_i` as subscripts | They are just names `y_i`, `p_i` (no indexing) | Use vectors |
| `Diff(bce(y, sigma(z)), z)` via user functions | Error: conditional values (requirement `1 + Exp(-z) != 0`); drafted for v0.18 | Differentiate the logit form `Ln(1 + Exp(z)) - y*z`, or inline the expression |
| `h(x) = bce(1, sigma(x))` | Error: guarded function bodies are rejected; drafted for v0.18 | Define `h` from the inline expression |
| `bce(t, q)` with vectors, `f` written with `*` | Error: invalid arguments | Write `f` with `.*`, `.-`, `.+` |
| `Approx(name, 30)` | Error: explicit precision needs a literal expression | `Approx(name)` (15 digits) or inline the literal |
| `Max Min Sign Floor Tanh Sinh Clip Sort Median Variance` | Not defined | `Piecewise` for small cases; `Tanh(x)` = `(Exp(2x)-1)/(Exp(2x)+1)` |
| `M * M` | Error | `M @ M`, or `.*` entrywise |
| `[1,2] + 1` | Lists do not do arithmetic | `Vector([1,2]) .+ 1` |
| Calculus on `Piecewise` | Not supported | Work branch by branch |
| Plots, random numbers, files, loops, modules | Out of scope / not yet specified | — |

Exact results can be large; wrap in `Simplify` or `Approx` for presentation, and
remember structured values are capped at 100000 entries.

## Reading results

- `x = -2, x = 2` — a solution set; `{x = 1, y = 2}` — one point of a system.
- `1/a where a > 0 (diverges for a <= 0)` — a value with a requirement.
- `3 where a != 2/5; 2 where a == 2/5` — a case split; pick a branch with `At`.
- `Approx(0.5)` — an approximate number; anything else is exact.
- `λ₁ = 1, λ₂ = 2` — eigenvalues.

## Where to look

- Lookup: `docs/reference/` (`index.md`, `syntax.md`, one page per area, `errors.md`).
- Practical intro: `docs/guides/language.md`; requirements: `docs/guides/requirements.md`.
- Contracts: `docs/specs/v0.17.md` and earlier; later specs supersede earlier ones.
- Tested examples: `docs/examples/*.lemma`.
- Help catalog of every built-in: `kernel/lemma_tooling/catalog.json`.
