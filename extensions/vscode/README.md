# Lemma Math for VS Code

The Lemma Math extension is the primary user-facing host for Lemma. It provides
language support for plain-text `.lemma` programs. The current extension handles
editing and parse-only analysis; direct execution and a variables/session view
are planned.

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
`dist/lemma-math-0.2.0.vsix`. This creates a local package; it does not publish to
the Marketplace.

Open `kernel/examples/editor-tour.lemma`. The extension discovers `kernel/.venv`
or `.venv` beneath the workspace. Otherwise, use **Lemma: Configure Python
Interpreter** and select Python with SymPy installed. The VSIX contains a
generated copy of the maintained Python sources, so another workspace does not
need a Lemma checkout.

## Editing

- Syntax highlighting for definitions, derivatives, mathematical forms,
  structured operators, conditions, assumptions and comments.
- Completion for supported built-ins and earlier definitions in the source file.
- Hover help, parameter hints, definition navigation and document symbols.
- Live reference-parser diagnostics with source locations and suggestions.
- Local function parameters remain available while a function body is incomplete.

Source analysis never evaluates calculations. Shape, domain and other runtime
errors require execution, which the current extension does not yet provide.
Analysis requires Workspace Trust; highlighting and built-in help remain
available without it.

`lemma.pythonPath`, `lemma.analysisDelay` and `lemma.analysisTimeout` are
available in Settings. **Lemma: Restart Language Service** restarts the
parse-only worker after an environment change. Setup failures appear in the
**Lemma Math** Output channel.

## Planned interaction

The target workflow pairs the standard source editor with a Lemma session panel.
The panel should show executed variables and functions, their definitions and
source locations, and their mathematical values. It must distinguish source
definitions from values that have actually been executed.

The session lifecycle, execution/reset behavior and local mathematical renderer
remain open design questions. The implementation should reuse the Python/SymPy
core and keep a plain-text presentation available. `plot(...)` will remain a
language value; the host can render it as an image and offer export.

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

The build copies the core and parse-only tooling into ignored payload
directories. Runtime npm dependencies are unnecessary. Public licensing and
Marketplace distribution remain separate owner decisions.

## Notebook support

Lemma no longer ships or supports a Jupyter kernel. Historical examples are
preserved under [`spikes/jupyter-notebooks`](../../spikes/jupyter-notebooks/README.md);
they are not maintained or tested.
