# VS Code extension UX review

Status: review and proposals, not implemented features. The extension-host exercise ran the editor tour, linear system, plotting and assumptions examples, plus an invalid expression, using the Run command in a real VS Code host. Results were checked through the extension API; the installed VSIX and rendered webview were not visually exercised in this environment. The findings below distinguish observed behavior from concrete scenarios inferred from the current UI.

## Top five, recommended order

1. **Guide interpreter repair** (S): the workspace had `lemma.pythonPath` pointing at `pyvenv.cfg`; running could not start Python. The new error action helps, but validate selections and explain the executable path, Python version and SymPy check before saving. Info-panel plan: no.
2. **Follow the cursor and show scope** (L): the editor tour produces eight result rows; finding the value relevant to the cursor requires scanning the whole run. Show the current line and in-scope definitions with links. Info-panel plan: yes.
3. **Show plots as images** (M/L): all four lines in the plotting example run, but plot values are textual summaries; the user cannot see a curve without the separate export workflow. Render bounded plot images in the panel. Info-panel plan: yes.
4. **Locate runtime errors in the editor** (M): an invalid expression returns an error row, but a long program requires searching the inspector for the relevant source. Add run-specific editor diagnostics and navigation, clearing or marking them stale after edits. Info-panel plan: partly, error display.
5. **Interrupt and explain long runs** (M/L): the whole run has a deadline and a second run is rejected while busy; an expensive expression gives no line-level progress or cancel control. Add cancellation and per-line progress/deadlines. Info-panel plan: yes, per-line deadlines and cancellation.

## First-run and setup

- **Interpreter selection is fragile** (S; not covered): choosing `pyvenv.cfg` instead of `.venv/bin/python` reproduces a startup failure. Probe the selected executable and SymPy before persisting it; include a copyable repair command appropriate to the environment.
- **Run discovery after an upgrade** (S; not covered): two different builds previously shared version 0.2.0, making an old install difficult to distinguish. Surface the installed version and a concise first-run checklist. Version 0.3.0 and installation guidance now address the immediate ambiguity.

## Running and feedback

- **Long execution is opaque** (M/L; covered in part): show the executing line, elapsed time and a cancel action. Keep explicit run unless the open decision changes.
- **Stale results need context** (S; partly covered): editing marks the entire previous snapshot stale, but a user comparing an edit with prior output has no indication of which lines changed. Consider highlighting the first changed line while preserving a clear stale label.

## Inspector and results display

- **The current view is a run log, not cursor scope** (L; covered): on the editor tour, results and definitions are mixed in source order. A cursor-following view with defining-line links would answer what is available at a given point.
- **Long values in a narrow Explorer** (M; partly covered): a matrix or long symbolic expression can require horizontal scrolling. Consider a resizable side-by-side presentation and compact/copyable text, while keeping the source visible.

## Errors and diagnostics

- **Runtime and parse errors use separate surfaces** (M; partly covered): `x^` produces an error result, whereas parse-only diagnostics appear in the editor. Align locations and distinguish diagnostics from the last run from current parser feedback.
- **Failure recovery should be specific** (S; not covered): missing Python and a selected configuration file both fail startup. Differentiate a non-executable path from missing SymPy and offer targeted instructions.

## Editing (completion/hover/snippets)

- **Incomplete function input needs discoverable examples** (S; not covered): signature help works for `f(x, `, but a first-time user may not know valid notation or domain declarations. Offer a few context-aware examples through completion or hover, without evaluating source.
- **Definitions captured eagerly can surprise edits** (M; partly covered): changing `a` in the tour changes `f` only on the next explicit run. Explain capture and stale state near the affected result rather than suggesting the old result is current.

## Plots

- **A plot result is not yet a visible plot** (M/L; covered): `plotting.txt` returns summaries only. Show static images, warnings and a plain-text fallback, with clear limits and no network dependency.

## Performance

- **Whole-file recomputation** (L; covered): editing the last line still runs every preceding line. Cache validated snapshots and restart at the first changed line, retaining revision and cancellation safeguards.
- **Large result lists** (M; not covered): every run replaces the full inspector DOM, so a long file may make the panel sluggish. Measure representative workloads before adding incremental rendering or virtualization.
