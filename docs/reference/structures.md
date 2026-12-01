# Structures

Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving. Wrong kinds, shapes, indices, or allocation limits produce located errors; see [diagnostics](errors.md).

Each `lemma` block is independent; the comment after `=>` is the exact text result.

Values are exact by default; lists, vectors and matrices have distinct semantics. Indices start at 1.

Lists may be nested or ragged but do not implicitly participate in numeric
array arithmetic. A vector has one axis; a matrix has two nonempty rectangular
axes. `+` and `-` use equal shapes or a scalar. `*` and `@` are algebraic
products; `*` of two vectors is rejected as ambiguous, whereas `Dot` or `@`
state the intended contraction. Dotted operators `.+`, `.-`, `.*`, `./`, and
`.^` operate entrywise. For two nonscalars they require equal ranks and permit
matching or singleton axes; they never insert an axis. Use `Asrow` or
`Ascolumn` for explicit orientation. Indexing accepts a concrete exact integer;
`A[Row,Column]` selects one matrix element. Index ranges are unsupported.

```lemma
Vector([1,2]) .* Vector([3,4]) # => Vector([3, 8])
```

## `Vector`

<!-- catalog: Vector -->

**Signature:** `Vector([scalar, ...])`. **Category:** function.

Construct a rank-one vector with exact scalar entries. Accepts a scalar list, including an empty list; allocation limit 100000 entries.

**Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.

**Related errors:** `Invalid arguments for Vector.` or a shape/index diagnostic; see [diagnostics](errors.md) for causes and repairs.

```lemma
Vector([1,2]) # => Vector([1, 2])
```

## `Matrix`

<!-- catalog: Matrix -->

**Signature:** `Matrix([[scalar, ...], ...])`. **Category:** function.

Construct a nonempty rectangular rank-two matrix. Rows must be nonempty, rectangular scalar lists; allocation limit 100000 entries.

**Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.

**Related errors:** `Invalid arguments for Matrix.` or a shape/index diagnostic; see [diagnostics](errors.md) for causes and repairs.

```lemma
Matrix([[1,2],[3,4]]) # => Matrix([[1, 2], [3, 4]])
```

## `Dot`

<!-- catalog: Dot -->

**Signature:** `Dot(a, b)`. **Category:** function.

Bilinear vector dot product; complex conjugation is explicit. Equal-length vectors; bilinear, with no implicit conjugation.

**Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.

**Related errors:** `Invalid arguments for Dot.` or a shape/index diagnostic; see [diagnostics](errors.md) for causes and repairs.

```lemma
Dot(Vector([1,2]),Vector([3,4])) # => 11
```

## `Matmul`

<!-- catalog: Matmul -->

**Signature:** `Matmul(a, b)`. **Category:** function.

Shape-checked matrix/vector contraction requires compatible shapes. Two vectors
produce the same bilinear scalar contraction as `Dot`.

**Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.

**Related errors:** `Invalid arguments for Matmul.` or a shape/index diagnostic; see [diagnostics](errors.md) for causes and repairs.

```lemma
Matmul(Matrix([[1,2],[3,4]]),Vector([1,2])) # => Vector([5, 11])
```

## `Transpose`

<!-- catalog: Transpose -->

**Signature:** `Transpose(value)`. **Category:** function.

Transpose without complex conjugation. Transpose changes matrix axes without conjugating entries.

**Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.

**Related errors:** `Invalid arguments for Transpose.` or a shape/index diagnostic; see [diagnostics](errors.md) for causes and repairs.

```lemma
Transpose(Matrix([[1,2],[3,4]])) # => Matrix([[1, 3], [2, 4]])
```

## `Det`

<!-- catalog: Det -->

**Signature:** `Det(A)`. **Category:** function.

Return the exact determinant of a nonempty square matrix. Symbolic entries are
supported; non-square matrices are rejected. Existing requirements on a
conditional matrix are retained.

**Backing:** SymPy determinant over Lemma's checked matrix values.

**Related errors:** `Invalid arguments for Det.`; see [diagnostics](errors.md).

```lemma
Det(Matrix([[1,2],[3,4]])) # => -2
```

## `Trace`

<!-- catalog: Trace -->

**Signature:** `Trace(A)`. **Category:** function.

Return the exact sum of the diagonal entries of a nonempty square matrix.
Symbolic entries are supported; non-square inputs are rejected. Existing
requirements on a conditional matrix are retained.

**Backing:** Lemma scalar addition over checked matrix values.

**Related errors:** `Invalid arguments for Trace.`; see [diagnostics](errors.md).

```lemma
Trace(Matrix([[1,2],[3,4]])) # => 5
```

## `Inverse`

<!-- catalog: Inverse -->

**Signature:** `Inverse(A)`. **Category:** function.

Return the exact inverse of a nonempty square matrix. Singular matrices error;
when invertibility depends on symbols the result retains the nonzero
determinant requirement. Substitution checks requirements before the entries.

**Backing:** SymPy exact linear solve and verification.

**Related errors:** `Invalid arguments for Inverse.`, singularity or a violated
condition; see [diagnostics](errors.md).

