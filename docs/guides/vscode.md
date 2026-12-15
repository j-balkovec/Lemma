# Lemma in VS Code

The VS Code extension is Lemma's primary user-facing host. It edits plain-text
`.lemma` programs, provides language help and diagnostics, and runs the active
buffer in the Infoview. For syntax and examples, start with the
[language reference](../reference/index.md).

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
`extensions/vscode/dist/lemma-math-0.9.1.vsix`. Reload the window if asked.
This builds and installs locally; it does not publish to the Marketplace.

Open any `.lemma` file in a trusted folder. Install Python 3.11 or newer if it
is not available. The extension searches PATH and common macOS installations;
it does not execute a workspace interpreter unless explicitly configured. Use
**Lemma: Configure Python Interpreter** or `lemma.pythonPath` to select an
executable. The picker checks the Python version before saving. A compatible
SymPy and mpmath in that environment are used; otherwise the bundled pair is
used. The Infoview reports the SymPy version and source after a run. No
workspace virtual environment or separate SymPy installation is required.

## Edit and run

- Syntax highlighting for Lemma notation, forms, structured operators,
  conditions, assumptions and comments.
- Completion for built-ins and definitions earlier in the current source file.
- Hover help, parameter hints, definition navigation and an outline.
- Live parser diagnostics with source locations and suggestions.
- Function parameters remain available while a function body is incomplete.

Analysis uses the reference parser and never evaluates calculations. Use
**Lemma: Run File** or the editor's Run button to evaluate the active buffer,
including unsaved edits. Each run preserves fresh-session semantics, evaluates
lines in source order, and records values and errors in the Infoview. It is an
interpreter run, not a build or compile cycle. Results are marked stale when
you edit the source; automatic or manual execution refreshes them.

The **Lemma Infoview** opens beside a Lemma editor automatically. Use **Lemma:
Open Infoview** to reopen it. It follows the active Lemma editor's cursor,
showing the current result, bindings in scope and a collapsible list of all
results. Hover an operation label to see its source; select it or a defining
line to navigate. A timed-out run retains completed streamed results and marks
unfinished lines not run.

The Lemma status-bar item shows the run state and runs the file when clicked,
including when the editor title bar is hidden.
Runtime errors also appear as `lemma-run` editor diagnostics, separate from
parse diagnostics. They are cleared on edits and replaced by the next run.

Execution and Python analysis require Workspace Trust. Static highlighting and
built-in help remain available without it. The bounded worker limits source to
512 KiB and 10,000 lines, caps responses at 2 MiB, and uses the configurable
`lemma.executionTimeout` deadline (15 seconds by default).

`lemma.pythonPath`, `lemma.analysisDelay`, `lemma.analysisTimeout` and
`lemma.executionTimeout` are available in Settings. Set `lemma.lineTimeout`
to a positive number of milliseconds to limit each physical line; its default
of `0` disables the per-line deadline. The whole-run deadline still applies.
On either timeout completed results remain visible, unfinished lines are marked
not run, and the worker and its cache are discarded. **Lemma: Restart Language
Service** restarts the Python worker after an environment change. Setup and
worker failures appear in the **Lemma Math** Output channel.

## Current limits

The worker derives operation labels from the outermost parsed operation. A
definition whose value is an operation includes its target in the label.

| Source form | Label |
| --- | --- |
| Value definition / function definition | DEFINITION / FUNCTION |
| Prime, `Diff`, `d/dx` | DERIVATIVE |
| `Integrate`, `Limit`, `Sum` | INTEGRAL, LIMIT, SUM |
| `Solve`, `LinSolve` | SOLVE, LINEAR SOLVE |
| `Simplify`, `Expand`, `Factor` | SIMPLIFY, EXPAND, FACTOR |
| `Approx` | APPROXIMATE |
| `At`, `Assuming` | SUBSTITUTE, ASSUMING |
| Other expressions | EVALUATE |

The Infoview shows only the latest run of the current document. Each run
recomputes from a fresh session; there is no persistent REPL state or cross-file execution yet. The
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

The build copies the core and Python tooling into ignored payload directories,
bundles locked SymPy and mpmath with their licenses, and bundles KaTeX and its
fonts for offline rendering. The local VSIX is private
development packaging; Marketplace publication and public licensing remain
separate owner decisions.

## Quick run

After upgrading, uninstall an older Lemma Math extension if necessary, install the
0.9.1 VSIX, and reload the VS Code window. Open a `.lemma` file in a trusted
workspace and click the **play button** at the top right of the editor, or press
**Cmd+Option+Shift+L** on macOS (**Ctrl+Alt+Shift+L** elsewhere). The Infoview
shows the results. If Python is unavailable, install Python 3.11+ or use **Configure Python**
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
