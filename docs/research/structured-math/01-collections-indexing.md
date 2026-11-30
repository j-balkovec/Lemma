# Collections and indexing research

Date: 2026-11-27. Advisory input to Milestone 2; the lead owns final semantics.

## Findings and comparison

No convention wins across the reference systems. Mathematical languages often
start at one; Python-derived array systems start at zero. Consistency within the
language matters more than claiming one convention is universally mathematical.

| System | Collection / element syntax | Origin and negatives | Slices / rank |
| --- | --- | --- | --- |
| Wolfram | `{a,b,c}`, `v[[1]]`, `m[[1,2]]` | 1; negatives count backward; index 0 selects the expression head | `v[[2;;4]]` includes both endpoints; one matrix index selects a row |
| Julia | `[a,b,c]`, `v[1]`, `A[1,2]` | Conventional arrays use 1; use `end` for last position, not negative wrapping | `2:4` inclusive; scalar-indexed axes disappear, ranges retain axes |
| NumPy | `array([a,b,c])`, `v[0]`, `A[0,1]` | 0; negatives wrap from end | `1:4` excludes stop; integers remove axes; slices retain them |
| MATLAB | `[a b c]`, `v(1)`, `A(1,2)` | 1; last position is `end`; no Python-style negative wrapping | `2:4` inclusive; rows/columns remain 2-D; single index can flatten column-major |
| Dyalog APL | `a b c`, `v[1]`, `A[1;2]` | Configurable `⎕IO` = 0 or 1; initial clear-workspace value 1 | Index arrays select positions; omitted axis selects all; output shape follows index shapes |
| BQN | `⟨a,b,c⟩`, `1⊑v`, `⟨i,j⟩⊑A` | 0; negatives count backward | Pick selects elements; Select operates on major cells and index arrays, rather than Python slices |

Sources: [Wolfram Part](https://reference.wolfram.com/language/ref/Part.html),
[Wolfram Span](https://reference.wolfram.com/language/ref/Span.html),
[Julia arrays](https://docs.julialang.org/en/v1/manual/arrays/),
[NumPy indexing](https://numpy.org/doc/stable/user/basics.indexing.html),
[MATLAB indexing](https://www.mathworks.com/help/matlab/math/array-indexing.html),
[APL index origin](https://help.dyalog.com/19.0/Content/Language/System%20Functions/io.htm),
[APL selection](https://course.dyalog.com/selecting-from-arrays/),
[BQN Pick](https://mlochbaum.github.io/BQN/doc/pick.html), and
[BQN Select](https://mlochbaum.github.io/BQN/doc/select.html).

## Empty, nested, and ragged collections

Wolfram lists are general expression collections: nested lists encode arrays,
but a matrix needs equally long rows. This permits ragged *lists* without giving
them a rectangular matrix shape.
[Wolfram List](https://reference.wolfram.com/language/ref/List.html)

Julia comma-separated literals contain their arguments as elements, so a vector
of vectors differs from a matrix. NumPy explicitly rejects automatically treating
ragged nested sequences as numeric arrays; an object array requires explicit
intent. This is evidence for separating generic nesting from linear algebra.
[Julia arrays](https://docs.julialang.org/en/v1/manual/arrays/),
[NumPy NEP 34](https://numpy.org/neps/nep-0034-infer-dtype-is-object.html)

Empty arrays still have shape: MATLAB distinguishes `[]` (0 by 0) from
`zeros(0,5)`. An empty literal cannot by itself specify both matrix dimensions.
[MATLAB empty arrays](https://www.mathworks.com/help/matlab/math/empty-arrays.html)

## Syntax examples in the reference systems

```text
Wolfram: {10,20,30}[[1]]                 -> 10
         {10,20,30}[[-1]]                -> 30
         {10,20,30}[[1;;2]]             -> {10,20}
Julia:   [10,20,30][1:2]                -> [10,20]
         A[1,:]                        -> vector
         A[1:1,:]                      -> one-row matrix
NumPy:   np.array([10,20,30])[0:2]      -> array([10,20])
         A[0,:]                        -> rank 1
         A[0:1,:]                      -> rank 2
MATLAB:  A(1,:)                        -> one-row matrix
         A(:,end)                      -> last column
APL:     'ABCD'[2 4]                    -> 'BD' (origin 1)
BQN:     ¯1⊑⟨10,20,30⟩                 -> 30
```

## Pitfalls

- Avoid inheriting Wolfram's index-0 expression-head behavior accidentally.
- Automatic flattening introduces a memory-order decision unrelated to the
  displayed matrix. Require explicit coordinates instead.
- Negative wrapping can hide an erroneous negative result. Even BQN's author
  documents this safety trade-off.
  [BQN problems](https://mlochbaum.github.io/BQN/problems.html)
- Python slices clip out-of-range stops; integer indexing fails. Copying this
  asymmetry without documentation makes shape errors harder to understand.
  [NumPy indexing](https://numpy.org/doc/stable/user/basics.indexing.html)
- Mutation/view semantics are unnecessary complexity for Lemma's immutable
  values; selections should return semantic immutable values.
- `A[1]`, `A[1,:]`, and `A[1:1,:]` must have explicitly specified result kinds.

## Recommendation for Lemma

Prefer immutable `[a,b,c]` lists with `vector([a,b,c])` and
`matrix([[a,b],[c,d]])` explicit conversions. Lists may nest or be ragged;
vector elements must be scalars and matrix rows must be rectangular scalar
sequences. Do not silently convert an arbitrary list into a matrix during `*`.

Use fixed **1-based** postfix indexing, matching common mathematical subscripts
and Lemma's inclusive indexed sums. `v[1]` selects the first scalar;
`A[1,2]` selects one scalar. Exact integer-valued evaluated indices are required;
reject floats, symbols, zero, and out-of-bounds indices with range information.
Do not provide a session-dependent index-origin setting.

For this milestone, defer negative indices, slices, fancy indexing, and implicit
flattening. They are not required by the three acceptance programs. Provide
named `row(A,i)` and `col(A,j)` returning rank-1 vectors, rather than overloading
an under-specified `A[i]` for matrix selection. A future slice proposal can use
inclusive `a..b` to match existing sum bounds; scalar indices drop an axis while
range indices preserve it. Empty lists should be legal; empty vectors can have
shape `(0,)`; defer empty matrices or require explicit dimensions instead of
guessing a missing column count.

These are recommendations, not claims that the reference languages agree.
