# Shape and index diagnostic UX

Research date: 2026-11-27. Recommendations below are proposals for the lead's
v0.3 decision, not claims that particular syntax is already implemented.

## Findings and comparison

| System | Useful established behavior | Limitation / lesson for Lemma |
| --- | --- | --- |
| Julia | Distinct `BoundsError` and `DimensionMismatch`; bounds reports include collection size and attempted index. | Runtime exception/stack information is insufficient for inline display in an editor. Preserve the user's operand identities, rather than generic backend parameter names. [Arrays](https://docs.julialang.org/en/v1/manual/arrays/), [bounds](https://docs.julialang.org/en/v1/base/base/#Core.BoundsError) |
| NumPy | Broadcast errors report both shapes; index errors identify axis and size. Matrix-product documentation states the contracted-dimension rule. | Shape tuples alone do not explain how to repair a computation; shape-compatible broadcasting can still be mathematically unintended. [Broadcasting](https://numpy.org/doc/stable/user/basics.broadcasting.html), [indexing](https://numpy.org/doc/stable/user/basics.indexing.html), [matmul](https://numpy.org/doc/stable/reference/generated/numpy.matmul.html) |
| Rust | Diagnostics separate a standalone message, primary span, secondary labels, notes, and suggestions. Guidance favors the smallest meaningful span and avoiding duplicate errors. | Lemma should return structured information; rendering terminal carets or editor highlights belongs to the client. [Compiler diagnostics](https://rustc-dev-guide.rust-lang.org/diagnostics.html) |
| Elm | Type mismatch examples juxtapose actual and required types and offer targeted hints. | Adopt the explanation pattern, but avoid implying that a guessed transpose or reshape is necessarily correct. [Official guide](https://guide.elm-lang.org/types/), [guide source with example](https://github.com/evancz/guide.elm-lang.org/blob/master/book/types/README.md) |

NumPy's NEP 34 rejects automatic conversion of ragged nested sequences to object
arrays because accidental unequal rows are easily hidden by that conversion.
For Lemma, validate a dense matrix before lowering to SymPy. If ordinary nested
lists are legal, only a requested matrix must be rectangular; a list of lists
must not be rejected just for being ragged. [NEP 34](https://numpy.org/neps/nep-0034-infer-dtype-is-object.html)

## Source spans

Current `Position` is a 1-based Python code-point location. Tokens already retain
zero-based, half-open `start`/`end` offsets into unmodified source. `MathError`
currently exposes a start only. Prefer an additive end location and optional
related operand labels, preserving existing `line`, `column`, and `suggestion`.

Specify spans as `[start, end)`: start included, end excluded. Both public line
and column coordinates are 1-based code points; tabs count as one code point,
not a visual tab stop. Never use UTF-8 bytes, grapheme counts, or normalized
identifier lengths. For future spelling `α * B`, the `*` span remains line 1,
columns `[3,4)`, despite `α` occupying multiple UTF-8 bytes. Keep source unchanged
through alias translation and let clients convert coordinates for their UI.

For `A * B`, a matrix-product mismatch belongs to the operator `[3,4)`; related
operands are `A` at `[1,2)` and `B` at `[5,6)`. A call `matmul(A,B)` instead
anchors the callee and labels both argument spans. An index error anchors the
failing index expression, not the entire collection or opening bracket. A
matrix literal anchors the first row whose length differs from the first row.
Definition-time error locations must survive later function evaluation without
being incorrectly presented as offsets in the call-site source.

## Concrete proposed texts

Assume the lead chooses 1-based indexing and explicit matrix multiplication;
adapt spellings if another choice wins. Each row includes message, suggestion,
and source range. Errors should report the evaluated dimensions deterministically.

| Input / condition | Message | Suggestion | Primary span |
| --- | --- | --- | --- |
| `A * B`, each shape `(3,2)` | `Cannot multiply matrices of shapes (3, 2) and (3, 2): inner dimensions 2 and 3 differ.` | `Matrix multiplication requires left columns to equal right rows. Check the operand shapes; use elementwise multiplication if that is intended.` | `*`, line 1 `[3,4)` |
| `v[0]`, length 3 | `Index 0 is out of bounds for axis 1 of length 3.` | `Indices start at 1; use an integer from 1 to 3.` | `0`, line 1 `[3,4)` |
| `A[1,4]`, shape `(3,2)` | `Index 4 is out of bounds for axis 2 of length 2.` | `Use an integer from 1 to 2 for axis 2.` | `4`, line 1 `[5,6)` |
| `v[1.5]` | `Index must be an exact integer; got 1.50000000000000.` | `Use an exact integer index, such as 1.` | `1.5`, line 1 `[3,6)` |
| `v[k]`, unresolved `k` | `Index must be a concrete integer; got k.` | `Give k an integer value before indexing.` | `k`, line 1 `[3,4)` |
| `A[1,2,3]`, rank 2 | `Expected 2 indices for shape (3, 2); got 3.` | `Use A[row, column].` | entire bracket expression, line 1 `[2,9)` |
| `A + v`, incompatible broadcast shapes `(3,2)` and `(3,)` | `Cannot broadcast shapes (3, 2) and (3,): axis 2 has lengths 2 and 3.` | `Use matching shapes or an explicit row/column matrix to choose the alignment.` | `+`, line 1 `[3,4)` |
| `[[1,2],[3]]`, dense matrix required | `Matrix row 2 has length 1; expected 2.` | `Give every matrix row the same number of entries.` | `[3]`, line 1 `[8,11)` |

If only scalar expansion is chosen, replace the broadcasting message with
`Elementwise operands must have the same shape or be scalar; got (3, 2) and (3,).`
Do not claim a particular offending broadcast axis unless a concrete alignment
rule has been specified.

## Recommendation and pitfalls

Validate kind, rank, shape, and indices before SymPy; return typed user errors
instead of backend tracebacks. Keep deterministic message templates centralized.
State actual versus required dimensions and one conditional remedy. Do not
automatically transpose, flatten, pad ragged rows, round fractional indices,
or silently convert symbolic indices to integers. Report the first failing axis
left-to-right, with explicit axis numbering independent of indexing-origin choice.
Test exact messages, primary/end coordinates, whitespace, nested calls, grouped
operands, aliases with different source lengths, recovery after error, and failed
definition atomicity. A supported zero-length axis needs an empty-range message,
not the misleading suggestion `1 to 0`. Empty collections and singleton matrices
must retain their specified ranks rather than losing shape information.
