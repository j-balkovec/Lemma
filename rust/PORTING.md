# Rust port ledger

Owner delegation: 2026-11-27. The owner approved the complete port, dependencies,
parallel worktrees, and acceptance of ADRs without a separate approval pause.
Python remains the unchanged reference. A passing golden corpus alone is not a
claim that untranslated Python unit checks have been exercised in Rust.

## Plan and gates

1. Generate implementation-independent execution and AST goldens from Python,
   including explicit records of the six intentional L2 failures.
2. Freeze syntax, diagnostics, semantic values, backend and Session interfaces.
3. Port syntax independently while comparing PyO3/SymPy and existing Rust CASes.
4. Select the backend using fidelity, licence, distribution, then performance.
5. Port semantic evaluation, structured operations, capture, rendering and Session.
6. Integrate only green changes; run formatting, strict Clippy, Rust tests,
   conformance, Python pytest/ruff/mypy, gradient and performance checks.
7. Update architecture/ADRs/roadmap and record a reference switch-over proposal.

Each worker has a distinct branch and Git worktree; there are three concurrent
worker slots in addition to the orchestrator. Work beyond those slots is queued.

## Ownership and module map

| Python module / task | Rust destination | Owner | Status |
| --- | --- | --- | --- |
| AST/results/errors shared data | lemma-syntax types; lemma-core values/results | orchestrator | freezing |
| lexer/pratt/parser/forms/vocabulary | lemma-syntax | syntax worker | assigned |
| diagnostics | lemma-core diagnostics | orchestrator | pending |
| reference tests/examples | conformance | conformance worker | assigned |
| algebra options | rust/spikes | backend worker | assigned |
| values/evaluator/operations | lemma-core | orchestrator | pending decision |
| structured/arithmetic/indexing/linalg | lemma-core | queued | pending |
| templates/rendering/session | lemma-core | queued | pending |
| Rust conformance host/parser fuzz/perf/review | lemma-conformance/tests | queued | pending |

## Frozen interface

Syntax serializes tagged nodes using Python dataclass class names as `type`.
Every dataclass field, including optional spans, is retained. Position and Span
use original Unicode code points, one-based, with half-open ends. `Node` is the
closed AST enum; `Expr`, `Statement`, and `Operation` are semantic aliases.
`parse_line(&str, usize)` returns `Result<Statement, Diagnostic>`.
Diagnostics preserve message, line, column, suggestion, optional end and related
spans. Token offsets are code-point indices, and token kinds are closed enums.

The core exposes typed scalar/list/vector/matrix/function/solution values with
private backend handles; presentation strings are derived snapshots. `Session`
owns bindings and exposes evaluate, eval_line and run. Definitions commit only
after successful rendering. The Backend boundary exposes algebra operations and
opaque scalar values, never Python/CAS objects. No library I/O or stdout.

## Dependencies and decisions

- serde + serde_json (MIT OR Apache-2.0): stable AST/corpus interchange and host
  result comparison; never used to parse mathematical expressions.
- Backend dependencies are pending measured spike evidence.
- `target/` stays ignored because this checkout is on an iCloud-synced Desktop.
- Toolchain commands need elevated execution: the filesystem sandbox denies
  Homebrew and rustup locations; Rust 1.96.0 and uv 0.11.25 are installed.

## Conformance and validation

No measurements yet. The six known failures are preserved, not repaired.
Final counts and exact commands will be recorded here as they are run.

## Known divergences to fix later

The six L2 regressions in the roadmap remain part of reference behavior. Their
exact test identities and observed outcomes will be generated from the reference.

## Reference switch-over plan

Keep the Python implementation usable and intact. Switch host defaults only
after complete conformance, public-value tests, reproducible release packaging,
and explicit owner review of distribution limitations. Python is never turned
into a wrapper by this port.
