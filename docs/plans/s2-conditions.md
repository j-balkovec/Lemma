Historical record. Superseded by v0.9 and ADR 0012. Not current syntax or instructions.

# S2 first slice: conditions and piecewise expressions

Started 2026-11-28 under the owner's instruction to proceed. This packet delivers
the first S2 slice; assumptions, sets, modules, options and general solvers remain
separate work. No additional approval pause is required for this authorized packet.

Follow-up: [v0.6 scoped assumptions](s2-assumptions.md) now retains explicit domain
requirements. This record preserves the original v0.5 validation and limits; the
[roadmap](../roadmap.md) owns current delivery status.

## Contract and interfaces

Specify [v0.5](../../kernel/specs/v0.5.md) and
[ADR 0006](../decisions/0006-conditions-and-piecewise.md) before code. Add a
BooleanValue distinct from numeric MathValue, backend-independent condition ASTs,
and a dedicated lazy piecewise form. Existing result unions and Session signatures
stay unchanged. Python/SymPy remains the only algebra backend.

## Files and blast radius

- Syntax: AST, lexer, Pratt parser and forms. Preserve statement/solve `=` parsing.
- Values/public exports/rendering: BooleanValue, private symbolic predicates,
  explicit truth inspection and deterministic text/LaTeX.
- Evaluation/templates: short circuiting, capture, predicate function returns and
  arguments, simultaneous substitution, scalar guards and binder hygiene.
- Conditions adapter: reuse SymPy relation/Boolean/Piecewise constructors; never
  Python truth coercion or source execution.
- Operations/sampling: reject unresolved piecewise calculus until boundary-aware
  semantics are specified; split known real piecewise switch points in plots.
- Tests/examples/docs: public positive/negative fixtures, domain boundaries,
  independent truth tables and numeric plot oracles; update current release docs.

## Verification

Run focused acceptance cases before implementation, then full pytest with plotting,
ruff format/check and strict mypy. Compare legacy result fixtures; check errors,
Unicode code-point spans, failed-definition rollback and independent sessions.
Review unknown conditions and nonreal ordering with separate read-only agents.
Export an actual piecewise plot through the existing host. No dependency changes.

## Decisions and progress

- `==` is equality; assignment and legacy solve keep `=`. Chains require `and`.
- Literals `true`/`false`; logic `not` > `and` > `or`, below comparisons.
- `piecewise(value, condition, ..., fallback)` requires an explicit fallback.
- Unknown conditions retain their predicates. Known inactive branches are skipped.
- Unresolved branches must be valid scalar expressions; no numeric truth coercion.
- Default symbols stay complex; ordered predicates constrain real-valued operands,
  and provably nonreal operands give located errors.
- Piecewise calculus is deferred: blindly choosing a branch derivative at a corner
  would misrepresent a classical derivative. This version explicitly rejects
  calculus/sums on expressions still containing Piecewise, including backend-created
  conditionals; ordinary transforms and substitution remain supported.

## Final verification, 2026-11-28

Version 0.5.0 on branch `feature/s2-conditions`; no dependency versions changed.
Initial acceptance run before implementation: 47 failed / 15 passed. Final suite
adds 100 condition/parser/workflow fixtures to the existing 936.

All commands below ran from `kernel/`:

| Command / check | Result |
| --- | --- |
| `uv sync --python 3.12 --extra plotting --offline` | Resolved 28 packages; lock metadata changes only the local project version |
| `uv run --extra plotting pytest -q --tb=short` | 1036 passed in 16.50 s |
| `uv run --extra plotting ruff format --check .` | 69 files already formatted |
| `uv run --extra plotting ruff check .` | All checks passed |
| `uv run --extra plotting mypy --strict .` | 58 source files clean |
| `uv run --extra plotting python -m benchmarks.compatibility --reference <v04-checkout>/kernel --cases ../docs/benchmarks/data/s1-legacy-compatibility.json --output ../docs/benchmarks/data/s2-legacy-compatibility.json` | 40 cases / 145 result lines, zero differences; stable source hashes |
| `uv run --extra plotting python -m benchmarks.conditions --samples 30 --warmups 5 --output ../docs/benchmarks/data/s2-conditions.json` | Local warm scenario p95 0.150–0.486 ms; excludes sampling/rendering/startup/I/O |
| `uv run --extra plotting python -m lemma_host examples/conditions.txt --output ../docs/examples/conditions.svg` | Genuine SVG and expected finite-sampling/unknown warnings |
| Same export with `--output ../docs/examples/conditions-preview.png` | Genuine PNG; visually inspected correct clipped curve |
| Parser malformed-input regression | 2000 deterministic token streams; only parsed statements or located InputError values |
| Two independent read-only reviewers | No remaining blockers; includes 117 independent exact public-API checks |
| Local Markdown destination audit | 299 destinations in 50 files; none missing |
| Final evidence hash audit | Performance and compatibility reports match the final core sources |

[Measured evidence](../benchmarks/s2-conditions.md) records scopes and reproduction.
Source code and existing goldens retain their roles; no raw evidence was rewritten.

## Limits and next packet

Status: first S2 slice delivered; complete S2 remains open.

Piecewise calculus/sums are deferred, including old backend-generated conditional
inputs. Stored-value substitution does not replay branch order, and simplification
can erase domain obligations. Regression examples and migration notes are in
[v0.5](../../kernel/specs/v0.5.md) and the [guide](../guides/conditions.md).

Next specify scoped assumptions/domain obligations, stable symbol identity,
capture and contradictions before broadening conditional solving. Precision,
strings/options, sets and local/module semantics remain separate packets.
