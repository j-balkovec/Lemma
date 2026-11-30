# Elementwise operations and broadcasting research

Date: 2026-11-27. Design research for Milestone 2; recommendations below are **not current Lemma behavior**. Read against the implemented [v0.2 spec](../../../kernel/specs/v0.2.md) and [language direction](../../../kernel/LANGUAGE_DESIGN.md).

## Comparison

| System | Explicit elementwise notation | Shape rule | Scalar / rank-1 behavior |
| --- | --- | --- | --- |
| Wolfram | Ordinary arithmetic; mathematical functions carry `Listable` | Recursive threading; participating lists at each level have equal lengths | Non-list arguments repeat; nested lists and vectors can interact by recursive depth |
| NumPy | `*`, `/`, `**`; matrix product uses another operator | Align axes from the **right**; equal sizes or singleton; prepend missing singleton axes | Scalar repeats; `(n,)` aligns with matrix columns |
| Julia | `.*`, `./`, `.^`, `.+`, `f.(...)` | Match corresponding axes, expanding singleton/missing trailing axes | Scalar repeats; rank-1 vector aligns with matrix rows |
| MATLAB | `.*`, `./`, `.^`; ordinary `+`/`-` | Corresponding axis sizes equal or one; missing **trailing** axes are singleton | Scalar repeats; vectors explicitly have row/column orientation |

Sources: Wolfram [Listable](https://reference.wolfram.com/language/ref/Listable.html.en) and [Thread](https://reference.wolfram.com/language/ref/Thread); NumPy [broadcasting](https://numpy.org/doc/stable/user/basics.broadcasting.html); Julia [broadcasting](https://docs.julialang.org/en/v1/manual/arrays/#Broadcasting) and [dot calls](https://docs.julialang.org/en/v1/manual/functions/#man-vectorized); MATLAB [compatible sizes](https://www.mathworks.com/help/matlab/matlab_prog/compatible-array-sizes-for-basic-operations.html) and [array/matrix operators](https://www.mathworks.com/help/matlab/matlab_prog/array-vs-matrix-operations.html).

## Findings and syntax

Wolfram's listability makes `Sin[{x,y}]` and `{x,y}+a` natural; `{{a,b},{c,d}}^{2,3}` applies exponent 2 to the first row and 3 to the second. It is recursive list processing, not NumPy's trailing-axis tensor broadcasting. `Thread` exposes that operation explicitly. [Listable](https://reference.wolfram.com/language/ref/Listable.html.en), [Thread](https://reference.wolfram.com/language/ref/Thread)

NumPy broadcasts `(m,n)` with `(n,)`, and `(m,1)` with `(1,n)` produces `(m,n)`. It need not replicate input storage, but the output can still be unexpectedly large. Shape compatibility does not establish that the selected mathematical axes were intended. [NumPy broadcasting](https://numpy.org/doc/stable/user/basics.broadcasting.html)

Julia generalizes the dot consistently: `f.(A,B)` broadcasts user-defined functions as well as built-ins. Nested dotted expressions fuse; that execution guarantee is separate from broadcast semantics. Its documented two-element vector plus `2×3` matrix adds the vector to every column—the opposite orientation from NumPy's rank-1 rule. `1.+x` is rejected as lexically ambiguous; whitespace resolves it. [Julia dot calls](https://docs.julialang.org/en/v1/manual/functions/#man-vectorized), [broadcasting](https://docs.julialang.org/en/v1/manual/arrays/#Broadcasting), [dot operators](https://docs.julialang.org/en/v1/manual/mathematical-operations/#man-dot-operators)

MATLAB's `A.*B` and `A*B` distinguish elementwise and matrix products. Row-plus-column expansion yields an outer grid. Empty dimensions follow the same compatibility rule: `1×0` with `3×1` yields `3×0`; zero is compatible with zero or one, never an arbitrary positive extent. [Array/matrix operations](https://www.mathworks.com/help/matlab/matlab_prog/array-vs-matrix-operations.html), [compatible sizes](https://www.mathworks.com/help/matlab/matlab_prog/compatible-array-sizes-for-basic-operations.html)

## Pitfalls to specify and test

- A square matrix hides orientation mistakes: both row-wise and column-wise vector expansion succeed with different results.
- A rank-1 vector `(n,)`, row matrix `(1,n)`, and column matrix `(n,1)` must remain distinct; do not let SymPy's column-matrix representation decide language semantics.
- `(3,1)` combined with `(1,4)` creates twelve entries; `(100000,1)` and `(1,100000)` potentially creates ten billion. Preflight result shape before evaluation.
- Shape equality is stronger than element-count equality: `(2,3)` and `(3,2)` must never flatten together.
- Empty output must retain its full shape. Using `max(a,b)` for extent combination is wrong for `0` with `1`.
- A scalar function accepting a vector might mean vector mathematics rather than scalar mapping. Avoid silently mapping arbitrary user functions.
- Dot-token lexing must handle decimal points and the existing `..` summation delimiter independently.

## Recommendation for Lemma v0.3

Use orientation-free vectors and explicit row/column matrices. Ordinary `+`/`-` accept equal shapes or a scalar; ordinary `*` means scalar scaling or linear algebra, never an inferred elementwise product. Reserve `.*`, `./`, `.^` for elementwise operations, with their scalar counterparts' precedence/associativity. For this milestone, the smallest useful expansion rule is:

1. Scalar with any structured numeric shape broadcasts to that shape.
2. Two nonscalars must have the **same rank**. Pair corresponding dimensions: equal sizes survive; a size of one takes the other size; otherwise error.
3. Do not promote rank-1 vectors into rows/columns implicitly. Explicit row/column conversion makes that intention visible. Keep general rank promotion deferred.

This gives real singleton broadcasting while avoiding the incompatible NumPy/Julia conventions. Allow singleton expansion only on explicitly elementwise operators; `+`/`-` remain equal-shape/scalar operations (or add dotted addition/subtraction if needed). Map known scalar unary built-ins elementwise, but evaluate user functions once against their actual structured arguments; add explicit generic dot calls only with their own grammar and semantics.

Proposed examples: `[1,2] .* [3,4] → [3,8]`; `[[1],[2]] .* [[10,20,30]] → [[10,20,30],[20,40,60]]`; `2 .* [] → []`; `[[1,2],[3,4]] .* [10,20] → rank error` with a suggestion to make an explicit row or column. Include operands, their shapes, the incompatible axis, and intended alternatives in diagnostics.
