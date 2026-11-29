# System requirements

| Requirement                      | Version                   | Used for                                              |
| -------------------------------- | ------------------------- | ----------------------------------------------------- |
| Python                           | 3.11+ (developed on 3.12) | The language core                                     |
| [uv](https://docs.astral.sh/uv/) | any recent                | Environments, the lockfile, running tests             |
| SymPy                            | 1.14+, below 2            | The algebra backend, the only core runtime dependency |

Development tools, installed by `uv sync`: pytest, ruff, mypy.

Optional plotting: `uv sync --extra plotting` adds Matplotlib 3.10+ below 4 and
its locked transitive dependencies. No GUI toolkit is needed for PNG/SVG export.
The pure language/sampler remains usable with SymPy alone. See
[ADR 0005](decisions/0005-matplotlib-plot-host.md) for dependency/license evidence
and the [plotting guide](guides/plotting.md) for commands, cache and platform limits.

## VS Code extension

- VS Code **1.146+** and the local Lemma Math VSIX provide `.lemma` editing.
  A selected Python environment with SymPy supplies reference-parser analysis
  and explicit program execution through the session inspector.
- Node **22+** and npm are needed to build/test the VSIX from source, not to
  install or use it. The VSIX bundles KaTeX and its fonts for offline math
  rendering; users do not need Node or internet access at runtime.

See the [VS Code guide](guides/vscode.md), [ADR 0010](decisions/0010-editor-first-host.md)
and [ADR 0011](decisions/0011-vscode-session-inspector.md) for scope and
direction.

Python and SymPy are the chosen runtime architecture
([ADR 0003](decisions/0003-python-sympy-core.md)). Packaging and future hosts use
this core; native acceleration is considered only after profiling and benchmarks
demonstrate a benefit.

## Setup

```sh
brew install uv          # or see the uv docs for other platforms
cd kernel
uv sync --python 3.12
uv run pytest
```

## Notes

- `kernel/` is not installed as a package (`package = false`); pytest adds it to the import path. Run commands from `kernel/`, or set `PYTHONPATH=kernel` when importing `lemma_math` elsewhere.
- On macOS, folders synced by iCloud (such as `~/Desktop`) can mark files hidden, and Python ignores hidden `.pth` files. That is why there is no editable install.
- The library has no platform-specific code; it runs wherever Python and SymPy do.
