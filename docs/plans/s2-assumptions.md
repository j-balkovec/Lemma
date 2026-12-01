Historical record. Superseded by v0.9 and ADR 0012. Not current syntax or instructions.

# S2 scoped assumptions and retained domains

Started 2026-11-28 under owner authorization to continue the roadmap and document
completed work and consequences. The owner will handle Git pushes.

## Scope and strategy

Implement the [v0.6 contract](../../kernel/specs/v0.6.md) and
[ADR 0007](../decisions/0007-scoped-assumptions.md). Add `assuming(expr, real(x),
positive(y), ...)` with a flat ConditionalValue wrapper. Preserve explicit facts
through arithmetic, Boolean logic, scalar calls, transforms, substitution and
plots; unknown requirements remain visible and false requirements are errors.

Use fresh intrinsic-assumption symbols locally, restoring canonical originals on
exit. No `ask`, `refine`, global assumption context, new CAS or new dependency.
Existing unconditional values retain their types and presentation.

## Files and boundary audit

- AST/forms/lexer: scoped declaration syntax, one new reserved word, no backend imports.
- Values/exports/rendering: immutable DomainAssumption and ConditionalValue, visible
  guards including guard-only free names; normal outer result APIs remain.
- New assumptions adapter: normalize/check facts, scoped substitution, restore
  identities and lift payloads without nested wrappers.
- Evaluator/templates: explicit unwrap/lift/rewrap; eager capture, protected names,
  simultaneous fact/payload substitutions, lexical binder shadowing.
- Operations/session: lift transforms; reject unsupported conditional calculus,
  equations and structured operations rather than erase requirements.
- Plot capture/sampler: infer names from guards, enforce real domains at each
  sample, reject discrete integer-domain line plots and conditional bounds.
- Tests/examples/docs/benchmarks: independent domain oracles, contradictions,
  capture/substitution, ambient-context isolation, plot samples and legacy outputs.

## Validation and delivery

Write acceptance fixtures before implementation and demonstrate missing behavior.
Run full pytest with plotting, format/lint and strict mypy, targeted independent
review, sampled comparison against v0.5 and a real host export. Record command
results and measurements. Commit locally; do not push.

## Decisions affecting later work

- Conditional results become a first-class public value; future solver/numerical
  result metadata must compose with explicit guards rather than replace them.
- This packet retains **explicit** assuming facts; it does not reconstruct every
  historical algebraic domain hole or change unwrapped v0.5 predicates.
- Conditional calculus/solve and integer plotting require separate semantics.
- Named assumption properties are contextual declarations, preserving existing
  user functions named `positive`, `real`, etc.; only `assuming` is newly reserved.

## Delivered behavior and review findings

Version 0.6.0 implements the scope/conditional-value contract. No dependency
versions changed; the lockfile changes only the local project version. Existing
unconditioned numeric structures and outer Session result APIs remain unchanged.

Independent review found diagnostic normalization could rename a legitimate `_x`
and then miss display-normalized private names. Private symbols now have impossible
source spellings, both display variants normalize safely, and exact regressions
cover raw/nested/compound scoped indices and actual underscore identifiers.
The reviewer verified the fixes and found no remaining correctness blockers.

## Final verification, 2026-11-28

Initial acceptance run before implementation: 39 failed / 17 passed. The final
suite adds 96 scoped-domain/parser/workflow fixtures to the existing 1036.
Commands ran from `kernel/`, with Python 3.12.13 on macOS ARM64:

| Command / check | Result |
| --- | --- |
| `uv sync --python 3.12 --extra plotting --offline` | 28 packages resolved; only project-version lock metadata changed |
| `uv run --extra plotting pytest -q --tb=short` | 1132 passed in 16.42 s |
| `uv run --extra plotting ruff format --check .` | 74 files already formatted |
| `uv run --extra plotting ruff check .` | All checks passed |
| `uv run --extra plotting mypy --strict .` | 62 source files clean |
| `uv run --extra plotting python -m benchmarks.compatibility --reference <v05-checkout>/kernel --cases ../docs/benchmarks/data/s2-assumptions-cases.json --output ../docs/benchmarks/data/s2-assumptions-compatibility.json` | 51 programs / 196 public result lines, zero differences; stable core hashes |
| `uv run --extra plotting python -m benchmarks.conditions --suite assumptions --samples 30 --warmups 5 --output ../docs/benchmarks/data/s2-assumptions.json` | Warm scenario p95 0.250–0.468 ms; excludes sampling/rendering/startup/I/O |
| `uv run --extra plotting python -m lemma_host examples/assumptions.txt --output ../docs/examples/assumptions.svg` | Genuine SVG; explicit positive-domain/unknown-coverage warnings |
| Same host command with `--output ../docs/examples/assumptions-preview.png` | Genuine PNG; visually inspected correct positive-only curve |
| Independent read-only correctness review | No remaining blockers after two diagnostic fixes; guard, capture, identity and unsupported-consumer paths checked |
| Local Markdown destination audit | 347 destinations in 55 files; none missing |
| Evidence fingerprint audit | Timing harness/core and compatibility hashes match the final sources |

[Evidence and reproduction](../benchmarks/s2-assumptions.md) preserve exact programs,
timing samples, environment and fingerprints. Existing raw reports were not rewritten.

## Current status and next decisions

Status: S2's explicit scoped-assumptions packet delivered; complete S2 remains open.
See the [guide](../guides/assumptions.md) for supported workflows and limits.

Next specify conditional solution/result sets with finite, empty, infinite and
unresolved outcomes. Such results must retain DomainAssumption values, stable
symbol identities and their own solver/status metadata. Existing solve/linsolve
must keep rejecting unsupported conditioned input until that contract is delivered.
Precision/options/modules and conditional calculus/structured/discrete semantics
remain separate packets. All work is committed locally; the owner handles pushing.
