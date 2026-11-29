# Historical prototypes

The maintained language and plot host live in [kernel/](../kernel/README.md).
Spikes are isolated reference experiments and are not imported by production code.

| Prototype | Purpose |
| --- | --- |
| [s3-lemma-math](s3-lemma-math/README.md) | Original Python/SymPy feasibility spike, with its own environment and tests |
| [jupyter-notebooks](jupyter-notebooks/README.md) | Unsupported notebook examples preserved from the retired host integration |

The prototype's **S3** label predates the scientific roadmap. It is separate from
the future **S3 numerical-computation stage** in the [current roadmap](../docs/roadmap.md).
Its README describes the historical subset, not today's feature set. Run its
commands only from the prototype directory to keep imports and dependencies
separate from the maintained kernel.
