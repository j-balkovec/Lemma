# Agent operating manual

Read this file fully before every task. Also read [vision.md](vision.md) once per session, and [engineering.md](engineering.md) before writing code. The root [AGENTS.md](../AGENTS.md) points here; this is the canonical operating manual. Use the [documentation index](README.md) for navigation.

## Project in one paragraph

Lemma v0.17 is an exact-calculation language with whiteboard-style syntax. Its
Python/SymPy core returns typed values and located errors; plotting was removed
by [ADR 0012](decisions/0012-exact-calculation-only.md). VS Code is the primary
host: its cursor-following Infoview displays results and bindings, trusted
workspaces run automatically by default, and per-line snapshots reuse an unchanged
prefix. The extension bundles its locked SymPy and mpmath dependencies under
[ADR 0017](decisions/0017-portable-python-runtime.md); Python 3.11+ is required.

## Repo layout (update when it changes)

```
AGENTS.md            repository-wide entry point linking to this manual
.claude/skills/lemma/ agent skill for writing and checking .lemma programs
kernel/              the maintained language and optional host
  lemma_math/        lexer, Pratt parser, AST, evaluator, values, structured math, rendering, session
  lemma_tooling/     help catalog and bounded worker for parse-only analysis and explicit runs
  benchmarks/        reproducible calculation measurements
  specs/             language specs v0 through v0.7 and language-level decisions
  examples/          owner scratch programs; untracked and not run by tests
  tests/             the conformance suite
extensions/vscode/   native language providers, TextMate grammar, tests and VSIX build
docs/                vision, roadmap, architecture, engineering standards, this manual
  README.md          documentation navigation hub
  specs/             language specs v0.8 through v0.17
  decisions/         repository-level decisions (ADRs)
  plans/             proposed scientific-language delivery plan and acceptance gates
  research/          sourced physics/numerics and statistics research
    structured-math/ historical v0.3 research and backend probes
  guides/            user workflows and migration guides
  reference/         catalog-backed language reference
  examples/          maintained example programs, each run by the tests
  benchmarks/        readable performance/compatibility reports and methodology
    data/            preserved raw JSON evidence
reports/             dated historical audit reports
spikes/              isolated historical prototypes
branding/            saved logo artwork and design notes
```

## Commands

Run Python commands from `kernel/`. The editor commands below run from
`extensions/vscode/`. The extension-first host boundary is defined by [ADR 0010](decisions/0010-editor-first-host.md).

- Install dependencies: `uv sync --python 3.12`
- Tests: `uv run pytest`
- Format: `uv run ruff format .`
- Lint: `uv run ruff check .`
- Types: `uv run mypy --strict .`
- Examples only: `uv run pytest -q tests/test_workflows.py tests/test_structured_programs.py`
- Conditions benchmarks: `uv run python -m benchmarks.conditions --output ../docs/benchmarks/data/conditions-local.json`
- Assumptions benchmarks: `uv run python -m benchmarks.conditions --suite assumptions --output ../docs/benchmarks/data/assumptions-local.json`

From `extensions/vscode/`:

- Install locked development tools: `npm ci`
- Format: `npm run format`; check: `npm run format:check`
- Type check: `npm run build` (generates the payload/catalog), then `npm run check`
- Unit, real parser-worker and TextMate tests: `npm test`
- Real VS Code extension-host tests: `npm run test:vscode`
- Local VSIX: `npm run package`; output is `dist/lemma-math-0.9.1.vsix`
- Dependency audit: `npm audit`

Never publish the extension to Marketplace or push Git without an owner request.
Use the [VS Code guide](guides/vscode.md) for local installation. Test-editor
profiles, payloads, node_modules and VSIX files
are generated/ignored. Extension tests use an installed VS Code where available;
otherwise the test runner downloads a separate copy.

## Who owns what

