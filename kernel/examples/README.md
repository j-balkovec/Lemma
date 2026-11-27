# Executable language examples

These plain-text programs are evaluated by the reference tests through the public
Session API. The language file extension remains a separate product decision.

| Program | Covers |
| --- | --- |
| [neuron.txt](neuron.txt) | Sigmoid, squared error, cross entropy, reusable gradients, numeric substitution, and one loss-reducing update |
| [physics.txt](physics.txt) | Momentum, second derivatives, definite integration, and decay sensitivity |
| [statistics.txt](statistics.txt) | Gaussian likelihood gradients, curvature, and an infinite-bound normalization integral |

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
Lists, vectors, matrices, and batches belong to the next structured-math milestone.
