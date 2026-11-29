# Lemma in VS Code

The VS Code extension is Lemma's primary user-facing host. It edits plain-text
`.lemma` programs and provides language help and diagnostics. Direct execution
and a session/variables panel are planned; they are not available in the current
extension. Jupyter integration has been shelved.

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
`extensions/vscode/dist/lemma-math-0.2.0.vsix`. Reload the window if asked.
This builds and installs locally; it does not publish to the Marketplace.

Open [editor-tour.lemma](../../kernel/examples/editor-tour.lemma). The extension
discovers `kernel/.venv` or `.venv` beneath the workspace. If needed, use
**Lemma: Configure Python Interpreter** to select Python with SymPy installed.
The packaged extension includes a generated copy of the maintained Python
sources, so another workspace does not need a Lemma checkout.

## Editing support

- Syntax highlighting for Lemma notation, forms, structured operators,
  conditions, assumptions and comments.
- Completion for built-ins and definitions earlier in the current source file.
- Hover help, parameter hints, definition navigation and an outline.
- Live parser diagnostics with source locations and suggestions.
- Function parameters remain available while a function body is incomplete.

Analysis uses the reference parser and does not evaluate calculations. Shape,
domain and other runtime errors require execution; the extension does not yet
provide an execution command or variable inspector. Python analysis requires
Workspace Trust. Static highlighting and built-in help remain available without
it.

`lemma.pythonPath`, `lemma.analysisDelay` and `lemma.analysisTimeout` are
available in Settings. **Lemma: Restart Language Service** restarts the
parse-only worker after an environment change. Setup failures appear in the
**Lemma Math** Output channel.

## Product direction

The intended workflow keeps `.lemma` text in the standard editor and adds a
session panel beside it. That panel should make executed variables and functions,
their definitions and source locations, and their mathematical values easy to
inspect. It must distinguish what the current source defines from what has
actually executed. The session lifecycle, direct execution flow and local
mathematical renderer are still to be designed and validated together.

`plot(...)` already returns a mathematical plot value in the language. A future
VS Code host can render it as an image and offer export without adding file or
UI side effects to the language.

## Development

From `extensions/vscode/`:

```sh
npm ci
npm run format:check
npm test
npm run test:vscode
npm run package
```

`test:vscode` uses an isolated profile. Set `VSCODE_EXECUTABLE_PATH` to use a
particular VS Code executable; macOS detects the installed app, otherwise the
test runner downloads a separate copy. `LEMMA_TEST_PYTHON` can select the
interpreter used by subprocess tests.

The build copies the core and parse-only tooling into ignored payload
directories. The extension has no runtime npm dependencies. The local VSIX is
private development packaging; Marketplace publication and public licensing
remain separate owner decisions.

## Notebooks

Lemma no longer ships or supports a Jupyter kernel. The previous implementation
and edited notebook examples are retained as historical material under
[`spikes/jupyter-notebooks`](../../spikes/jupyter-notebooks/README.md); they are
not part of current setup, testing or compatibility guarantees.
