# Infoview operation labels

Labels are derived from the outermost parsed AST operation; they do not change
language semantics. A definition whose right-hand side is an operation appends
its target, for example `g=f'` is `DERIVATIVE → g`. An ordinary definition is
`DEFINITION`, a function definition is `FUNCTION`, and all other expressions
are `EVALUATE`.

| Form | Label |
| --- | --- |
| Prime, `Diff`, `d/dx` | `DERIVATIVE` |
| `Gradient`, `Hessian`, `Jacobian` | `GRADIENT`, `HESSIAN`, `JACOBIAN` |
| `Integrate` | `INTEGRAL` |
| `Limit` | `LIMIT` |
| `Sum` | `SUM` |
| `Solve` | `SOLVE` |
| `DSolve` | `DSOLVE`; an assignment appends its target, such as `DSOLVE → y` |
| `LinSolve` | `LINEAR SOLVE` |
| `Eigenvalues`, `Eigenvectors` | `EIGENVALUES`, `EIGENVECTORS` |
| `Simplify`, `Expand`, `Factor` | `SIMPLIFY`, `EXPAND`, `FACTOR` |
| `Approx` | `APPROXIMATE` |
| `At` | `SUBSTITUTE` |
| `Assuming` | `ASSUMING` |
