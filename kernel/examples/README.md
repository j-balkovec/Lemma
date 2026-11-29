# Executable language examples

These plain-text programs are evaluated by the reference tests through the public
Session API. New editor source files use `.lemma` under
[ADR 0010](../../docs/decisions/0010-editor-first-host.md); existing `.txt`
programs remain valid and are not globally reassociated in VS Code.

| Program | Covers |
| --- | --- |
| [neuron.txt](neuron.txt) | Sigmoid, squared error, cross entropy, reusable gradients, numeric substitution, and one loss-reducing update |
| [physics.txt](physics.txt) | Momentum, second derivatives, definite integration, and decay sensitivity |
| [statistics.txt](statistics.txt) | Gaussian likelihood gradients, curvature, and an infinite-bound normalization integral |
| [multi_input_neuron.txt](multi_input_neuron.txt) | Vector inputs and an independently checked gradient update |
| [batch_loss.txt](batch_loss.txt) | Matrix/vector prediction, reductions and a batch update |
| [linear_system.txt](linear_system.txt) | Exact solves, matrix right-hand sides and residuals |
| [conditions.txt](conditions.txt) | Predicates, guarded reciprocal, clipping, and exact boundaries |
| [assumptions.txt](assumptions.txt) | Scoped domains, guarded constant results, and numeric discharge |
| [editor-tour.lemma](editor-tour.lemma) | VS Code editing, definitions, calculus, and conditions |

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
Lists, vectors, matrices and batches are supported by v0.3.

See the [conditions guide](../../docs/guides/conditions.md) for the v0.5 conditions slice.
The [assumptions guide](../../docs/guides/assumptions.md) covers v0.6's explicit
requirements and their propagation through calculations.
