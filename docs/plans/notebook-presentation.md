# Notebook presentation implementation record

> Historical record only. Notebook presentation support has been retired.
> [ADR 0010](../decisions/0010-editor-first-host.md) records the current
> extension-first direction.

Owner-authorized follow-up, 2026-11-28. The requested surface is output beneath
notebook cells. No new language semantics or plotting arguments are needed.

1. Add host-only HTML/MathML presentation, cell-local auto/text/math options and
   guarded conversion under [ADR 0009](../decisions/0009-notebook-presentation.md).
2. Publish host 0.2.0 with a versioned kernel picker label and legacy-output
   detection. Do not stop the owner's live kernels or discard their state.
3. Add saved-output migration that preserves all user source/state metadata and
   image bytes; use it to repair the two existing example notebook outputs.
4. Verify HTML in the actual VS Code output iframe with a development-only
   Playwright client and the installed editor, plus real Jupyter messages,
   both example workflows and all existing quality gates.
5. Build/install the VSIX, refresh registration, document controls and record
   exact evidence. Exclude the owner's existing notebook edits from commits.

Implementation ownership: task lead. New files live in `lemma_jupyter/` for
presentation/migration and `extensions/vscode/` for frontend verification; the
pure `lemma_math/` source remains unchanged. Main risks are conversion coverage,
HTML sanitization, render size limits and preserving live/saved notebook state.
