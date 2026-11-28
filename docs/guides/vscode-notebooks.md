# VS Code and notebooks

Lemma's local VS Code extension edits `.lemma` source files. Its optional Jupyter
kernel executes standard `.ipynb` cells using the same v0.6 Python/SymPy core.
[ADR 0008](../decisions/0008-vscode-and-jupyter-hosts.md) records the boundaries;
the [implementation record](../plans/vscode-notebooks.md) records verification.

## Install locally

From the repository root, prepare Python and build the VSIX:

```sh
cd kernel
uv sync --python 3.12 --extra plotting --extra notebook
cd ../extensions/vscode
npm ci
npm run package
```

In VS Code, run **Extensions: Install from VSIX…** and select
`extensions/vscode/dist/lemma-math-0.2.0.vsix`. Reload an existing window if asked.
The build uses Node 22+; using an already built VSIX needs no npm installation.
This is local/private distribution; it does not publish to Marketplace.

Open [editor-tour.lemma](../../kernel/examples/editor-tour.lemma). The extension
discovers `kernel/.venv` or `.venv` beneath the workspace. If necessary run
**Lemma: Configure Python Interpreter**, selecting Python with SymPy installed.
The bundled language files are generated from the maintained source at build
time, so editing elsewhere does not require copying the repository.

## Editing and help

Highlighting covers definitions, derivatives, mathematical forms, structured
operators, conditions, constants, comments and the supported pasted aliases.
Use completion for supported builtin names and preceding definitions; hover,
parameter hints, Go to Definition and the Outline view expose the same symbols.
Local function parameters remain available while a body is incomplete.

Live errors use the actual Python parser, including its suggestions. Analysis
never evaluates calculations: shape, domain and other runtime errors appear on
execution. Definition results are therefore not predicted while typing. Builtin
help and highlighting work without Workspace Trust; launching the Python worker
requires a trusted workspace. Python locations are converted from original
code-point columns to editor UTF-16 ranges, including emoji before an error.

`lemma.pythonPath`, `lemma.analysisDelay` and `lemma.analysisTimeout` are available
in Settings. **Lemma: Restart Language Service** resets the parse worker after an
environment change. The **Lemma Math** Output channel reports setup failures.

## Execute cells

1. Install or enable Microsoft's **Jupyter** extension in VS Code.
2. Run **Lemma: Install or Refresh Notebook Kernel**. It registers a user-level
   Jupyter kernel using the selected Python environment and the installed payload.
3. Open [getting-started.ipynb](../../kernel/examples/notebooks/getting-started.ipynb),
   or run **Lemma: New Notebook**.
4. Choose **Select Kernel → Jupyter Kernel → Lemma Math (notebook 0.2.0)**. Refresh the picker or
   reload the window if its list is cached.
5. Press **Shift+Enter** to run one cell. Definitions persist for the next cell.

**Lemma: Open File as Notebook** creates an unsaved notebook from the current
source without executing it. A line beginning `# %%` starts another code cell.
Save notebooks with `.ipynb`; `.txt` is not globally reassociated with Lemma.

The interpreter needs ipykernel and SymPy; plots additionally need Matplotlib.
The setup command above installs them all. Direct registration is also available
from the kernel directory:

```sh
uv run --extra plotting --extra notebook python -m lemma_jupyter.install --user
```

Without `--user` the installer uses the active environment; `--prefix PATH`
selects a particular installation. Registration stores absolute interpreter and
launcher paths. Refresh it after moving the repository or changing an extension
version whose old payload was removed. An unrelated kernel named `lemma` is not
overwritten; choose another prefix in that case.

After upgrading the extension, refresh registration, reload VS Code, select
**Lemma Math (notebook 0.2.0)** again, and restart the kernel before rerunning cells. An already
running kernel keeps its loaded implementation until restarted; existing saved
outputs also keep their old MIME representations until rerun.

## State, results and errors

Each kernel has one Session, and separate kernels have separate state. The host
emits self-contained HTML: left-aligned equations rendered as native MathML,
scrollable long expressions, readable text for function definitions, and inline
PNG plots. **Text** and **LaTeX** disclosure controls provide alternatives.
Standard text/LaTeX/PNG MIME representations remain available to other frontends.
Plots have no competing LaTeX summary. Conversion failures fall back to text;
they never turn a valid calculation into an error or discard domain requirements.
A cell stops on its first error and preserves earlier successful definitions.
Errors show the cell's one-based line/column and a suggestion, without a Python
stack trace. Silent execution updates state but emits no results or plot images.

Definitions capture eagerly. If one cell defines `a=3` and `f(x)=x+a`, another
cell changing `a=9` leaves `f(2)` equal to 5. Rerun the function definition to
capture the new value. Editing a cell does not replay dependent cells: **Restart
Kernel**, then **Run All**, recomputes from source order and clears stale state.
The editor follows preceding source lines/cells; kernel completion follows
executed bindings. These views can differ after out-of-order execution.

Use standard **Interrupt** and **Restart Kernel** controls. Interruption retains
previously completed definitions; restart clears them. Some backend calls can
delay interruption, so this is not a hard resource guarantee for arbitrary CAS
work. Cells have 1 MiB/10,000-line source, 16-plot and 24 MiB output limits.
Python source, shell commands and IPython magics are not Lemma syntax.

## Choose the presentation for one cell

Automatic mode uses mathematics for scalar/structured results and readable text
for function definitions. Add a host comment at the top of a cell to choose:

```text
#% display text
f(x)=x^2+3*x
f'(x)
```

Or request mathematics with a larger font:

```text
#% display math
#% font-size 20
integrate x^2 dx
```

`auto`, `text`, `math` and the alias `latex` are accepted display modes; font size
is 12–32 px. Settings apply only to that cell. Plots remain images in text mode.
These are host comments, not new mathematical functions or precision settings.
Invalid directives are reported before the cell runs.

To show a function's computed symbolic formula, evaluate a call such as `q(t)`
on its own line with an unbound symbolic `t`. The display does not silently call
functions merely to preview a definition; generic functions may need actual
argument shapes first.

To repair existing saved outputs without recomputing their values, from `kernel/`:

```sh
uv run --extra plotting --extra notebook python -m lemma_jupyter.refresh --in-place examples/notebooks/getting-started.ipynb
```

The command retains the original file in a temporary backup and reports its path.
Source, cell IDs, execution counts, existing text and PNG bytes are preserved.
Reopen the saved notebook if the editor has cached its old outputs. Save any
unsaved edits first. Future execution needs the current kernel: the picker name
includes its notebook-host version, and legacy plot bundles trigger an upgrade
notification. Merely installing a VSIX does not change a live Python process.

## A more advanced example

[damped-oscillator.ipynb](../../kernel/examples/notebooks/damped-oscillator.ipynb)
works through exact initial-condition solving with a matrix, prime derivatives,
an ODE residual, energy dissipation, four graphs, a damping comparison and
symbolic parameter sensitivity. Its eleven code cells run from top to bottom
using the same kernel. The tests check exact identities plus independently
computed numerical values and finite-difference sensitivity. This is a verified
analytical candidate for a particular model, not a general numerical ODE solver.

## Current scope

The v0.2 host provides editing, explicit display modes and cell execution. Runtime shape/domain inference
while typing, full LSP interoperability, debugger support, automatically reactive
notebooks and interactive plot widgets remain follow-ups. The example notebook
ships without stored results; execute its cells to produce them locally.
