# SymPy structured backend research

Date: 2026-11-27. Research only; language choices remain with the lead.

## Finding and recommendation

Own immutable vector/matrix values, shape checks, broadcasting, and indexing in
Lemma. Store scalar leaves and dimensions explicitly; lower validated linear
algebra to `ImmutableMatrix`, then lift scalar entries back. Map scalar CAS
operations over leaves. This preserves rank-1 vectors without inheriting a
backend's row/column, flattening, substitution, or error conventions.

## Comparison

| Backend | Useful capability | Friction for Lemma | Recommended role |
| --- | --- | --- | --- |
| `ImmutableMatrix` | Immutable exact/symbolic rank-2 algebra; `Basic`/`MatrixExpr` integration; solves and transpose | A vector is `(n,1)` or `(1,n)`; indexing can flatten; no scalar addition broadcast | Transient linear-algebra backend |
| `Array` / `ImmutableDenseNDimArray` | Genuine rank-1 and higher-rank shapes; immutable; scalar differentiation and `applyfunc` | No direct array multiplication; no scalar addition; general `integrate(array,x)` fails in the installed version | Optional future tensor backend, unnecessary now |
| `MatrixSymbol` | Abstract matrix dimensions; lazy algebra and matrix derivatives | Symbolic dimensions complicate shape diagnostics; matrix derivatives can be rank 4; concrete simultaneous substitution has traps | Defer until abstract matrix declarations are specified |

Immutable matrices' integration with expression infrastructure is documented in
[Immutable Matrices](https://docs.sympy.org/latest/modules/matrices/immutablematrices.html).
`Array` aliases the immutable dense implementation; array derivative axis order is
defined in [N-dim array](https://docs.sympy.org/latest/modules/tensor/array.html).
Abstract matrices and higher-rank derivatives are documented in
[Matrix Expressions](https://docs.sympy.org/latest/modules/matrices/expressions.html).

## Verified local behavior

Python **3.12.13**, SymPy **1.14.0**, existing kernel uv environment. Two temporary
scripts, `/tmp/lemma_structured_sympy_probe.py` and
`/tmp/lemma_structured_sympy_probe2.py`, were executed with
`/opt/homebrew/bin/uv run python`; no dependency changes.

For a concrete symbolic `2x2` immutable matrix:

```python
M = ImmutableMatrix([[x + y, x * y], [sin(x) ** 2 + cos(x) ** 2, 1]])
diff(M, x)  # [[1,y],[0,0]], immutable
M.subs({x: y, y: 1}, simultaneous=True)  # entries y+1, y, ..., 1
simplify(M)  # simplifies trig entry to 1
integrate(M, x)  # integrates each entry
```

`Array` scalar differentiation, simplification, and simultaneous scalar
substitution also retain shape. `integrate(Array(...),x)` raises `AttributeError`;
`array.applyfunc(lambda e: integrate(e,x))` works. Explicit leaf mapping keeps
calculus consistent across Lemma value kinds. A matrix containing
`Integral(x,(x,0,1))` retains that bound variable under scalar simultaneous subs.

**Never implement structured function arguments by replacing scalar Symbols with
backend arrays/matrices.** Probes show:

- `sin(x).xreplace({x:ImmutableMatrix([2,3])})` remains `sin(Matrix(...))`, not an
  elementwise sine.
- Replacing scalar `x` by that matrix inside a matrix produces matrix-valued
  entries and formal scalar-plus-matrix expressions.
- Replacing `x` by an `Array` in `x*y` can emit deprecated non-expression warnings
  and raise `AttributeError`; within arrays it can change apparent contents.
- Simultaneously replacing concrete matrices into a `MatrixSymbol` product raised
  `NotImplementedError: noncommutative scalars in MatMul are not supported`.

Use AST/value-level argument evaluation for structured user functions, retaining
eager captured bindings; use the existing hygienic scalar substitution only on
scalar leaves. `xreplace` is structural replacement, while mathematical
substitution has distinct semantics; see
[Core substitution APIs](https://docs.sympy.org/latest/modules/core.html).

## Products, transpose, and solves

`ImmutableMatrix([1,I]).dot(ImmutableMatrix([2,I]))` is **1**, while explicit
`hermitian=True, conjugate_convention="left"` returns **3**. Default dot is
bilinear. `.T` leaves `I` unchanged; `.H` conjugates it. Lemma must specify these
choices and expose them consistently rather than infer them from real examples.
See [matrix operations](https://docs.sympy.org/latest/modules/matrices/matrices.html).

`LUsolve` returns exact immutable results. Both consistent and inconsistent
singular square systems raise `NonInvertibleMatrixError`. An overdetermined
consistent system can succeed; an underdetermined system raises
`NotImplementedError`. Restrict the initial language operation to an explicitly
specified square, uniquely solvable system and check shape first. Do not rely on
backend exception text for user errors. SymPy's broader solver choices are
described in [Solve a Matrix Equation Algebraically](https://docs.sympy.org/latest/guides/solving/solve-matrix-equation.html).

Symbolic singularity needs a policy: `diag(x,1).LUsolve([1,1])` gives `[1/x,1]`
with determinant `is_zero is None`; substituting `x=0` gives `zoo`. No implicit
assumption or unconditional invertibility claim is justified. Either reject
undecidable nonsingularity conservatively now or document conditional solutions
explicitly; acceptance tests should cover this boundary.

## Tiny performance probes

Warm minimum of three repeats, each 20 operations; indicative microseconds per
operation, no cold-start or scalability claim:

| Probe | us/op |
| --- | ---: |
| construct numeric `3x3` | 12.9 |
| multiply numeric `3x3` | 41.1 |
| exact solve numeric `3x3` | 176.8 |
| differentiate symbolic `2x2` | 80.1 |
| simultaneous substitute symbolic `2x2` | 495.9 |
| simplify symbolic `2x2` | 3933.9 |

Small exact workloads fit the existing interactive scale, but simplification and
expression growth dominate. Avoid unconditional simplification after every
structured operation; retain the S3 checks and add focused acceptance cases.
