Historical record. Superseded by v0.9 and ADR 0012. Not current syntax or instructions.

# Repository organization

Scope: documentation and reference-material cleanup requested 2026-11-28, after
S0/S1. S2 implementation is a separate task.

## Changes

- Add a root agent entry point that links to the canonical operating manual.
- Keep all versioned language specifications in `kernel/specs/`, including v0.
- Group historical structured-math research under `docs/research/structured-math/`.
- Separate benchmark JSON evidence in `docs/benchmarks/data/` from readable reports.
- Add indexes for docs, specifications, research, benchmarks, branding and spikes.
- Update links, repository maps and reproduction commands; remove the redundant
  kernel ignore file and ignored Finder metadata.

Keep production packages, tests, executable examples, lockfiles and generated
plot assets at their current paths. Preserve the original prototype and all raw
evidence. No runtime types, dependencies or language behavior change.

## Verification

Check local Markdown destinations and stale paths, compare moved evidence bytes
and production-source hashes with the starting commit, run the complete Python
suite with plotting plus formatter/linter/strict types, and obtain an independent
navigation review. Keep the working tree clean with a focused commit.

## Verification results

Completed 2026-11-28 on branch `chore/repository-organization`. From `kernel/`:

| Command / check | Result |
| --- | --- |
| `uv run --extra plotting pytest -q --tb=short` | 936 passed in 15.86 s |
| `uv run --extra plotting ruff format --check .` | 63 files already formatted |
| `uv run --extra plotting ruff check .` | All checks passed |
| `uv run --extra plotting mypy --strict .` | 53 source files clean |
| Local Markdown destination audit | 256 destinations in 45 files; none missing |
| Before/after SHA-256 audit | All 62 production/config/example files unchanged; all five moved JSON evidence files byte-identical |
| Independent navigation review | No blockers; moved links, root agent delegation, historical scope and inherited ignore rules checked |

Historical absolute paths inside JSON and the original spike's spec-name comment
retain their original provenance. Current documentation and replay commands use
the new paths. Existing generated plots and public package paths are unchanged.

## Next feature packet

S2 starts with a relation/Boolean/piecewise contract: operator precedence, explicit
unknown predicates, real/complex comparisons, branch evaluation and eager capture.
Specify boundaries and error/output fixtures before implementation. This is the
first slice of the [scientific-language plan](scientific-language.md), not all of
S2 at once.
