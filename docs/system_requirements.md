# System requirements

| Requirement | Version | Used for |
|---|---|---|
| Python | 3.11+ (developed on 3.12) | The language core |
| [uv](https://docs.astral.sh/uv/) | any recent | Environments, the lockfile, running tests |
| SymPy | 1.14+, below 2 | The algebra backend, the only runtime dependency |

Development tools, installed by `uv sync`: pytest, ruff, mypy.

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
