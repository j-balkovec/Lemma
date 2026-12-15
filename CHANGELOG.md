# Changelog

Notable changes to Lemma, newest first. Dates are local (Europe/Vienna).
Git history has the full detail; this file is the readable summary.

## 2026-12-15: Extension editor assistance (unreleased)

- Show results inline after each run, check `# =>` result pins with an update quick fix and **Lemma: Update Result Pins**, and offer quick fixes for common diagnostics ([VS Code guide](docs/guides/vscode.md#results-and-fixes-in-the-editor)).

## 2026-12-02: Extension 0.9.1 portability

- Bundle locked SymPy and mpmath so a trusted workspace needs only Python 3.11+; discover Python outside the workspace and report the active SymPy source ([ADR 0017](docs/decisions/0017-portable-python-runtime.md)).

## 2026-12-01: v0.12 syntax coherence

- Make `Solve` and `DSolve` composable with solution sets and callable ODE solutions; use lowercase `infinity`, `LinSolve`, `AsRow`, `AsColumn`, and `@` for matrix products.
- Print requirements as relations and report located errors for specified syntax traps ([v0.12](docs/specs/v0.12.md), [ADR 0016](docs/decisions/0016-v012-syntax-rules.md)).

## 2026-12-01: v0.11 calculus and v0.10 structured algebra

- Deliver mixed and multivariable derivatives, certified finite polynomial systems and supported closed-form linear ODEs ([v0.11](docs/specs/v0.11.md); conflicting syntax is superseded by v0.12).
- Add conditional structured linear algebra, exact eigenvalues and eigenspaces, and certified `Rank`/`NullSpace`, including a bounded symbolic case split ([v0.10](docs/specs/v0.10.md)).

## 2026-11-30: Extension 0.7.1

- Fix LaTeX rendering of piecewise function definitions in the Infoview.

## 2026-11-30: Extension 0.7.0

- Enable on-type runs using per-line snapshot caching.

## 2026-11-30: v0.9 capitalization

- Built-ins use capitalized names, unreserved lowercase names belong to users, and the VS Code extension ships as 0.9.0.
- Automatic execution now defaults to on-type after the snapshot cache replaced the earlier on-save default.

## 2026-11-30: v0.8 specified

- Recorded the [v0.8 specification](docs/specs/v0.8.md), [syntax decision](docs/decisions/0014-v08-syntax.md), and [migration guide](docs/guides/migrating-to-v0.9.md); implementation remains pending.

## 2026-11-29: Editor-first pivot

### Direction

- **VS Code is the primary host** ([ADR 0010](docs/decisions/0010-editor-first-host.md)).
  The `.lemma` file is the program and the only source of truth; there is no
  hidden kernel state. The Lean 4 InfoView is the interaction model.
- **Jupyter and notebooks removed entirely.** Notebook spikes, plans and the
  kernel integration are gone; ADRs 0008 and 0009 are superseded.
- **Plotting removed; Lemma is for exact calculation only**
  ([ADR 0012](docs/decisions/0012-exact-calculation-only.md), language
  [v0.7](kernel/specs/v0.7.md)). `plot` is now an ordinary name. The sampler,
  the `lemma_host` package and the Matplotlib dependency were deleted
  (about 11,600 lines net).

### Extension (0.2.0 to 0.6.0)

- 0.2.0: explicit **Run File** and a session inspector with offline KaTeX
  ([ADR 0011](docs/decisions/0011-vscode-session-inspector.md)).
- 0.3.0: Run is discoverable (icon, `Cmd+Alt+Shift+L`); fixed a webview script
  that crashed on load, which made every run look silent.
- 0.4.0: plot support removed from the editor.
- 0.5.0: **Lemma Infoview**, a panel beside the editor that follows the cursor
  and shows the line result, bindings in scope (with shadowing) and all results.
  Lines carry **operation labels** derived from the AST (DERIVATIVE, SOLVE, ...).
- 0.6.0: **automatic runs** (`lemma.autoRun`: off / onSave / onType, default
  onSave; [ADR 0013](docs/decisions/0013-automatic-editor-runs.md)), run-state
  status bar item, runtime errors as `lemma-run` diagnostics, Explorer
  inspector removed.

### Kernel

- Run protocol returns per-line records with source revision hashes,
  operation labels and binding deltas.

### Repository

- Repo moved out of iCloud Desktop to `~/Dev/Lemma` after iCloud created
  conflict copies, including inside `.git`.
- Added a [UX review](docs/plans/extension-ux-review.md) and the
  [Infoview plan](docs/plans/info-panel.md).