```lemma
Inverse(Matrix([[2,0],[0,1]])) # => Matrix([[1/2, 0], [0, 1]])
```

## `Rank`

<!-- catalog: Rank -->

**Signature:** `Rank(A)`. **Category:** function.

Return the exact rank of a rectangular or square matrix with exact algebraic
numeric entries. Floating-point entries and undecidable zero tests are rejected
rather than assigning a generic rank.

A square matrix whose entries are polynomials in exactly one parameter, with a
determinant affine in that parameter, returns a case split
([v0.10](../specs/v0.10.md)): full rank where the determinant is nonzero, and
the exact rank at its single root. Select a branch with `At`; every other
consumer rejects the split. Inherited requirements are shown with each branch.
Any other symbolic matrix (rectangular, several parameters, nonpolynomial
entries, or a determinant that is constant or of higher degree) is a located
limitation error.

**Backing:** SymPy determinant and row reduction with explicit zero checks.

**Related errors:** `Invalid arguments for Rank.`, an exactness limitation or
a symbolic-matrix limitation; see [diagnostics](errors.md).

```lemma
Rank(Matrix([[1,2],[2,4]])) # => 1
```

```lemma
A = Matrix([[2,1,0],[1,3,1],[0,1,a]]) # => A = Matrix([[2, 1, 0], [1, 3, 1], [0, 1, a]])
Rank(A) # => 3 where a != 2/5; 2 where a == 2/5
At(Rank(A), a=2/5) # => 2
```

## `NullSpace`

<!-- catalog: NullSpace -->

**Signature:** `NullSpace(A)`. **Category:** function.

Return a list of basis vectors in free-column order. Requires exact algebraic numeric entries and decidable pivots. The single-parameter symbolic matrices described under `Rank` return a case split: `[]` where the determinant is nonzero, and an exact basis at its root. Other symbolic matrices are rejected.

**Backing:** Lemma shape validation and SymPy exact algebra.

**Related errors:** `Invalid arguments for NullSpace.`, an exactness limitation or a symbolic-matrix limitation; see [diagnostics](errors.md).

```lemma
NullSpace(Matrix([[1,2],[2,4]])) # => [Vector([-2, 1])]
```

```lemma
A = Matrix([[2,1,0],[1,3,1],[0,1,a]]) # => A = Matrix([[2, 1, 0], [1, 3, 1], [0, 1, a]])
NullSpace(A) # => [] where a != 2/5; [Vector([1/5, -2/5, 1])] where a == 2/5
At(NullSpace(A), a=2) # => []
```

## `ColumnSpace`

<!-- catalog: ColumnSpace -->

**Signature:** `ColumnSpace(A)`. **Category:** function.

Return a list of independent original columns in pivot order. Requires exact algebraic numeric entries and decidable pivots; symbolic matrices are rejected.

**Backing:** Lemma shape validation and SymPy exact algebra.

**Related errors:** `Invalid arguments for ColumnSpace.` or an exactness limitation; see [diagnostics](errors.md).

```lemma
ColumnSpace(Matrix([[1,2],[2,4]])) # => [Vector([1, 2])]
```

## `Eigenvalues`

<!-- catalog: Eigenvalues -->

**Signature:** `Eigenvalues(A)`. **Category:** function.

Return eigenvalues and exact algebraic multiplicities. The result remains a list of `[eigenvalue, multiplicity]` pairs; indexing uses one-based positions. Display numbers them `λ₁`, `λ₂`, ... and shows a multiplicity only when it exceeds 1. Symbolic and approximate entries, non-square matrices, and incomplete exact solutions are rejected.

**Backing:** Lemma shape validation and SymPy exact algebra.

**Related errors:** `Invalid arguments for Eigenvalues.` or an exactness limitation; see [diagnostics](errors.md).

```lemma
Eigenvalues(Matrix([[2,0],[0,2]])) # => λ₁ = 2 (multiplicity 2)
Eigenvalues(Matrix([[1,0],[0,2]])) # => λ₁ = 1, λ₂ = 2
```

## `Eigenvectors`

<!-- catalog: Eigenvectors -->

**Signature:** `Eigenvectors(A)`. **Category:** function.

Return [eigenvalue, algebraic multiplicity, basis] entries. Requires exact algebraic numeric entries and certified eigenspaces; symbolic or incomplete cases are rejected.

**Backing:** Lemma shape validation and SymPy exact algebra.

**Related errors:** `Invalid arguments for Eigenvectors.` or an exactness limitation; see [diagnostics](errors.md).

```lemma
Eigenvectors(Matrix([[2,1],[0,2]])) # => [[2, 2, [Vector([1, 0])]]]
```

## `Adjugate`

<!-- catalog: Adjugate -->

**Signature:** `Adjugate(A)`. **Category:** function.

Return the classical adjugate of a nonempty square matrix. Symbolic entries and singular matrices are supported; no invertibility condition is added.

**Backing:** Lemma shape validation and SymPy exact algebra.

**Related errors:** `Invalid arguments for Adjugate.` or an exactness limitation; see [diagnostics](errors.md).

