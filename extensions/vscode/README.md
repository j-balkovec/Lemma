# Lemma Math for VS Code

Edit `.lemma` files and run mathematical cells in standard `.ipynb` notebooks.
The language core is Python/SymPy; this extension keeps editor work outside it.

## Quick start in the Lemma repository

Prepare the Python environment:

```sh
cd kernel
uv sync --python 3.12 --extra plotting --extra notebook
```

Install the local VSIX using **Extensions: Install from VSIX…**. Reload an existing
window if VS Code requests it. Open `kernel/examples/editor-tour.lemma`.

The extension discovers `kernel/.venv` or `.venv` in the workspace. Otherwise run
**Lemma: Configure Python Interpreter** and choose an interpreter with SymPy.
The VSIX includes generated copies of the maintained Lemma sources; another
workspace does not need its own copy of the language implementation.

## Editing

- Syntax highlighting for definitions, functions/primes, math forms, constants,
  scientific notation, structured operators, conditions, assumptions and comments.
- Completions/snippets for supported names and preceding definitions.
- Hover help, parameter hints, definition navigation and document symbols.
- Live reference-parser syntax diagnostics and reserved-definition checks.
- Local parameters remain available while a function body is incomplete.

Source analysis never evaluates your calculations. Shape/domain/runtime errors
appear when you execute a cell. IntelliSense follows preceding source lines and
notebook cells, while notebook completion reflects what you have actually run.
Workspace Trust is required before launching the Python analysis host; highlighting
and builtin help remain available without it.

## Run one notebook cell at a time

1. Install Microsoft's **Jupyter** extension.
2. Run **Lemma: Install or Refresh Notebook Kernel**. It registers a user-level
   Jupyter kernelspec pointing to the selected Python environment and this payload.
3. Run **Lemma: New Notebook**, or open `kernel/examples/notebooks/getting-started.ipynb`.
4. Choose **Select Kernel → Jupyter Kernel → Lemma Math**. If cached results hide
   a newly registered kernel, refresh the picker or reload the window.
5. Run a cell with **Shift+Enter**. Definitions persist for the next cell.

The selected interpreter needs `ipykernel` for notebooks and Matplotlib for graphs,
in addition to SymPy. The repository command above installs all of them. You can
also register directly from `kernel/`:

```sh
uv run --extra plotting --extra notebook python -m lemma_jupyter.install --user
```

The installer defaults to the active Python environment when called without
`--user`; `--prefix PATH` selects another destination. Refresh kernel registration
after moving the source/bundle or upgrading an extension whose old payload is removed.

**Lemma: Open File as Notebook** copies the current source into a new notebook.
Lines beginning `# %%` split it into code cells; this does not execute anything.

```text
# %% First cell
a=3
f(x)=x^2+a*x
# %% Next cell
f(2)
f'(x)
# %% A graph
plot(f(x),x,-3,3)
```

Cell outputs use left-aligned HTML/MathML, scrollable long equations and inline
PNG plots. **Text** and **LaTeX** disclosure controls expose alternatives.
Automatic mode uses readable text for function definitions. Add `#% display text`
or `#% display math` at the top of a cell; `#% font-size 20` adjusts math size
(12–32 px). Controls apply only to that cell; plots stay graphical. Existing
text/LaTeX/PNG MIME fallbacks remain available. A cell stops at its first error and retains
earlier successful definitions. Restart clears state. Editing a previous cell
does not replay later cells: restart and Run All to recompute in source order.
Interrupt uses standard Jupyter controls; it is not a hard resource guarantee for
every possible CAS call. Python code, shell commands and IPython magics are not
part of Lemma.

After an extension upgrade, refresh the kernel registration, reload VS Code,
select **Lemma Math (notebook 0.2.0)**, then restart the kernel and rerun cells to use the
updated payload. Existing saved outputs retain their old representation until rerun.
For a longer workflow, open `kernel/examples/notebooks/damped-oscillator.ipynb`:
exact initial-condition solving, derivatives, equation/energy checks, four plots,
damping comparisons and parameter sensitivity.

## Development

From this extension directory:

```sh
npm ci
npm run format:check
npm test
npm run test:vscode
npm run test:rendering
npm run package
```

`test:vscode` uses a separate profile and extension directory. Set
`VSCODE_EXECUTABLE_PATH` to use a particular VS Code executable; macOS detects the
installed app, otherwise the official test runner downloads a test copy.
`LEMMA_TEST_PYTHON` can select a Python interpreter for the Node subprocess tests.

The build copies the core/host Python files and catalog into ignored payload
directories. Runtime npm dependencies are unnecessary. `dist/lemma-math-0.2.0.vsix`
is the local installable package. This release is local/private and does not
publish to Marketplace or decide the project's public distribution license.

`test:rendering` uses the installed editor and a loopback-only debugging port to
check actual images, native math layout and text controls in its notebook iframe.
It runs in an isolated profile and never attaches to the user's editor or kernel.
Saved outputs can be repaired without recomputation using the command in the
[notebook guide](../../docs/guides/vscode-notebooks.md).
