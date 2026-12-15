# Lemma Math for VS Code

The Lemma Math extension is the primary user-facing host for Lemma. It provides
language support, a Run command and an Infoview for plain-text
`.lemma` programs. Editing analysis remains parse-only.

## Install locally

From the repository root:

```sh
cd kernel
uv sync --python 3.12
cd ../extensions/vscode
npm ci
npm run package
```

In VS Code, run **Extensions: Install from VSIX…** and select
`dist/lemma-math-0.9.1.vsix`. This creates a local package; it does not publish to
the Marketplace.

Open any `.lemma` file in a trusted folder. Install Python 3.11 or newer if it
is not already available. The extension finds Python on PATH and common macOS
install locations; **Lemma: Configure Python Interpreter** or `lemma.pythonPath`
selects an executable explicitly. A compatible environment SymPy is used when
available; otherwise the VSIX supplies SymPy and mpmath. The Infoview reports
which source and version were used. A workspace virtual environment is not
required and is used only when explicitly selected.

Built-in names are capitalized (for example, `Sin`, `Diff`, and `Integrate`).
Lowercase names belong to user definitions; old lowercase built-in spellings
are no longer aliases.

## Editing and running

- Syntax highlighting for definitions, derivatives, mathematical forms,
  structured operators, conditions, assumptions and comments.
- Completion for supported built-ins and earlier definitions in the source file.
- Hover help, parameter hints, definition navigation and document symbols.
- Live reference-parser diagnostics with source locations and suggestions.
- Local function parameters remain available while a function body is incomplete.

Source analysis never evaluates calculations. **Lemma: Run File** evaluates the
active buffer with fresh-session semantics and shows values and runtime
errors in the Infoview. It includes unsaved edits;
no build or compile step is needed when editing a Lemma program. Results become
stale when the source changes, and running again recomputes the document.

The Infoview opens beside the active Lemma editor and follows its cursor without
running the program again. It shows the line result, definitions in scope, and
all results. Use **Lemma: Open Infoview** to reopen it. Hover an operation tag
to see its source; select it or a defining-line link to navigate. A timed-out
whole-file run displays “Run timed out” and marks unfinished lines not run.
The Lemma status-bar item shows the run state and runs the file when clicked.
Runtime errors also appear as separate `lemma-run` editor diagnostics.

Execution and Python analysis require Workspace Trust. The worker enforces
source and output limits, and `lemma.executionTimeout` controls its deadline.
Highlighting and built-in help remain available without Workspace Trust.

`lemma.pythonPath`, `lemma.analysisDelay`, `lemma.analysisTimeout` and
`lemma.executionTimeout` are available in Settings. **Lemma: Restart Language Service** restarts the Python
worker after an environment change. Setup and worker failures appear in the
**Lemma Math** Output channel.

Each Run File action preserves fresh `lemma_math.Session` semantics, evaluates
lines in order and continues after a line error. The Infoview only shows the latest
run; it does not preserve a REPL session.
The core remains independent of VS Code.

## Development

From this directory:

```sh
npm ci
npm run format:check
npm test
npm run test:vscode
npm run package
```

`test:vscode` uses an isolated profile. Set `VSCODE_EXECUTABLE_PATH` to use a
particular executable; macOS detects the installed app, otherwise the test
runner downloads a separate copy. `LEMMA_TEST_PYTHON` can select an interpreter
for subprocess tests.

The build copies the core and Python worker into ignored payload directories,
uses `uv.lock` to bundle SymPy and mpmath with their license texts, and bundles
KaTeX and its fonts locally for offline rendering. Node and npm are
not needed to install or use the VSIX. Public licensing and Marketplace
distribution remain separate owner decisions.

The [info panel plan](../../docs/plans/info-panel.md) describes the next host milestone.

## Quick run

After upgrading, uninstall an older Lemma Math extension if necessary, install the
0.9.1 VSIX, and reload the VS Code window. Open a `.lemma` file in a trusted
workspace and click the **play button** at the top right of the editor, or press
**Cmd+Option+Shift+L** on macOS (**Ctrl+Alt+Shift+L** elsewhere). The Infoview shows the results beside the editor. If Python is unavailable, install Python 3.11+ or use **Configure Python**
in the error notification and select an interpreter.

## Automatic runs

In trusted workspaces `lemma.autoRun` defaults to `onType`. Set it to `off`
or `onSave`; `lemma.autoRunDelay` controls the on-type debounce (400 ms by
default). Run File remains available in all modes. A newer run cancels the
previous worker and the Infoview keeps its previous results while updating.

The worker caches the unchanged prefix of a document between completed runs.
Cancelling or timing out terminates the worker and discards its cache.

## Results and fixes in the editor

After a run, each value line shows its result faintly at the end of the line,
such as `⇒ 5/6`; hover the hint for the full text. Because a program runs in
source order, results before your first edit stay visible, and later lines show
no hint until the next run. Function definitions and pinned lines show no hint.
Set `lemma.inlineResults` to `false` to turn hints off, or use VS Code's
`editor.inlayHints.enabled` setting.

A comment of the form `code # => expected` after code pins that line's result,
as in the language reference. After each run, a pin whose expected text differs
from the result (ignoring extra spaces) is a warning; an error result is
compared as `!! message`. The **Update pin to the current result** quick fix
rewrites one pin, and an empty `# =>` is filled in the same way. **Lemma:
Update Result Pins** rewrites every mismatched pin from the latest run, if the
file has not changed since. Set `lemma.checkPins` to `false` to stop checking.

Quick fixes (the light bulb, or **Cmd+.** / **Ctrl+.**) repair common
diagnostics: `**` becomes `^`; `Pi`, `inf`, `True` and similar lookalikes take
the suggested spelling; `Log(x)` becomes `Ln(x)` or `Log(x, 10)`; `*` between
matrices or vectors becomes `@` or `.*`; a lowercase or misspelt built-in such
as `ln(2)` or `SIN(x)` is capitalized; and the reserved `i` used as an index is
renamed to a free name in that line.
