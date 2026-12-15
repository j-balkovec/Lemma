<div align="center">

<img src="branding/logo.png" alt="Lemma logo" width="148">

# Lemma

**A small language for writing math**

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)](docs/system_requirements.md)
[![SymPy](https://img.shields.io/badge/backend-SymPy-3B5526?logo=sympy&logoColor=white)](docs/decisions/0003-python-sympy-core.md)
[![Language v0.17](https://img.shields.io/badge/language-v0.17-C8B08A)](docs/specs/v0.17.md)
[![VS Code extension 0.9.1](https://img.shields.io/badge/VS%20Code-0.9.1-007ACC)](docs/guides/vscode.md)
[![uv](https://img.shields.io/badge/managed%20with-uv-DE5FE9?logo=uv&logoColor=white)](https://docs.astral.sh/uv/)
<br>
[![Status: pre-alpha](https://img.shields.io/badge/status-pre--alpha-C8B08A)](docs/roadmap.md)
[![mypy strict](https://img.shields.io/badge/mypy-strict-2A6DB2)](kernel/pyproject.toml)
[![ruff](https://img.shields.io/badge/lint-ruff-D7FF64?logo=ruff&logoColor=black)](kernel/pyproject.toml)

[VS Code](docs/guides/vscode.md) · [Language reference](docs/reference/index.md) · [Specifications](docs/README.md#specifications) · [Examples](docs/examples/) · [Roadmap](docs/roadmap.md)

</div>

---

Lemma is an experimental language for exact mathematical calculations. Write a
plain-text `.lemma` file in VS Code and see results as mathematics in the
cursor-following Infoview. The language uses Python and SymPy; it does not plot.

## Start in VS Code

Install Git, [uv](https://docs.astral.sh/uv/), Node.js 20 or newer, and VS Code
1.146 or newer. In a terminal, clone the repository and build the local extension:

```sh
git clone https://github.com/j-balkovec/Lemma.git
cd Lemma/kernel
uv sync --python 3.12
cd ../extensions/vscode
npm ci
npm run package
```

In VS Code, choose **Extensions: Install from VSIX…** and select
`Lemma/extensions/vscode/dist/lemma-math-0.9.1.vsix` from the cloned repository.
Reload VS Code if prompted. Open the cloned `Lemma` folder, trust the workspace,
and create a file named `hello.lemma` with these lines:

```lemma
x = 3 # => x = 3
x^2 + 1 # => 10
```

The Infoview opens beside the editor. Put the cursor on the second line to see
`10`. By default, trusted workspaces run the file automatically after a short
pause while typing. You can also use **Lemma: Run File** or the editor's play
button. Python 3.11+ is required; the extension bundles SymPy and mpmath. If Python cannot be found, choose **Lemma: Configure Python Interpreter**
and select `Lemma/kernel/.venv/bin/python` (on Windows,
`Lemma/kernel/.venv/Scripts/python.exe`). See the [VS Code guide](docs/guides/vscode.md).

Built-ins are case-sensitive and capitalized, such as `Sin` and `Integrate`.
Lowercase names such as `sin` are available for your own definitions. Programs
run from top to bottom in a fresh session; errors appear in the editor and
Infoview, and later lines can still run.

Learn more in the [language guide](docs/guides/language.md),
[reference](docs/reference/index.md), [v0.12 specification](docs/specs/v0.12.md),
and [roadmap](docs/roadmap.md). The [kernel README](kernel/README.md) describes
the Python API and development commands.
