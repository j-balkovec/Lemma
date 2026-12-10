# Calculus workflows

This guide walks through multivariable calculus, polynomial systems,
closed-form ODEs and improper integrals ([v0.11](../specs/v0.11.md)). Each
`lemma` block runs top to bottom in one fresh session; the comment after `=>`
is the exact text result. The complete program is
[`docs/examples/calculus.lemma`](../examples/calculus.lemma).

## Critical points and the Hessian

Define the function, take partial derivatives, and solve them together.
Variables are complex by default, so all four critical points appear, real ones
first. Declaring the variables real keeps only the real points.

```lemma
f(x, y) = x^3 - 3*x*y + y^3 # => f(x, y) = x^3 - 3*x*y + y^3
fx = Diff(f(x, y), x) # => fx = 3*x^2 - 3*y
fy = Diff(f(x, y), y) # => fy = -3*x + 3*y^2
Solve fx = 0, fy = 0 for [real(x), real(y)] # => {x = 0, y = 0}, {x = 1, y = 1}
H = Hessian(f(x, y), [x, y]) # => H = Matrix([[6*x, -3], [-3, 6*y]])
Det(At(H, x=0, y=0)) < 0 # => true
Eigenvalues(At(H, x=1, y=1)) # => λ₁ = 3, λ₂ = 9
```

The negative determinant makes `(0, 0)` a saddle; positive eigenvalues make
`(1, 1)` a local minimum. `Diff(f, x, 2)` and `Diff(f, x, y)` give higher and
mixed partials directly.

## Gradients and Jacobians

```lemma
Gradient(x^2*y, [x, y]) # => Vector([2*x*y, x^2])
F(x, y) = Vector([x^2*y, Sin(x*y)]) # => F(x, y) = Vector([x^2*y, Sin(x*y)])
Jacobian(F(x, y), [x, y]) # => Matrix([[2*x*y, x^2], [y*Cos(x*y), x*Cos(x*y)]])
```

## Differential equations

`DSolve` solves one linear ODE exactly and returns a function. Assign the result
to a name to use it later; the statement form does not bind it implicitly.
Initial conditions follow the equation; the Infoview shows the problem in
prime notation next to the solution.

```lemma
y = DSolve(y'' + 4*y == Sin(t), y(0) == 0, y'(0) == 1, y(t)) # => y(t) = Sin(t)/3 + Sin(2*t)/3
y'(0) # => 1
```

Symbolic parameters stay symbolic. Evaluating at a point with a denominator
records that the denominator must be nonzero, even when it cancels:

```lemma
g = DSolve(g' == k*g, g(t)) # => g(t) = C₁*Exp(k*t)
g(Ln(2)/k) # => 2*C₁ where k != 0
```

## Improper integrals

`infinity` is a bound like any other. When convergence depends on a parameter,
the result states the condition and what happens outside it:

```lemma
Integrate(Exp(-2*x), x, 0, infinity) # => 1/2
I = Integrate(Exp(-a*x), x, 0, infinity) # => I = 1/a where a > 0 (diverges for a <= 0)
At(I, a=2) # => 1/2
```

Results that split into several closed forms are case splits; select a branch
with `At`:

```lemma
C = Integrate(x^k, x) # => C = x^(k + 1)/(k + 1) where k != -1; Ln(x) where k == -1
At(C, k=-1) # => Ln(x)
```

## Limitations

- Systems must be polynomial or rational with rational coefficients and no
  parameters; results are returned only when certified complete.
- `DSolve` accepts one linear ODE with elementary closed-form solutions; there
  is no numerical ODE solving.
- Convergence conditions are stated for real parameters; a nonreal value such
  as `a = 1 + i` is rejected by the ordered comparison.
