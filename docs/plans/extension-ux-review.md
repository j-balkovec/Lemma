# VS Code extension UX review

> Historical review: individual findings describe the state at the time of review. Python selection and portable dependencies have since changed under [ADR 0017](../decisions/0017-portable-python-runtime.md); see the [current backlog](todo.md) for open work.

Status: review and proposals, not implemented features. The extension-host exercise ran the editor tour, linear system and assumptions examples, plus an invalid expression, using the Run command in a real VS Code host. Results were checked through the extension API; the installed VSIX and rendered webview were not visually exercised in this environment. The findings below distinguish observed behavior from concrete scenarios inferred from the current UI.

## Top five, recommended order

1. **Guide interpreter repair** (S): the workspace had `lemma.pythonPath` pointing at `pyvenv.cfg`; running could not start Python. The new error action helps, but validate selections and explain the executable path, Python version and SymPy check before saving. Info-panel plan: no.
2. **Follow the cursor and show scope** (L; delivered in the editor-group Infoview): show the current line and in-scope definitions with links.
3. **Locate runtime errors in the editor** (M; delivered): run-specific diagnostics appear in the editor and clear on edits or a new run. Parser errors at the same span are not duplicated.
4. **Interrupt and explain long runs** (M/L): the whole run has a deadline and a second run is rejected while busy; an expensive expression gives no line-level progress or cancel control. Add cancellation and per-line progress/deadlines. Info-panel plan: yes, per-line deadlines and cancellation.

## First-run and setup

- **Interpreter selection is fragile** (S; not covered): choosing `pyvenv.cfg` instead of `.venv/bin/python` reproduces a startup failure. Probe the selected executable and SymPy before persisting it; include a copyable repair command appropriate to the environment.
- **Run discovery after an upgrade** (S; not covered): two different builds previously shared version 0.2.0, making an old install difficult to distinguish. Surface the installed version and a concise first-run checklist. Version 0.3.0 and installation guidance now address the immediate ambiguity.

## Running and feedback

- **Run access with a hidden editor title bar**: addressed by the clickable run-state item in the status bar.

- **Long execution is opaque** (M/L; covered in part): show the executing line, elapsed time and a cancel action. Automatic reruns now cancel the previous whole-file run; line-level progress remains future work.
- **Stale results need context** (S; partly covered): editing marks the entire previous snapshot stale, but a user comparing an edit with prior output has no indication of which lines changed. Consider highlighting the first changed line while preserving a clear stale label.

## Infoview and results display

- **The former view was a run log** (L; resolved): on the editor tour, results and definitions are mixed in source order. A cursor-following view with defining-line links would answer what is available at a given point.
- **Long values in a narrow panel** (M; partly covered): a matrix or long symbolic expression can require horizontal scrolling. Consider a resizable side-by-side presentation and compact/copyable text, while keeping the source visible.

## Errors and diagnostics

- **Runtime and parse errors use separate surfaces** (M; partly covered): `x^` produces an error result, whereas parse-only diagnostics appear in the editor. Align locations and distinguish diagnostics from the last run from current parser feedback.
- **Failure recovery should be specific** (S; not covered): missing Python and a selected configuration file both fail startup. Differentiate a non-executable path from missing SymPy and offer targeted instructions.

## Editing (completion/hover/snippets)

- **Incomplete function input needs discoverable examples** (S; not covered): signature help works for `f(x, `, but a first-time user may not know valid notation or domain declarations. Offer a few context-aware examples through completion or hover, without evaluating source.
- **Definitions captured eagerly can surprise edits** (M; partly covered): changing `a` in the tour changes `f` only on the next explicit run. Explain capture and stale state near the affected result rather than suggesting the old result is current.

## Performance

- **Whole-file recomputation** (L; covered): editing the last line still runs every preceding line. Cache validated snapshots and restart at the first changed line, retaining revision and cancellation safeguards.
- **Large result lists** (M; not covered): every run replaces the full inspector DOM, so a long file may make the panel sluggish. Measure representative workloads before adding incremental rendering or virtualization.

