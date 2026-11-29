# Lemma Math for VS Code

The Lemma Math extension is the primary user-facing host for Lemma. It provides
language support, an explicit Run command and a session inspector for plain-text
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
`dist/lemma-math-0.5.0.vsix`. This creates a local package; it does not publish to
the Marketplace.

Open `kernel/examples/editor-tour.lemma`. The extension discovers `kernel/.venv`
or `.venv` beneath the workspace. Otherwise, use **Lemma: Configure Python
Interpreter** and select Python with SymPy installed. The VSIX contains a
generated copy of the maintained Python sources, so another workspace does not
need a Lemma checkout.

## Editing and running

- Syntax highlighting for definitions, derivatives, mathematical forms,
  structured operators, conditions, assumptions and comments.
- Completion for supported built-ins and earlier definitions in the source file.
- Hover help, parameter hints, definition navigation and document symbols.
- Live reference-parser diagnostics with source locations and suggestions.
- Local function parameters remain available while a function body is incomplete.

Source analysis never evaluates calculations. **Lemma: Run File** evaluates the
active buffer from the top in a fresh session and shows values and runtime
errors in the **Lemma Inspector** view in Explorer. It includes unsaved edits;
no build or compile step is needed when editing a Lemma program. Results become
stale when the source changes, and running again recomputes the document.

The inspector shows each executed source line, named definitions and their
values, expression results, and errors with suggestions. Mathematical values
are rendered with KaTeX bundled in the VSIX; plain text remains available.

The Infoview opens beside the active Lemma editor and follows its cursor without
running the program again. It shows the line result, definitions in scope, and
all results. Use **Lemma: Open Infoview** to reopen it. Hover an operation tag
to see its source; select it or a defining-line link to navigate. A timed-out
whole-file run displays “Run timed out” and marks its lines not run.
The Lemma status-bar item shows the run state and runs the file when clicked.
Runtime errors also appear as separate `lemma-run` editor diagnostics.

Execution and Python analysis require Workspace Trust. The worker enforces
source and output limits, and `lemma.executionTimeout` controls its deadline.
Highlighting and built-in help remain available without Workspace Trust.

`lemma.pythonPath`, `lemma.analysisDelay`, `lemma.analysisTimeout` and
`lemma.executionTimeout` are available in Settings. **Lemma: Focus Inspector**
opens the side view. **Lemma: Restart Language Service** restarts the Python
worker after an environment change. Setup and worker failures appear in the
**Lemma Math** Output channel.

Each Run File action starts from a fresh `lemma_math.Session`, evaluates lines
in order and continues after a line error. The inspector only shows the latest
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

The build copies the core and Python worker into ignored payload directories
and bundles KaTeX and its fonts locally for offline rendering. Node and npm are
not needed to install or use the VSIX. Public licensing and Marketplace
distribution remain separate owner decisions.

The [info panel plan](../../docs/plans/info-panel.md) describes the next host milestone.

## Quick run

After upgrading, uninstall an older Lemma Math extension if necessary, install the
0.5.0 VSIX, and reload the VS Code window. Open a `.lemma` file in a trusted
workspace and click the **play button** at the top right of the editor, or press
**Cmd+Option+Shift+L** on macOS (**Ctrl+Alt+Shift+L** elsewhere). The Explorer
shows the results in the Infoview. If Python or SymPy is
unavailable, use **Configure Python** in the error notification and select an
interpreter with SymPy installed.

## Automatic runs

In trusted workspaces `lemma.autoRun` defaults to `onSave`. Set it to `off`
or `onType`; `lemma.autoRunDelay` controls the on-type debounce (400 ms by
default). Run File remains available in all modes. A newer run cancels the
previous worker and the Infoview keeps its previous results while updating.