- **Language agent (Codex):** the Lemma Math language and its implementation in `kernel/`, including every versioned spec in `kernel/specs/`.
- **Tooling agent (Claude by default; Codex for owner-directed editor work):** docs, packaging, CI, editor hosts and future tooling. Tooling does not change language behaviour; needed semantic changes go through the language specification.
- **Project owner:** decides direction, accepts ADRs, and approves language changes.

## How to work

1. **One task, one change.** Implement exactly what the task or spec asks. No drive-by refactors, no "while I was here" edits.
2. **Incremental.** Smallest working step first. Get it running end to end before generalizing.
3. **Minimal dependencies.** Do not add a Python dependency without stating why. SymPy is the core runtime dependency. Development tools need no runtime decision. Anything else needs an ADR.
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
- Never modify, rewrite or delete untracked user files under `kernel/examples/`; they are the owner's scratch work. Write new examples under `docs/examples/`.
- Consider a native extension, including Rust, only for a measured bottleneck. Require evidence of an end-to-end improvement and exact preservation of language results and diagnostics; see [ADR 0003](decisions/0003-python-sympy-core.md).
- S0 correctness fixes and the v0.5/v0.6 conditions and explicit-assumptions packets are delivered. S1 visualization is historical and was removed in [v0.7](../kernel/specs/v0.7.md). [v0.10](specs/v0.10.md) adds conditional structured algebra and limited certified case splits; [v0.11](specs/v0.11.md) adds calculus and certified systems; [v0.12](specs/v0.12.md) supersedes their conflicting syntax. [v0.13](specs/v0.13.md) adds bounded case arithmetic, [v0.14](specs/v0.14.md) adds bounded explicit precision, [v0.15](specs/v0.15.md) adds certified rational polynomial brackets, [v0.16](specs/v0.16.md) adds sampled trapezoids, and [v0.17](specs/v0.17.md) adds bounded mechanical quantities. Preserve retained requirements and reject unsupported consumers. General precision provenance, options, modules and remaining S3–S6 work remain proposals.

## Lessons learned

Append a line here every time an agent makes a mistake worth preventing.

- Before committing all work, identify iCloud conflict copies and keep owner-edited examples out of unrelated changes.
- Input syntax decisions live in the language specs. ADR 0002 made input plain ASCII; [LANGUAGE_DESIGN.md](../kernel/LANGUAGE_DESIGN.md) keeps ASCII for now but no longer as a permanent rule. Do not add Unicode or LaTeX input without a spec.
- Never clean up processes with `pkill -f <pattern>` or `killall`: the pattern matches unrelated programs. Kill exact PIDs, and make code under test reap its own children.
- The repository may live in an iCloud-synced folder, which marks new files hidden. Python skips hidden `.pth` files, so `kernel/` uses `package = false` and pytest's `pythonpath` instead of an editable install.
- Explicit SymPy `refine`/`ask` assumptions can still consult ambient contexts. Scope refinement uses fresh intrinsic-assumption symbols, simultaneous forward substitution that respects binders, and restoration of exact original identities; retain domain facts separately under ADR 0007.
- Hygienic diagnostic normalization must preserve real identifiers such as `_x`. Use impossible private spellings and normalize both Dummy and display-normalized Symbol spellings, including nested scopes; never replace a valid identifier globally in an error string.
- Editor ranges use original AST spans, including pasted aliases such as `θ`; canonical identifier length is not source width. Convert code-point positions to UTF-16 explicitly.
- A blocked kernel cannot reliably flush a readiness message through its own event loop. Interruption tests synchronize through an explicit test-only readiness marker before signaling the owned process.
- Preserve merge commits when updating a branch: use a plain merge or `git pull --rebase=merges`, and inspect conflict markers after resolving rebases.

- Check current versioned specifications as well as earlier ones: a later spec can supersede an earlier example or spelling without replacing its historical record.

## Syncing the Claude Project docs

The Claude Project copy was stale as of 2026-12-02, describing v0.6 with
plotting. The owner or Claude must resync it manually; agents in this workspace
cannot update that copy.
