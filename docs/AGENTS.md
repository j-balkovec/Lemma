# Agent operating manual

Read this file fully before every task. Also read [vision.md](vision.md) once per session, and [engineering.md](engineering.md) before writing code. The root [AGENTS.md](../AGENTS.md) points here; this is the canonical operating manual. Use the [documentation index](README.md) for navigation.

## Project in one paragraph

Lemma is a small math language with whiteboard-style syntax. Its pure Python core in `kernel/lemma_math/` uses SymPy for algebra and returns typed values and located errors. Python/SymPy is the maintained architecture ([ADR 0003](decisions/0003-python-sympy-core.md)). Plots are v0.4; S2 conditions are v0.5 and explicit scoped assumptions/conditional scalars are v0.6. Optional hosts provide Matplotlib exports, VS Code `.lemma` editing and standard Jupyter cell execution. [ADR 0008](decisions/0008-vscode-and-jupyter-hosts.md) owns the editor/notebook boundary.

## Repo layout (update when it changes)

```
AGENTS.md            repository-wide entry point linking to this manual
kernel/              the maintained language and optional host
  lemma_math/        lexer, Pratt parser, AST, evaluator, values, structured math, rendering, session
  lemma_host/        optional static plot renderer, isolated worker and export CLI
  lemma_tooling/     shared help catalog and bounded parse-only analysis worker
  lemma_jupyter/     optional standard Jupyter kernel and kernelspec installer
                     cell-local HTML/MathML/text presentation and saved-output repair
  benchmarks/        reproducible construction/sampling/rendering/CLI measurements
  specs/             all language specs (v0 through v0.6) and language-level decisions
  examples/          executable example programs, run by the tests
  tests/             the conformance suite
extensions/vscode/   native language providers, TextMate grammar, tests and VSIX build
docs/                vision, roadmap, architecture, engineering standards, this manual
  README.md          documentation navigation hub
  decisions/         repository-level decisions (ADRs)
  plans/             proposed scientific-language delivery plan and acceptance gates
  research/          sourced plotting, physics/numerics and statistics research
    structured-math/ historical v0.3 research and backend probes
  guides/            user workflows, including implemented v0.4 plotting
  benchmarks/        readable performance/compatibility reports and methodology
    data/            preserved raw JSON evidence
  examples/          generated example plot images
spikes/              isolated historical prototypes (see its README)
branding/            saved logo artwork and design notes
```

## Commands

Run Python commands from `kernel/`. The editor commands below run from
`extensions/vscode/`. New host commands are defined by [ADR 0008](decisions/0008-vscode-and-jupyter-hosts.md).

- Install dependencies: `uv sync --python 3.12`
- Tests: `uv run pytest`
- Format: `uv run ruff format .`
- Lint: `uv run ruff check .`
- Types: `uv run mypy --strict .`
- Examples only: `uv run pytest -q tests/test_workflows.py tests/test_structured_programs.py`
- Plot dependencies: `uv sync --python 3.12 --extra plotting`
- Full suite including rendering: `uv run --extra plotting pytest`
- Plot export: `uv run --extra plotting python -m lemma_host --expr 'plot(x^2)' --output square.svg`
- Plot example: `uv run --extra plotting python -m lemma_host examples/plotting.txt --output curves.svg`
- Plot benchmarks: `uv run --extra plotting python -m benchmarks.plotting --output ../docs/benchmarks/data/plotting-local.json` (use a new filename for new evidence)
- Conditions benchmarks: `uv run python -m benchmarks.conditions --output ../docs/benchmarks/data/conditions-local.json`
- Assumptions benchmarks: `uv run python -m benchmarks.conditions --suite assumptions --output ../docs/benchmarks/data/assumptions-local.json`
- All optional dependencies: `uv sync --python 3.12 --extra plotting --extra notebook`
- Complete host/core suite: `uv run --extra plotting --extra notebook pytest`
- Full format check: `uv run --extra plotting --extra notebook ruff format --check .`
- Full lint: `uv run --extra plotting --extra notebook ruff check .`
- Full types: `uv run --extra plotting --extra notebook mypy --strict .`
- Register the notebook kernel: `uv run --extra plotting --extra notebook python -m lemma_jupyter.install --user`

From `extensions/vscode/`:

- Install locked development tools: `npm ci`
- Format: `npm run format`; check: `npm run format:check`
- Type check: `npm run build` (generates the payload/catalog), then `npm run check`
- Unit, real parser-worker and TextMate tests: `npm test`
- Real VS Code extension-host tests: `npm run test:vscode`
- Visible notebook rendering: `npm run test:rendering` (isolated installed-editor window, loopback debugging port, actual image/MathML/text controls)
- Local VSIX: `npm run package`; output is `dist/lemma-math-0.2.0.vsix`
- Dependency audit: `npm audit`

Never publish the extension to Marketplace or push Git without an owner request.
Use the [setup guide](guides/vscode-notebooks.md) for local installation. Keep
`uv run --extra plotting --extra notebook` on full-host commands so uv retains
both optional extras. Test-editor profiles, payloads, node_modules and VSIX files
are generated/ignored. Extension tests use an installed VS Code where available;
otherwise the test runner downloads a separate copy.

