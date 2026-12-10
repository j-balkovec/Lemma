# Documentation audit: v0.12

This is a documentation audit and inventory, not a proof of mathematical
correctness or a claim that every implementation path has been exercised.
The current [reference index](../reference/index.md) and its catalog-backed
pages are the intended detailed lookup; the [Wiki home](Home.md) links to
those pages rather than duplicating them.

| Surface | Principal sources | Evidence and scope |
| --- | --- | --- |
| Lexing, syntax, scope, operators | [Syntax](../reference/syntax.md), [v0.12](../specs/v0.12.md) | Parser and expression tests; v0.12 supersedes conflicting earlier syntax. |
| Scalar functions and constants | [Scalar functions](../reference/scalar-functions.md), [constants](../reference/constants.md) | Catalog inventory and pinned examples in reference tests; principal branches and exact-domain errors apply. |
| Algebra and solving | [Algebra](../reference/algebra.md), [v0.12](../specs/v0.12.md) | Solve-call and system tests cover composability and bounded certified systems; not every equation class is supported. |
| Calculus and ODEs | [Calculus](../reference/calculus.md), [v0.11](../specs/v0.11.md) | Calculus, multivariable and ODE tests; earlier syntax is superseded by v0.12. |
| Structures and linear algebra | [Structures](../reference/structures.md), [v0.10](../specs/v0.10.md) | Structured conformance, conditional linear algebra and symbolic-rank tests; numeric and symbolic restrictions differ by operation. |
| Logic, assumptions, domains | [Logic and domains](../reference/logic-domains.md), [requirements](../guides/requirements.md) | Assumption and condition tests, plus conditional linear algebra and solve-call tests. Unsupported consumers must not silently discard guards. |
| Editor and diagnostics | [VS Code guide](../guides/vscode.md), [diagnostics](../reference/errors.md) | Host and tooling tests exist; appearance and genuine untrusted-workspace behavior are separate open verification items in the [backlog](../plans/todo.md). |

## Inventory for readers

The catalog contains 67 entries, including grammar words and constants. A
static comparison found exactly one reference marker for each catalog entry;
this checks inventory coverage, not whether every description is accurate.

| Area | Available features | Important boundary |
| --- | --- | --- |
| Program and syntax | Line-by-line expressions, value and function definitions, comments, symbolic names, implicit multiplication, primes, arithmetic, indexing and selected pasted mathematical aliases. | Definitions capture existing free bindings; unbound calls error. One-based indexing and precedence are described in [syntax](../reference/syntax.md). |
| Scalar mathematics | Exact numbers, `pi`, `e`, `i`, `infinity`; `Sin`, `Cos`, `Tan`, `Asin`, `Acos`, `Atan`, `Exp`, `Ln`, `Log`, `Sqrt`, `Abs`. | Principal complex branches apply; `Log` requires a base; decimals are exact unless approximated. |
| Algebra | `Simplify`, `Expand`, `Factor`, `Approx`, `At`, `Solve`. | `At` substitutes simultaneously; composable `Solve` returns a solution set. Certified systems cover a restricted exact problem class. |
| Calculus | `Diff`, `Gradient`, `Hessian`, `Jacobian`, `Integrate`, `Limit`, `Sum`, `DSolve`; first-derivative and other whiteboard forms. | Finite limits are two-sided; ODE support is restricted to verified explicit elementary solutions of one linear equation. |
| Collections | Lists, `Vector`, `Matrix`, indexing, dotted operations, matrix product `@`, `AsRow`, `AsColumn`, `Row`, `Column`, `Length`, `Shape`, `Map`, `Total`, `Mean`. | Lists, vectors and matrices are distinct; dotted broadcasting does not add axes; there is no index-range syntax. |
| Linear algebra | `Dot`, `Transpose`, `Det`, `Trace`, `Inverse`, `Rank`, `NullSpace`, `ColumnSpace`, `Eigenvalues`, `Eigenvectors`, `Adjugate`, `Conjugate`, `LinSolve`, integer matrix powers. | Exactness, shape and symbolic restrictions vary by operation; `Dot` is bilinear and does not conjugate implicitly. |
| Logic and domains | `true`, `false`, comparisons, `not`, `and`, `or`, `Piecewise`, `Assuming`; contextual `real`, `positive`, `negative`, `integer`. | `where` is output, not input; not all operations accept guarded values or case splits. |

The detailed [reference](../reference/index.md) provides signatures, examples,
related diagnostics and operation-specific constraints. The v0.10 and v0.11
specifications include historical spellings and behavior superseded by v0.12;
their examples must not be copied without consulting the later specification.

## Corrections made in this audit

- Corrected outdated claims that `Solve` is statement-only and that `DSolve`
  implicitly binds its unknown.
- Replaced blanket claims that conditional collections, solving and calculus
  are all unsupported with scoped guidance and a compatibility overview.
- Corrected the displayed spellings of `e` and `i`, and clarified the `DSolve`
  Infoview label.

## Verification and publication

- The owner has accepted the prior passing test run as the baseline. Tests were
  not rerun for these documentation changes; the new requirements examples
  reproduce examples already present in the calculus guide. A future
  `uv run pytest -q tests/test_language_reference.py` from `kernel/` checks
  catalog coverage and pinned guide/reference examples.
- Review any changes to catalog signatures, diagnostics and the versioned specs
  since this audit; the catalog coverage test is not a semantic proof.
- Dogfood the installation and examples in an actual VS Code session, including
  Workspace Trust, and verify Wiki links after the corresponding commit is on
  the linked branch.
- Publish the Wiki landing page only after review and integration; see
  [maintenance notes](README.md).
