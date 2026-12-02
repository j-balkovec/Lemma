# Migrating from v0.7 to v0.9

> Historical migration record. For current names and syntax, continue with the [v0.12 migration guide](migrating-to-v0.12.md); its rules supersede conflicting spellings below.

v0.9 changes built-in names to capitalized spellings. There are **no legacy
aliases, deprecation warnings, or automatic migration fixes**. Update each
built-in use manually. Lowercase names are ordinary user names; do not rename
a user-defined function merely because its name matches an old built-in.
Capitalized built-in names and constants are reserved.

The table preserves the migration mapping, including historical spellings and later-added operations. `N` was also an
old alias for `Approx`, and statement `lim` was an old spelling of `Limit`.

| v0.7 | v0.9 |
| --- | --- |
| `sin` | `Sin` |
| `cos` | `Cos` |
| `tan` | `Tan` |
| `asin` | `Asin` |
| `acos` | `Acos` |
| `atan` | `Atan` |
| `exp` | `Exp` |
| `ln` | `Ln` |
| `log` | `Log` |
| `sqrt` | `Sqrt` |
| `abs` | `Abs` |
| `diff` | `Diff` |
| `integrate` | `Integrate` |
| `limit` | `Limit` |
| `sum` | `Sum` |
| `at` | `At` |
| `simplify` | `Simplify` |
| `expand` | `Expand` |
| `factor` | `Factor` |
| `approx` | `Approx` |
| `piecewise` | `Piecewise` |
| `assuming` | `Assuming` |
| `vector` | `Vector` |
| `matrix` | `Matrix` |
| `dot` | `Dot` |
| `matmul` | `Matmul` |
| `transpose` | `Transpose` |
| `conjugate` | `Conjugate` |
| `asrow` | `Asrow` |
| `ascolumn` | `Ascolumn` |
| `row` | `Row` |
| `column` | `Column` |
| `linsolve` | `Linsolve` |
| `total` | `Total` |
| `mean` | `Mean` |
| `length` | `Length` |
| `shape` | `Shape` |
| `map` | `Map` |
| `solve` | `Solve` |
| — | `Det` |
| — | `Trace` |
| — | `Inverse` |
| — | `Rank` |
| — | `Adjugate` |
| — | `Infinity` |
| — | `Gradient` |
| — | `Hessian` |
| — | `Jacobian` |
| — | `DSolve` |
| — | `Eigenvectors` |
| — | `Eigenvalues` |
| — | `ColumnSpace` |
| — | `NullSpace` |
| `N` | `Approx` |
| `lim` | `Limit` |

Constants `pi`, `e`, `i`, `inf`; logical words; and contextual assumption
declarations retain their spelling. A capitalized name that was previously a
user binding now needs a different name. See the [syntax reference](../reference/syntax.md)
and [v0.9 specification](../specs/v0.9.md).
