# Machine-learning losses: dogfood findings and proposed packets

Status: **proposal**, 2026-12-15. Nothing here is implemented language syntax.
Each packet below needs an owner decision, a versioned specification with
acceptance examples, and implementation by the language agent
([operating manual](../AGENTS.md)). It feeds phases 9 and 10 of the
[language improvement program](language-improvements.md) and complements the
[statistics research](../research/statistics-and-data.md).

## What works today

Losses over small data sets are expressible with vectors, entrywise operators
and reductions, and stay exact until `Approx`. The tested program
[losses.lemma](../examples/losses.lemma) computes binary cross-entropy (BCE)
for one prediction and a batch, the logit form and its derivative
`sigma(z) - y`, an exact logistic-regression gradient, softmax cross-entropy,
KL divergence, entropy and mean squared error.

```lemma
t = Vector([1, 0, 1, 1]) # => t = Vector([1, 0, 1, 1])
q = Vector([9/10, 1/5, 7/10, 3/5]) # => q = Vector([9/10, 1/5, 7/10, 3/5])
Approx(Mean(-(t .* Ln(q) + (1 .- t) .* Ln(1 .- q)))) # => Approx(0.2990011586691898)
```

## What a user naturally writes, and what happens

The owner's first attempt was the whiteboard formula
`BCE = -1/N * Sum(y_i*Log(p_i, 10) + (1-y_i)*Log(1-p_i, 10), i, 1, N)`.
Probing that and related forms on v0.17 found:

| Attempt | Result | Cause |
| --- | --- | --- |
| `Sum(..., i, 1, N)` | `'i' is reserved.` | `i` is the imaginary unit. The diagnostic is correct but could suggest `k`. |
| `y_i`, `p_i` | Independent symbols | Subscripts are part of the name, not indexing. |
| `Sum(y[k], k, 1, 4)` | `Index must be a concrete exact integer; got k.` | Indexing a vector with a summation variable is unsupported. |
| `Diff(bce(y, sigma(z)), z)` | `This operation does not support conditional values yet.` | Calling `bce` on `sigma(z)` records `1 + Exp(-z) != 0`; `Diff` rejects guarded input, even under `Assuming(..., real(z))`. The same expression typed inline differentiates. |
| `h(x) = bce(1, sigma(x))` | `This operation does not support conditional values yet.` | A user definition whose body is guarded is rejected; included in v0.18 by the owner. |
| `bce(t, q)` with vectors | `Invalid arguments for bce.` | A function written with `*` is scalar-only; `Map` is unary. Writing it with `.*` works. |
| `Approx(batch_bce, 20)` | `Explicit precision requires a direct exact expression.` | v0.14 precision accepts only literal expressions. |
| `Max`, `Sign`, `Floor`, `Tanh` | `'Max' is not a defined function.` | Not built in; ReLU, hinge, Huber, clipping and tanh activations are unavailable or verbose. |

## Proposed packets, in suggested order

Each is a bounded slice; acceptance examples should use independent oracles
(rational arithmetic, `math`/mpmath at high precision), as in the existing
example tests.

1. **Differentiate guarded values whose requirements are open conditions.**
   Selected first by the owner and drafted as [v0.18](../specs/v0.18.md),
   together with function definitions whose bodies are guarded.
   Allow `Diff`, `Gradient`, `Hessian` and `Jacobian` on a value guarded only by
   `!=` (and strict `<`, `>`) requirements, returning the derivative guarded by
   the same requirements. This unblocks the chain rule through user functions
   (`bce(y, sigma(z))`). Spec questions: which requirement forms define open
   sets; whether `Assuming(real(z))` may discharge `1 + Exp(-z) != 0`.
   Acceptance: `Simplify(Diff(bce(y, sigma(z)), z))` equals `sigma(z) - y`
   under its guard.
2. **Summation over data indices.** Permit `v[k]` inside `Sum` when the bounds
   are concrete integers within `Length(v)`, by bounded expansion (reusing the
   100000-entry cap). Enables the whiteboard form
   `-1/N * Sum(t[k]*Ln(q[k]) + (1-t[k])*Ln(1-q[k]), k, 1, N)`. Spec questions:
   symbolic bounds (reject), out-of-range diagnostics, interaction with
   `Sum`'s closed-form path. Also add a "did you mean `k`?" suggestion when `i`
   is used as a summation or calculus variable.
3. **Piecewise-linear and hyperbolic scalar functions.** `Max`, `Min`, `Sign`,
   `Floor`, `Ceiling`, `Sinh`, `Cosh`, `Tanh`. The first five need real
   operands (like ordered comparisons) and a stated derivative policy at kinks;
   ADR 0006 conditions and the existing piecewise-calculus restriction apply.
   Acceptance: hinge `Mean(Max(0, 1 .- t .* s))`, ReLU via `Map(relu, v)`.
4. **Multi-argument `Map`.** `Map(f, a, b)` over equal-shape structures, so a
   scalar loss `bce(y, p)` applies to label and prediction vectors without
   rewriting it with dotted operators. Spec questions: broadcasting (propose
   none: equal shapes only) and arity errors.
5. **Explicit precision for bound exact values.** Extend v0.14 so
   `Approx(name, digits)` accepts a binding whose value is an unconditional,
   exact finite real expression, keeping v0.14's rejection of approximate or
   symbolic inputs.
6. **Descriptive statistics** (`Variance`, `Median`, quantiles, covariance) as
   already proposed, with ddof decisions, in the
   [statistics research](../research/statistics-and-data.md).

## Deliberately not proposed

- **Named loss built-ins** (`BCE`, `Softmax`, `LogSumExp`): users compose
  them from primitives in one readable line, and the numerical-stability reason
  for library versions does not apply to exact arithmetic. Revisit only with
  evidence from real programs.
- **Training loops, random initialization and floating-point tensors**: loops
  and randomness need their own specifications, and large tensors conflict
  with the exact-calculation focus in [ADR 0012](../decisions/0012-exact-calculation-only.md)
  and the performance budget in the [vision](../vision.md).
