# Migrating to v0.12

v0.12 makes the syntax coherent under the rules in
[ADR 0016](../decisions/0016-v012-syntax-rules.md) and the
[v0.12 specification](../specs/v0.12.md). It is a breaking release with **no
silent changes**: every removed spelling is a located error whose suggestion
names the replacement.

## Old to new

| v0.11                                        | v0.12                                     |
| -------------------------------------------- | ----------------------------------------- |
| `Infinity`                                   | `infinity`                                |
| `inf`                                        | `infinity`                                |
| `Linsolve`                                   | `LinSolve`                                |
| `Asrow`                                      | `AsRow`                                   |
| `Ascolumn`                                   | `AsColumn`                                |
| `Matmul(A, B)`                               | `A @ B`                                   |
| `A * B` (two matrices, or matrix and vector) | `A @ B`                                   |
| `u * v` (two vectors)                        | `Dot(u, v)` or `u .* v`                   |
| `Log(x)`                                     | `Ln(x)`                                   |
| —                                            | `Log(x, b)` (base `b`)                    |
| —                                            | `M^n` for a square matrix and integer `n` |
| `M[i]` (error)                               | row `i` as a vector                       |
