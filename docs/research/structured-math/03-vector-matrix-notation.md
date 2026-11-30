# Vector and matrix notation research

Date: 2026-11-27. Research recommendations only; the lead owns final semantics.
Scope: small exact/symbolic structured computations with SymPy as the sole runtime
dependency. Existing prime notation already means function differentiation.

## Comparison

| System | Product notation | Vector model | Transpose / adjoint | Linear solve |
| --- | --- | --- | --- | --- |
| Julia | `A*B` matrix; `A.*B` elementwise; `dot(u,v)` conjugates the first argument | Rank-one vectors; transpose wraps a vector as a row | `transpose(A)` / `A'` or `adjoint(A)` | `A\b`; rectangular inputs invoke a different factorization strategy |
| NumPy | `A@B` matrix; `A*B` elementwise; `dot(u,v)` bilinear; `vdot(u,v)` Hermitian | Rank-one arrays; multiplication temporarily promotes vectors and drops the added axis | `.T` is nonconjugating; rank-one transpose does not change shape | `linalg.solve(A,b)` requires square, full-rank A |
| MATLAB | `A*B` matrix; `A.*B` elementwise; `dot(u,v)` is Hermitian | Row and column vectors are two-dimensional arrays | `A.'` nonconjugating / `A'` conjugating | `A\b`; rectangular inputs produce a least-squares solution |
| Wolfram | `A.B` contraction; `A*B` threads elementwise over lists; `u.v` bilinear | Flat lists are vectors, rectangular nested lists matrices | `Transpose` / `ConjugateTranspose` | `LinearSolve[A,b]`; underdetermined inputs may return one particular solution |

The disagreements are substantive: dot may mean bilinear contraction or Hermitian
inner product; rank-one transpose may preserve rank or introduce row orientation;
and “solve” may reject rectangular inputs or silently select least squares.

Sources: [Julia linear algebra](https://docs.julialang.org/en/v1/stdlib/LinearAlgebra/),
[NumPy matmul](https://numpy.org/doc/stable/reference/generated/numpy.matmul.html),
[NumPy dot](https://numpy.org/doc/stable/reference/generated/numpy.dot.html),
[NumPy vdot](https://numpy.org/doc/stable/reference/generated/numpy.vdot.html),
[NumPy transpose](https://numpy.org/doc/stable/reference/generated/numpy.transpose.html),
[NumPy solve](https://numpy.org/doc/stable/reference/generated/numpy.linalg.solve.html),
[MATLAB operations](https://www.mathworks.com/help/matlab/matlab_prog/array-vs-matrix-operations.html),
[MATLAB dot](https://www.mathworks.com/help/matlab/ref/dot.html),
[MATLAB mldivide](https://www.mathworks.com/help/matlab/ref/double.mldivide.html),
[Wolfram Dot](https://reference.wolfram.com/language/ref/Dot.html),
[Wolfram LinearSolve](https://reference.wolfram.com/language/ref/LinearSolve).

## Candidate syntax and semantic recommendation

Prefer named operations initially: `dot(u,v)`, `matmul(A,B)`, `transpose(A)`,
`conjugate(A)`, and `linsolve(A,b)`. A matrix-product infix such as `@` can be a
specified alias. Named forms avoid consuming prime notation or changing scalar
`*`, and keep source spans and diagnostics straightforward. Elementwise arithmetic
can use explicit dotted operators if chosen consistently by the lead.

Use immutable rank-one vectors `(n,)` and rank-two matrices `(m,n)`. Do not invent
a hidden column orientation for vectors: matrix/vector multiplication follows
explicit contraction rules, while genuine row/column matrices retain rank two.
Keep lists semantically distinct if arbitrary/ragged collections are supported.
Explicit constructors make this distinction clear:

```lemma
w = vector([w1,w2,w3])
x = vector([1,2,3])
prediction = dot(w,x)+b
X = matrix([[1,2,3],[4,5,6]])
predictions = matmul(X,w)+b
A = matrix([[2,1],[1,3]])
rhs = vector([1,2])
solution = linsolve(A,rhs)
residual = matmul(A,solution)-rhs
```

These spellings are proposals, not assertions about the existing implementation.
For multiplication, specify the complete rank table:

| Left shape | Right shape | Result shape / meaning |
| --- | --- | --- |
| `(m,n)` | `(n,p)` | `(m,p)` matrix product |
| `(m,n)` | `(n,)` | `(m,)` matrix-vector product |
| `(n,)` | `(n,p)` | `(p,)` vector-matrix product |
| `(n,)` | `(n,)` | scalar bilinear contraction |

Reject scalar arguments to `matmul`; scaling uses ordinary scalar multiplication.
Require equal vector lengths for `dot`, and do not flatten matrices implicitly.
Recommend bilinear `dot` to match polynomial/symbolic contraction and matrix
multiplication: `dot([i],[i])=-1`. Provide explicit `conjugate` so a Hermitian
inner product can be written without pretending every symbol is real. Document
the contrast and test it: `dot(conjugate([i]),[i])=1`. A later dedicated `inner`
can implement conjugation of the first argument if needed.

For rank-two inputs, transpose swaps axes without conjugation. For rank-one
inputs, recommend unchanged shape, alongside explicit `row(v)` / `column(v)`
constructors if orientation is needed. Never reuse `'`: it already differentiates
functions and is too easy to misread as both transpose and derivative.

For the first solve, require a nonempty square matrix and a vector or matrix RHS
with matching row count. Return the same RHS rank. Solve via a backend linear
solver, not an explicit inverse. Reject nonunique or inconsistent systems with
an explanatory diagnostic; defer least squares and parametric solutions to named
operations. Symbolically undetermined invertibility needs a declared policy:
either reject or return a generic symbolic solution with explicitly documented
denominator conditions. Do not claim a universal solution when a symbolic pivot
may vanish.

## Pitfalls and acceptance checks

- `A*A` is square matrix composition in some systems and elementwise multiplication
  in others. Whichever convention is chosen must also govern powers and division.
- `transpose([a,b])` does not produce a row matrix under a rank-one model; examples
  and shape diagnostics must expose this instead of silently coercing orientation.
- Conjugating unknown complex symbols changes derivative behavior. No implicit
  real-valued assumptions belong in the structured-value feature.
- Avoid NumPy's higher-rank `dot` behavior and flattening `vdot` for this milestone;
  rank-three tensors and generalized contraction need another specification.
- Test exact rational solutions, symbolic entries, complex dot/transpose, matrix
  RHS solves, non-square/singular/inconsistent systems, and dimension mismatches.
- Verify neuron and batch examples through `dot`/`matmul` and reductions, then
  substitute numeric parameters into matrix entries. Never compare display text
  as the representation of a matrix value.