From `kernel/`, repair saved output presentation without recomputation:
`uv run --extra plotting --extra notebook python -m lemma_jupyter.refresh --in-place PATH.ipynb`.
The command retains a temporary original backup. Notebook display directives
are host comments under [ADR 0009](decisions/0009-notebook-presentation.md):
`#% display auto/text/math` and `#% font-size 12..32`. They are cell-local.
The notebook extra includes optional latex2mathml; the pure core remains SymPy-only.

## Who owns what

- **Language agent (Codex):** the Lemma Math language and its implementation in `kernel/`, including every versioned spec in `kernel/specs/`.
- **Tooling agent (Claude by default; Codex for the owner-directed editor/notebook pivot):** docs, packaging, CI, plot/editor/notebook hosts and future terminal tooling. Tooling does not change language behaviour; needed semantic changes go through the language specification.
- **Project owner:** decides direction, accepts ADRs, and approves language changes.

## How to work

1. **One task, one change.** Implement exactly what the task or spec asks. No drive-by refactors, no "while I was here" edits.
2. **Incremental.** Smallest working step first. Get it running end to end before generalizing.
3. **Minimal dependencies.** Do not add a Python dependency without stating why. SymPy is the core runtime dependency; optional host rendering uses Matplotlib under [ADR 0005](decisions/0005-matplotlib-plot-host.md). Optional notebooks use ipykernel/nbformat under [ADR 0008](decisions/0008-vscode-and-jupyter-hosts.md). Development tools need no runtime decision. Anything else needs an ADR.
4. **Preserve behaviour.** Working programs keep working. Deliberate semantic changes get a new language version and a spec update.
5. **Specs are the contract.** Write the spec with examples first, then tests for its acceptance criteria, then code. Report which criteria pass.
6. **Respect the budgets** in [vision.md](vision.md). If a change risks them, say so.
7. **Non-goals are non-goals.** If a task seems to need something on the vision's non-goals list, stop and ask.
8. **When unsure, ask** instead of inventing an API, a syntax, or a command.

## Conventions

- Python 3.11+, full type hints, `mypy --strict`, `ruff` clean, `pytest`.
- The library never writes to stdout and keeps no global state; state lives on `Session`.
- Errors are values with a position and a suggestion, never crashes or stack traces.
- Changing behaviour described in a spec or ADR means updating that document in the same change.
- Consider a native extension, including Rust, only for a measured bottleneck. Require evidence of an end-to-end improvement and exact preservation of language results and diagnostics; see [ADR 0003](decisions/0003-python-sympy-core.md).
- S0/S1 and S2's conditions/explicit-assumptions packets are delivered. [v0.4](../kernel/specs/v0.4.md) and ADRs 0004/0005 own plotting; [v0.5](../kernel/specs/v0.5.md)/ADR 0006 own conditions; [v0.6](../kernel/specs/v0.6.md)/[ADR 0007](decisions/0007-scoped-assumptions.md) own explicit scopes and ConditionalValue. Retain requirements through every supported operation; reject unsupported consumers. Remaining solution sets, precision/options/modules, conditional calculus/collections and later stages are proposals.

## Lessons learned

Append a line here every time an agent makes a mistake worth preventing.

- Input syntax decisions live in the language specs. ADR 0002 made input plain ASCII; [LANGUAGE_DESIGN.md](../kernel/LANGUAGE_DESIGN.md) keeps ASCII for now but no longer as a permanent rule. Do not add Unicode or LaTeX input without a spec.
- Never clean up processes with `pkill -f <pattern>` or `killall`: the pattern matches unrelated programs. Kill exact PIDs, and make code under test reap its own children.
- The repository may live in an iCloud-synced folder, which marks new files hidden. Python skips hidden `.pth` files, so `kernel/` uses `package = false` and pytest's `pythonpath` instead of an editable install.
- Explicit SymPy `refine`/`ask` assumptions can still consult ambient contexts. Scope refinement uses fresh intrinsic-assumption symbols, simultaneous forward substitution that respects binders, and restoration of exact original identities; retain domain facts separately under ADR 0007.
- Hygienic diagnostic normalization must preserve real identifiers such as `_x`. Use impossible private spellings and normalize both Dummy and display-normalized Symbol spellings, including nested scopes; never replace a valid identifier globally in an error string.
- Editor ranges use original AST spans, including pasted aliases such as `θ`; canonical identifier length is not source width. Convert code-point positions to UTF-16 explicitly.
- A blocked kernel cannot reliably flush a readiness message through its own event loop. Interruption tests synchronize through an explicit test-only readiness marker before signaling the owned process.
- A valid image in a notebook MIME bundle does not prove it will be displayed. VS Code prefers LaTeX to PNG; plot outputs must offer PNG with plain-text fallback, while non-plot values retain LaTeX.
- Installing a new extension/kernelspec does not replace live Python processes. Verify the selected host version and actual output iframe, use versioned kernel labels, and keep restart separate from installation so live state is not discarded.
