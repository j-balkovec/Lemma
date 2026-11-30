# Structures

Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving. Wrong kinds, shapes, indices, or allocation limits produce located errors; see [diagnostics](errors.md).

Each `lemma` block is independent; the comment after `=>` is the exact text result.

Values are exact by default; lists, vectors and matrices have distinct semantics. Indices start at 1.

Lists may be nested or ragged but do not implicitly participate in numeric
array arithmetic. A vector has one axis; a matrix has two nonempty rectangular
axes. `+` and `-` use equal shapes or a scalar. `*` and `@` are algebraic
products; `*` of two vectors is rejected as ambiguous, whereas `dot` or `@`
state the intended contraction. Dotted operators `.+`, `.-`, `.*`, `./`, and
`.^` operate entrywise. For two nonscalars they require equal ranks and permit
matching or singleton axes; they never insert an axis. Use `asrow` or
`ascolumn` for explicit orientation. Indexing accepts a concrete exact integer;
`A[row,column]` selects one matrix element. Index ranges are unsupported.

```lemma
vector([1,2]) .* vector([3,4]) # => vector([3, 8])
```

## `vector`

<!-- catalog: vector -->

**Signature:** `vector([scalar, ...])`. **Category:** function.

Construct a rank-one vector with exact scalar entries. Accepts a scalar list, including an empty list; allocation limit 100000 entries.

**Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.

**Related errors:** `Invalid arguments for vector.` or a shape/index diagnostic; see [diagnostics](errors.md) for causes and repairs.

```lemma
vector([1,2]) # => vector([1, 2])
```

## `matrix`

<!-- catalog: matrix -->

**Signature:** `matrix([[scalar, ...], ...])`. **Category:** function.

Construct a nonempty rectangular rank-two matrix. Rows must be nonempty, rectangular scalar lists; allocation limit 100000 entries.

**Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.

**Related errors:** `Invalid arguments for matrix.` or a shape/index diagnostic; see [diagnostics](errors.md) for causes and repairs.

```lemma
matrix([[1,2],[3,4]]) # => matrix([[1, 2], [3, 4]])
```

## `dot`

<!-- catalog: dot -->

**Signature:** `dot(a, b)`. **Category:** function.

Bilinear vector dot product; complex conjugation is explicit. Equal-length vectors; bilinear, with no implicit conjugation.

**Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.

**Related errors:** `Invalid arguments for dot.` or a shape/index diagnostic; see [diagnostics](errors.md) for causes and repairs.

```lemma
dot(vector([1,2]),vector([3,4])) # => 11
```

## `matmul`

<!-- catalog: matmul -->

**Signature:** `matmul(a, b)`. **Category:** function.

Shape-checked matrix/vector contraction requires compatible shapes. Two vectors
produce the same bilinear scalar contraction as `dot`.

**Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.

**Related errors:** `Invalid arguments for matmul.` or a shape/index diagnostic; see [diagnostics](errors.md) for causes and repairs.

```lemma
matmul(matrix([[1,2],[3,4]]),vector([1,2])) # => vector([5, 11])
```

## `transpose`

<!-- catalog: transpose -->

**Signature:** `transpose(value)`. **Category:** function.

Transpose without complex conjugation. Transpose changes matrix axes without conjugating entries.

**Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.

**Related errors:** `Invalid arguments for transpose.` or a shape/index diagnostic; see [diagnostics](errors.md) for causes and repairs.

```lemma
transpose(matrix([[1,2],[3,4]])) # => matrix([[1, 3], [2, 4]])
```

## `conjugate`

<!-- catalog: conjugate -->

**Signature:** `conjugate(value)`. **Category:** function.

Explicit complex conjugation of scalars or numeric structures. Explicit complex conjugation; applies entrywise to numeric structures.

**Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.

**Related errors:** `Invalid arguments for conjugate.` or a shape/index diagnostic; see [diagnostics](errors.md) for causes and repairs.

```lemma
conjugate(i) # => -I
```

## `asrow`

<!-- catalog: asrow -->

**Signature:** `asrow(vector)`. **Category:** function.

Convert a nonempty vector into an explicit one-row matrix.

**Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.

**Related errors:** `Invalid arguments for asrow.` or a shape/index diagnostic; see [diagnostics](errors.md) for causes and repairs.

```lemma
asrow(vector([1,2])) # => matrix([[1, 2]])
```

## `ascolumn`

<!-- catalog: ascolumn -->

**Signature:** `ascolumn(vector)`. **Category:** function.

Convert a nonempty vector into an explicit one-column matrix.

**Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.

**Related errors:** `Invalid arguments for ascolumn.` or a shape/index diagnostic; see [diagnostics](errors.md) for causes and repairs.

```lemma
ascolumn(vector([1,2])) # => matrix([[1], [2]])
```

## `row`

<!-- catalog: row -->

**Signature:** `row(A, i)`. **Category:** function.

Select a matrix row using a one-based exact index. Matrix plus one-based concrete exact integer row index.

**Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.

**Related errors:** `Invalid arguments for row.` or a shape/index diagnostic; see [diagnostics](errors.md) for causes and repairs.

```lemma
row(matrix([[1,2],[3,4]]),2) # => vector([3, 4])
```

## `column`

<!-- catalog: column -->

**Signature:** `column(A, j)`. **Category:** function.

Select a matrix column using a one-based exact index. Matrix plus one-based concrete exact integer column index.

**Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.

**Related errors:** `Invalid arguments for column.` or a shape/index diagnostic; see [diagnostics](errors.md) for causes and repairs.

```lemma
column(matrix([[1,2],[3,4]]),1) # => vector([1, 3])
```

## `linsolve`

<!-- catalog: linsolve -->

**Signature:** `linsolve(A, b)`. **Category:** function.

Exact solve for square, provably invertible A; no silent least-squares fallback. Nonempty square A must be provably invertible; vector or matrix right-hand side must match rows.

**Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.

**Related errors:** `Invalid arguments for linsolve.` or a shape/index diagnostic; see [diagnostics](errors.md) for causes and repairs.

```lemma
linsolve(matrix([[2,0],[0,1]]),vector([4,3])) # => vector([2, 3])
```

## `total`

<!-- catalog: total -->

**Signature:** `total(value)`. **Category:** function.

Sum all scalar entries of a vector or matrix. Accepts vector or matrix scalar entries.

**Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.

**Related errors:** `Invalid arguments for total.` or a shape/index diagnostic; see [diagnostics](errors.md) for causes and repairs.

```lemma
total(vector([1,2])) # => 3
```

## `mean`

<!-- catalog: mean -->

**Signature:** `mean(value)`. **Category:** function.

Mean of all entries of a nonempty vector or matrix. Accepts nonempty vector or matrix; an empty vector errors.

**Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.

**Related errors:** `Invalid arguments for mean.` or a shape/index diagnostic; see [diagnostics](errors.md) for causes and repairs.

```lemma
mean(vector([1,2])) # => 3/2
```

## `length`

<!-- catalog: length -->

**Signature:** `length(value)`. **Category:** function.

Length of a list or vector. Accepts a list or vector.

**Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.

**Related errors:** `Invalid arguments for length.` or a shape/index diagnostic; see [diagnostics](errors.md) for causes and repairs.

```lemma
length([1,2,3]) # => 3
```

## `shape`

<!-- catalog: shape -->

**Signature:** `shape(value)`. **Category:** function.

Return scalar/vector/matrix extents. Returns extents for scalars, vectors, or matrices.

**Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.

**Related errors:** `Invalid arguments for shape.` or a shape/index diagnostic; see [diagnostics](errors.md) for causes and repairs.

```lemma
shape(matrix([[1,2],[3,4]])) # => [2, 2]
```

## `map`

<!-- catalog: map -->

**Signature:** `map(f, value)`. **Category:** function.

Map a unary scalar-returning function over numeric leaves. Unary scalar-returning function mapped over scalar leaves; preserves structure.

**Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.

**Related errors:** `Invalid arguments for map.` or a shape/index diagnostic; see [diagnostics](errors.md) for causes and repairs.

```lemma
map(sin,vector([0,pi/2])) # => vector([0, 1])
```
