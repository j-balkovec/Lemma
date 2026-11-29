# VS Code editing and notebook implementation record

> Historical record only. The Jupyter integration described here has been
> removed and is not supported. [ADR 0010](../decisions/0010-editor-first-host.md)
> records the current extension-first direction.

Started 2026-11-28 under owner authorization to prioritize a usable VS Code
experience, then cell-at-a-time notebooks. Scientific language semantics remain
v0.6; remaining S2 solver work pauses behind this host milestone. The owner pushes.

## Deliverables and boundaries

1. A locally installable VSIX: `.lemma` language identity, TextMate highlighting,
   bracket/comment configuration, completions/snippets, hover/signature help,
   definition navigation, document symbols and live syntax diagnostics.
2. A standard Jupyter kernel for `.ipynb`: persistent per-kernel Session, explicit
   cell execution, text/LaTeX/PNG results, located errors, completion/inspection,
   interrupt/restart and a runnable example notebook.
3. Setup/help commands and guides, accepted host ADR, required checks and evidence.

The pure core never imports VS Code/Jupyter or performs I/O. Python host packages
own source analysis, JSON transport and notebook execution. Editor analysis parses
without evaluating programs. Native VS Code providers avoid a second language
parser or mandatory LSP server dependency. Source-order notebook intelligence is
distinct from the kernel's actual execution order.

## Implementation map

- `extensions/vscode/`: TypeScript extension, TextMate grammar, language config,
  generated catalog, packaged Python payload, tests and VSIX build.
- `kernel/lemma_tooling/`: shared help catalog and bounded parse-only JSON worker.
- `kernel/lemma_jupyter/`: optional Jupyter adapter and kernelspec installer.
- `kernel/tests/`: real parser/host and Jupyter protocol regressions.
- `kernel/examples/`: a `.lemma` tour and standard example notebook.
- `docs/`: setup, cell-state policy, completed scope and follow-up decisions.

## Packaging, trust and state

The VSIX includes a generated copy of maintained Python sources, not a maintained
fork. It uses a selected Python environment containing SymPy; notebook support
additionally needs optional ipykernel and plotting extras. Spawn executables with
argument arrays, no shell. Background Python analysis requires Workspace Trust.
Use isolated Python launchers and fixed bundle paths rather than importing source
from the document's directory. Analysis requests have source/output/time limits.

Notebook cells execute in request order and retain earlier successful definitions,
including successful lines before a later cell error. Stop a cell at its first
error. Editing/rerunning a cell does not automatically replay later cells; restart
and Run All is the reliable recomputation path for eager captured definitions.
Interrupts never invent a successful result; kernel restart clears Session state.

## Dependencies and proof

Core dependency versions stay fixed. Optional notebook dependencies earn their
role in [ADR 0008](../decisions/0008-vscode-and-jupyter-hosts.md). TypeScript,
VS Code/Node types, vsce, test-electron, TextMate and Oniguruma are development
tools, with pinned Prettier for formatting; the extension runtime uses VS Code
APIs and Node's standard library.

Run existing Python gates, tooling/notebook tests through real subprocesses and
Jupyter messages, TypeScript strict compilation, Node/TextMate tests, actual
extension-host provider tests, VSIX packaging and local installation when available.
Do not call unrun UI checks passed. Never publish to Marketplace or push Git.

## Delivered and verified, 2026-11-28

Status: both host milestones delivered locally. Core language files are unchanged
from the v0.6 baseline. No new mathematical language version is introduced.

| Gate | Exact command / procedure | Result |
| --- | --- | --- |
| Python formatting | From `kernel/`: `uv run --extra plotting --extra notebook ruff format --check .` | 88 files formatted |
| Python lint | `uv run --extra plotting --extra notebook ruff check .` | Passed |
| Python strict types | `uv run --extra plotting --extra notebook mypy --strict .` | 76 source files, no issues |
| Complete Python suite | `uv run --extra plotting --extra notebook pytest -q` | 1,157 passed in 22.01 s |
| Core-only environment | Set `UV_PROJECT_ENVIRONMENT` to a separate temporary environment, then `uv run --locked mypy --strict .` and `uv run --locked pytest -q` | Types passed; 1,142 passed, 12 skipped in 6.45 s; optional Jupyter/plot packages absent |
| Extension format | From `extensions/vscode/`: `npm run format:check` | Passed |
| TypeScript strict types | `npm run check` | Passed |
| Node/parser-worker/TextMate tests | `npm test` | 10 passed |
| Real VS Code host | `npm run test:vscode` | Exit 0 on installed VS Code 1.148.0, isolated profile |
| Dependency audit | `npm audit` | Zero vulnerabilities |
| Local package | `npm run package` | 53 files, 94,209 bytes |
| Local extension installation | VS Code CLI `--install-extension extensions/vscode/dist/lemma-math-0.1.0.vsix`, then `--list-extensions --show-versions` | `lemma-math.lemma-math@0.1.0` installed |
| Kernel registration | `kernel/.venv/bin/python -I <installed-extension>/python/lemma_jupyter/install.py --user` | Registered Lemma Math using the installed VSIX payload |
| Installed notebook smoke | Real Jupyter client, user kernelspec, unrelated temporary cwd, execute every example code cell | Six cells, 12 rich results, one PNG, all successful |
| Compatibility review | `git diff --name-only -- kernel/lemma_math` and `git diff --check` | No core changes; no whitespace errors |