```lemma
Adjugate(Matrix([[a,1],[0,2]])) # => Matrix([[2, -1], [0, a]])
```

## `Conjugate`

<!-- catalog: Conjugate -->

**Signature:** `Conjugate(value)`. **Category:** function.

Explicit complex conjugation of scalars or numeric structures. Explicit complex conjugation; applies entrywise to numeric structures.

**Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.

**Related errors:** `Invalid arguments for Conjugate.` or a shape/index diagnostic; see [diagnostics](errors.md) for causes and repairs.

```lemma
Conjugate(i) # => -i
```

## `Asrow`

<!-- catalog: Asrow -->

**Signature:** `Asrow(vector)`. **Category:** function.

Convert a nonempty vector into an explicit one-row matrix.

**Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.

**Related errors:** `Invalid arguments for Asrow.` or a shape/index diagnostic; see [diagnostics](errors.md) for causes and repairs.

```lemma
Asrow(Vector([1,2])) # => Matrix([[1, 2]])
```

## `Ascolumn`

<!-- catalog: Ascolumn -->

**Signature:** `Ascolumn(vector)`. **Category:** function.

Convert a nonempty vector into an explicit one-column matrix.

**Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.

**Related errors:** `Invalid arguments for Ascolumn.` or a shape/index diagnostic; see [diagnostics](errors.md) for causes and repairs.

```lemma
Ascolumn(Vector([1,2])) # => Matrix([[1], [2]])
```

## `Row`

<!-- catalog: Row -->

**Signature:** `Row(A, i)`. **Category:** function.

Select a matrix row using a one-based exact index. Matrix plus one-based concrete exact integer row index.

**Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.

**Related errors:** `Invalid arguments for Row.` or a shape/index diagnostic; see [diagnostics](errors.md) for causes and repairs.

```lemma
Row(Matrix([[1,2],[3,4]]),2) # => Vector([3, 4])
```

## `Column`

<!-- catalog: Column -->

**Signature:** `Column(A, j)`. **Category:** function.

Select a matrix column using a one-based exact index. Matrix plus one-based concrete exact integer column index.

**Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.

**Related errors:** `Invalid arguments for Column.` or a shape/index diagnostic; see [diagnostics](errors.md) for causes and repairs.

```lemma
Column(Matrix([[1,2],[3,4]]),1) # => Vector([1, 3])
```

## `Linsolve`

<!-- catalog: Linsolve -->

**Signature:** `Linsolve(A, b)`. **Category:** function.

Exact solve for square A; no silent least-squares fallback. The right-hand side
must match the matrix rows. If invertibility is unknown, the result retains a
nonzero determinant condition; a provably singular matrix errors.

**Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.

**Related errors:** `Invalid arguments for Linsolve.` or a shape/index diagnostic; see [diagnostics](errors.md) for causes and repairs.

```lemma
Linsolve(Matrix([[2,0],[0,1]]),Vector([4,3])) # => Vector([2, 3])
```

## `Total`

<!-- catalog: Total -->

**Signature:** `Total(value)`. **Category:** function.

Sum all scalar entries of a vector or matrix. Accepts vector or matrix scalar entries.

**Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.

**Related errors:** `Invalid arguments for Total.` or a shape/index diagnostic; see [diagnostics](errors.md) for causes and repairs.

```lemma
Total(Vector([1,2])) # => 3
```

## `Mean`

<!-- catalog: Mean -->

**Signature:** `Mean(value)`. **Category:** function.

Mean of all entries of a nonempty vector or matrix. Accepts nonempty vector or matrix; an empty vector errors.

**Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.

**Related errors:** `Invalid arguments for Mean.` or a shape/index diagnostic; see [diagnostics](errors.md) for causes and repairs.

```lemma
Mean(Vector([1,2])) # => 3/2
```

## `Length`

<!-- catalog: Length -->

**Signature:** `Length(value)`. **Category:** function.

Length of a list or vector. Accepts a list or vector.

**Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.

**Related errors:** `Invalid arguments for Length.` or a shape/index diagnostic; see [diagnostics](errors.md) for causes and repairs.

```lemma
Length([1,2,3]) # => 3
```

## `Shape`

<!-- catalog: Shape -->

**Signature:** `Shape(value)`. **Category:** function.

Return scalar/vector/matrix extents. Returns extents for scalars, vectors, or matrices.

**Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.

**Related errors:** `Invalid arguments for Shape.` or a shape/index diagnostic; see [diagnostics](errors.md) for causes and repairs.

```lemma
Shape(Matrix([[1,2],[3,4]])) # => [2, 2]
```

## `Map`

<!-- catalog: Map -->

**Signature:** `Map(f, value)`. **Category:** function.

Map a unary scalar-returning function over numeric leaves. Unary scalar-returning function mapped over scalar leaves; preserves structure.

**Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.

**Related errors:** `Invalid arguments for Map.` or a shape/index diagnostic; see [diagnostics](errors.md) for causes and repairs.

```lemma
Map(Sin,Vector([0,pi/2])) # => Vector([0, 1])
```