## v0.9 source-review follow-up

This follow-up is based on the extension source and the findings above, not a
visual usability test of the installed VS Code window. Items are proposals
unless marked delivered.

### First run and setup

1. **Guide the first run.** Replace the bare idle prompt with a short
   first-run path: open a sample `.lemma` file, explain Workspace Trust, check
   Python setup, then run the file. The current prompt is in
   [`extension.ts`](../../extensions/vscode/src/extension.ts#L278).
2. **Validate Python before saving it** (delivered). The picker checks the
   executable, Python version and SymPy before saving, reports the detected
   versions, and gives repair guidance on failure. See
   [`configurePython`](../../extensions/vscode/src/extension.ts#L919) and the
   observed failure in the setup findings above.

### Editing and help

3. **Fix declaration completions after `Assuming`** (delivered). The language's v0.9
   spelling is `Assuming`. Declaration suggestions such as `positive(x)` now
   appear in its declaration arguments, while lowercase `assuming` remains an
   ordinary user-defined name. See
   [`model.ts`](../../extensions/vscode/src/model.ts#L200) and
   [`model.test.ts`](../../extensions/vscode/src/test/unit/model.test.ts#L63).
4. **Surface examples in context.** Completion, hover and signature help
   already exist. Add short, relevant examples for assumptions, piecewise
   expressions, solving and structured values so users can learn valid forms
   without leaving the editor. See
   [`extension.ts`](../../extensions/vscode/src/extension.ts#L781).

### Running and feedback

5. **Add an explicit cancel action and useful progress.** The status bar shows
   that a run is active, and edits can cancel it, but there is no obvious
   cancel control or current-line/elapsed-time feedback. Add a visible cancel
   action and report meaningful progress. See
   [`extension.ts`](../../extensions/vscode/src/extension.ts#L210) and
   [`cancelRun`](../../extensions/vscode/src/extension.ts#L335).
6. **Expose automatic-run mode.** `onType` is the default, but changing among
   off, on-save and on-type requires finding the setting. Add a status-bar or
   Infoview control that displays and switches the current mode. See
   [`package.json`](../../extensions/vscode/package.json#L119).
7. **Make stale results more precise.** Any edit marks the previous snapshot
   stale. Identify the first changed line or which results no longer match,
   and style stale state as a warning rather than an error. See
   [`extension.ts`](../../extensions/vscode/src/extension.ts#L263) and
   [`inspector.css`](../../extensions/vscode/src/webview/inspector.css#L45).

### Infoview and results

8. **Improve long-value handling and copying.** Add copy-as-text/LaTeX and
   expandable or horizontally scrollable long values. The stylesheet defines
   overflow behavior for `.value`, but the renderer's math span does not
   currently apply that class. See
   [`infoview.ts`](../../extensions/vscode/src/webview/infoview.ts#L45) and
   [`inspector.css`](../../extensions/vscode/src/webview/inspector.css#L90).
9. **Make large result sets navigable.** Add search or filtering for bindings
   and results, with counts and compact grouping. Measure long files and
   consider incremental rendering or virtualization: each update currently
   replaces the entire Infoview DOM. See
   [`render`](../../extensions/vscode/src/webview/infoview.ts#L84) and the
   [`In scope` section](../../extensions/vscode/src/webview/infoview.ts#L107).

### Accessibility

10. **Announce dynamic state accessibly.** Add an `aria-live` region for run
    state, timeouts and new errors; give source-navigation controls descriptive
    accessible names and keep keyboard focus predictable. Math already has an
    accessible label, but status updates are ordinary text. See
    [`infoview.ts`](../../extensions/vscode/src/webview/infoview.ts#L90).

Recommended starting order: validate interpreter selection, fix the
`Assuming` completion regression, then add explicit run cancellation and
progress.
