# Infoview operation labels

Labels are derived from the outermost parsed AST operation; they do not change
language semantics. A definition whose right-hand side is an operation appends
its target, for example `g=f'` is `DERIVATIVE → g`. An ordinary definition is
`DEFINITION`, a function definition is `FUNCTION`, and all other expressions
are `EVALUATE`.

| Form | Label |
| --- | --- |
| Prime, `diff`, `d/dx` | `DERIVATIVE` |
| `integrate` | `INTEGRAL` |
| `lim`, `limit` | `LIMIT` |
| `sum` | `SUM` |
| `solve` | `SOLVE` |
| `linsolve` | `LINEAR SOLVE` |
| `simplify`, `expand`, `factor` | `SIMPLIFY`, `EXPAND`, `FACTOR` |
| `approx`, `N` | `APPROXIMATE` |
| `at` | `SUBSTITUTE` |
| `assuming` | `ASSUMING` |