The Python suite includes 25 new host tests: parse-only analysis and malformed
protocols; persistent/captured/independent state; first-error stopping; silent
execution; format-valid example execution; actual PNG bytes; real Jupyter
completion/inspection; rejected Python user expressions; and controlled
interruption/restart. An interruption test initially waited for buffered IOPub
output and failed in the full suite. It now synchronizes through a test-only
readiness file before sending the signal; the complete suite above passed after
that fix. Production code has no probe token or special test execution path.

Real editor assertions cover completion, active signature parameter, hover,
definitions, outline symbols, original-width pasted aliases, UTF-16 emoji error
ranges, local parameters in incomplete function bodies, standard notebook
creation/metadata and completion from preceding notebook cells. The frontend
kernel-picker click-through was not manually exercised; actual execution was
verified through standard Jupyter messages and the installed kernelspec.

The VSIX payload was byte-compared against every maintained `.py`/`.json` file
in its four Python packages. It contains no node_modules, test files or Python
caches. Package SHA-256 for this local build:
`85e36253278f2034213c1e81a5a8ea2092564d6bc881c58efe4a927721acb697`.
The first test-runner download was removed after detecting the installed app,
avoiding a duplicate 1 GiB VS Code tree on the synced Desktop.

Environment: macOS arm64, Python 3.12.13, SymPy 1.14.0, Matplotlib 3.11.2,
ipykernel 7.4.0, nbformat 5.11.1, Node 26.13.0, npm 11.20.0, TypeScript 7.0.2.
Installed kernelspec: `~/Library/Jupyter/kernels/lemma`; its interpreter is this
checkout's `kernel/.venv/bin/python`, and its launcher is in the installed
extension. Refresh registration after moving either one.

## Follow-ups and decision consequences

- Start with real derivations in the delivered editor/notebook workflow. Capture
  observed friction before adding more host architecture.
- Maintain one reference parser/help catalog; do not grow an independent
  TypeScript semantic evaluator. Full LSP support is a separate portability step.
- Preserve explicit cell execution and eager capture. Dependency tracking or
  reactive recomputation needs a separate user-visible contract.
- Runtime domain/shape errors still require execution. Editing diagnostics do
  not promise semantic or numerical validation.
- macOS is verified locally. Windows/Linux installs, remote/virtual workspaces,
  frontend-specific rich rendering and a public release/license are follow-ups.
- Existing scalar performance gates passed in the full suite. No new guarantee
  is made for arbitrary symbolic computation or hard cancellation of every CAS call.
- The next mathematical packet remains conditional solution/result sets under
  ADR 0007; this host pivot does not complete the rest of S2. Git push and
  Marketplace publication remain owner actions.

## v0.1.1 plot display correction and advanced example

The owner reported that `plot(f(x),x,-3,3)` displayed a summary instead of a
graph. Their saved notebook contains a valid PNG alongside a LaTeX summary.
[VS Code's default MIME ordering](https://github.com/microsoft/vscode/blob/main/src/vs/workbench/contrib/notebook/common/notebookCommon.ts#L46)
prefers LaTeX to PNG, so verifying image bytes alone missed the actual display
choice. The host will emit PNG with a plain-text fallback for plots, retaining
LaTeX for other mathematical values. Core presentations remain unchanged.

Scope: notebook host MIME selection, runtime/protocol regression tests, a new
damped-oscillator notebook with exact initial-condition solving, residual/energy
checks, several graphs and parameter sensitivity, and the corresponding guide
and patch release. Verify the example against independent analytical values,
execute all its cells through real Jupyter, rebuild/install the VSIX and refresh
the kernelspec. Preserve the owner's modified getting-started notebook and all
running kernel state; adopting the patch requires a deliberate kernel restart.

Delivered locally as host/extension **0.1.1**; language semantics remain v0.6.
The two new MIME regressions failed before the fix and passed afterward. Final
verification on 2026-11-28:

- From `kernel/`, `uv run --extra plotting --extra notebook pytest -q`:
  **1,159 passed in 24.98 s**. This includes all eleven advanced-example cells,
  four PNG outputs, exact matrix/initial-value/ODE/energy identities, independent
  numerical state/energy checks and a central finite-difference sensitivity oracle.
- `uv run --extra plotting --extra notebook ruff format --check .`: 88 files
  formatted; `uv run --extra plotting --extra notebook ruff check .`: passed;
  `uv run --extra plotting --extra notebook mypy --strict .`: 76 sources clean.
- From `extensions/vscode/`, `npm run format:check`, `npm run check`, `npm test`,
  `npm run test:vscode`, `npm audit` and `npm run package`: passed; ten Node tests,
  real VS Code host exit 0, zero audit vulnerabilities.
- VS Code CLI installed `dist/lemma-math-0.1.1.vsix`; the installed payload's
  `lemma_jupyter/install.py --user` refreshed registration. A fresh, owned kernel
  reported implementation 0.1.1 and executed the advanced notebook from an unrelated
  temporary directory: **11 successful cells, four PNGs, zero competing LaTeX
  plot summaries**. The comparison graph was visually inspected as a PNG.
- The 53-file VSIX is **94,507 bytes**, SHA-256
  `b8bebf9e1afca3efba2ad0e6b43a9483d70133c0a040a22751ba378f1e239187`.
  Every packaged Python/JSON file matches maintained source; no node_modules,
  test outputs or Python caches are included. Core source is unchanged.

Reload VS Code, select Lemma Math again, then restart and rerun the notebook.
Existing sessions retain loaded 0.1.0 code; saved results retain old MIME bundles
until execution replaces them. The owner's existing getting-started notebook
changes are preserved and excluded from the agent's commits.
