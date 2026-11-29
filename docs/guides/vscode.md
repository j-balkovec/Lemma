# Lemma in VS Code

The VS Code extension is Lemma's primary user-facing host. It edits plain-text
`.lemma` programs, provides language help and diagnostics, and can explicitly
run the active buffer in a session inspector. Jupyter integration has been
shelved.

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
`extensions/vscode/dist/lemma-math-0.3.0.vsix`. Reload the window if asked.
This builds and installs locally; it does not publish to the Marketplace.

Open [editor-tour.lemma](../../kernel/examples/editor-tour.lemma). The extension
discovers `kernel/.venv` or `.venv` beneath the workspace. If needed, use
**Lemma: Configure Python Interpreter** to select Python with SymPy installed.
The packaged extension includes a generated copy of the maintained Python
sources, so another workspace does not need a Lemma checkout.

## Edit and run

- Syntax highlighting for Lemma notation, forms, structured operators,
  conditions, assumptions and comments.
- Completion for built-ins and definitions earlier in the current source file.
- Hover help, parameter hints, definition navigation and an outline.
- Live parser diagnostics with source locations and suggestions.
- Function parameters remain available while a function body is incomplete.

Analysis uses the reference parser and never evaluates calculations. Use
**Lemma: Run File** or the editor's Run button to evaluate the active buffer,
including unsaved edits. Each run starts from a fresh session, evaluates lines
top-to-bottom, and records values and errors in the inspector. It is an
interpreter run, not a build or compile cycle. Results are marked stale when
you edit the source; run again to refresh them.

Open **Lemma Inspector** in the Explorer sidebar, or use **Lemma: Focus
Inspector**. It shows each executed line, its definition and value, expression
results, and located errors with suggestions. Math is rendered locally with
KaTeX and has a plain-text fallback. Plot values currently display their
textual summary rather than an inline image.

Execution and Python analysis require Workspace Trust. Static highlighting and
built-in help remain available without it. The bounded worker limits source to
512 KiB and 10,000 lines, caps responses at 2 MiB, and uses the configurable
`lemma.executionTimeout` deadline (15 seconds by default).

`lemma.pythonPath`, `lemma.analysisDelay`, `lemma.analysisTimeout` and
`lemma.executionTimeout` are available in Settings. **Lemma: Restart Language
Service** restarts the Python worker after an environment change. Setup and
worker failures appear in the **Lemma Math** Output channel.

## Current limits

The inspector shows only the latest run of the current document. Each run
recomputes from a fresh session; there is no persistent REPL state, automatic
execution while typing, cross-file execution or inline plot image yet. The
language core and Python API remain usable independently of VS Code.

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
test runner downloads a separate copy. `LEMMA_TEST_PYTHON` can select an
interpreter used by subprocess tests.

The build copies the core and Python tooling into ignored payload directories
and bundles KaTeX and its fonts for offline rendering. The local VSIX is private
development packaging; Marketplace publication and public licensing remain
separate owner decisions.

<<<<<<< HEAD
## Notebooks

Lemma no longer ships or supports a Jupyter kernel. The previous implementation
and edited notebook examples are retained as historical material under
[`spikes/jupyter-notebooks`](../../spikes/jupyter-notebooks/README.md); they are
not part of current setup, testing or compatibility guarantees.
||||||| parent of 6816649 (Make running Lemma files discoverable)
The planned [info panel](../plans/info-panel.md) will follow the cursor and show
the scope at that line.
=======
The planned [info panel](../plans/info-panel.md) will follow the cursor and show
the scope at that line.

## Quick run

After upgrading, uninstall an older Lemma Math extension if necessary, install the
0.3.0 VSIX, and reload the VS Code window. Open a `.lemma` file in a trusted
workspace and click the **play button** at the top right of the editor, or press
**Cmd+Option+Shift+L** on macOS (**Ctrl+Alt+Shift+L** elsewhere). The Explorer
opens Lemma Inspector automatically with the results. If Python or SymPy is
unavailable, use **Configure Python** in the error notification and select an
interpreter with SymPy installed.
>>>>>>> 6816649 (Make running Lemma files discoverable)
