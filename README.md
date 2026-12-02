# Lemma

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
