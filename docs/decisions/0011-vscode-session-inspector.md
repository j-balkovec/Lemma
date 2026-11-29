# 0011: Run programs in an explicit VS Code session inspector

Status: Accepted by owner direction, 2026-11-29.

The explicit-action-only execution policy below is superseded by [ADR 0013](0013-automatic-editor-runs.md). The Explorer inspector was replaced by the editor-group Infoview.

## Context

The editor-first direction in [ADR 0010](0010-editor-first-host.md) needs a
useful feedback loop, not syntax highlighting alone. The extension must let a
programmer inspect what a `.lemma` document computes without building or
compiling the extension between edits.

## Decision

- **Run the current buffer on explicit action.** `Lemma: Run File` evaluates
  the active, including unsaved, `.lemma` buffer from top to bottom in a fresh
  `lemma_math.Session`. Re-running recomputes from the beginning. Evaluation
  does not happen while typing; the inspector marks prior results stale when
  the source changes.
- **Keep execution in a trusted, bounded host.** Running requires Workspace
  Trust and uses the existing owned Python worker. Requests are limited to
  512 KiB and 10,000 lines; responses are limited to 2 MiB. The configurable
  execution deadline defaults to 15 seconds and is capped at 60 seconds. A
  deadline or protocol failure terminates the owned worker. The core still
  performs no I/O and never runs Python source.
- **Show source and computed state together.** The Explorer's Lemma Inspector
  lists each nonempty executed line, its source, named definition when present,
  rendered value or expression result, and located errors with suggestions.
  Selecting a line returns to that source location.
- **Render math locally.** Bundle KaTeX 0.19.1 inside the VSIX; do not load a
  renderer or fonts from the network. Render with KaTeX's trust disabled and
  retain the core's plain-text value as an accessible and failure fallback.
- [ADR 0012](0012-exact-calculation-only.md) removes the former visualization scope.

## Consequences

The worker's `run` protocol method is distinct from parse-only `analyze`.
Analysis continues to provide live editing diagnostics without evaluating
programs. A Run action evaluates the current whole document in memory and shows
the latest execution snapshot; it does not persist session state between runs.

This first panel does not add project/multi-file execution, a persistent REPL,
or automatic re-execution. The language and Python API
remain independent of VS Code.
