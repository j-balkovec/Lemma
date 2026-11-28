# Executable language examples

These plain-text programs are evaluated by the reference tests through the public
Session API. New editor source files use `.lemma` under
[ADR 0008](../../docs/decisions/0008-vscode-and-jupyter-hosts.md); existing `.txt`
programs remain valid and are not globally reassociated in VS Code.

| Program | Covers |
| --- | --- |
| [neuron.txt](neuron.txt) | Sigmoid, squared error, cross entropy, reusable gradients, numeric substitution, and one loss-reducing update |
| [physics.txt](physics.txt) | Momentum, second derivatives, definite integration, and decay sensitivity |
| [statistics.txt](statistics.txt) | Gaussian likelihood gradients, curvature, and an infinite-bound normalization integral |
| [multi_input_neuron.txt](multi_input_neuron.txt) | Vector inputs and an independently checked gradient update |
| [batch_loss.txt](batch_loss.txt) | Matrix/vector prediction, reductions and a batch update |
| [linear_system.txt](linear_system.txt) | Exact solves, matrix right-hand sides and residuals |
| [plotting.txt](plotting.txt) | Direct/function/multiple scalar curves and optional SVG/PNG export |
| [conditions.txt](conditions.txt) | Predicates, guarded reciprocal, clipping, exact boundaries and a piecewise plot |
| [assumptions.txt](assumptions.txt) | Scoped domains, guarded constant results, numeric discharge and a restricted-domain plot |
| [editor-tour.lemma](editor-tour.lemma) | VS Code editing and `# %%` cell boundaries for conversion to a notebook |
| [getting-started.ipynb](notebooks/getting-started.ipynb) | Standard Jupyter cells, retained state, eager capture, exact math and a visible plot |
| [damped-oscillator.ipynb](notebooks/damped-oscillator.ipynb) | Exact initial-condition matrix solve, ODE/energy residuals, four plots, damping comparison and symbolic parameter sensitivity |

Run the reference checks from the kernel directory:

```sh
uv run pytest -q tests/test_workflows.py --tb=short
```

The neuron tests independently implement the objective using Python's math module,
compare both weight and bias gradients to central finite differences, and verify
the chosen parameter update. The selected small learning rate lowers that example's
loss; this is not a guarantee for arbitrary objectives or learning rates.

Physics examples use positive mass values; the Gaussian likelihood examples use
positive scale values. These are input choices, not new implicit domain assumptions.
Lists, vectors, matrices and batches are supported by v0.3. Plotting is v0.4:

```sh
uv sync --extra plotting
uv run --extra plotting python -m lemma_host examples/plotting.txt --output curves.svg
```

See the [plotting guide](../../docs/guides/plotting.md) for capture, domains and
sampling warnings, and [conditions guide](../../docs/guides/conditions.md) for
the v0.5 first S2 slice and its limits.
The [assumptions guide](../../docs/guides/assumptions.md) covers v0.6's explicit
requirements and their propagation through calculations and plots.

Notebook setup and execution are covered by the
[VS Code/notebook guide](../../docs/guides/vscode-notebooks.md). The notebook test
validates the formats and executes every code cell through the notebook host.
The advanced oscillator checks also compare independent analytical values and
a central finite-difference sensitivity estimate.
