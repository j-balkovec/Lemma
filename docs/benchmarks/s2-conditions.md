Historical record. Superseded by v0.9 and ADR 0012. Not current syntax or instructions.

# First S2 slice: performance and compatibility

Measured 2026-11-28 on macOS ARM64, Python 3.12.13, SymPy 1.14.0.
[Raw timings](data/s2-conditions.json) preserve programs, every sample, environment
and core source hashes. Local observations do not establish universal bounds.

Each scenario has five warmups and 30 measurements in a warm process, with the
SymPy memo cache cleared before each fresh Session. Timings include all program
lines, parsing, capture, evaluation and rendered summaries. They exclude plot
sampling, image rendering, worker startup and I/O. p95 is the inclusive percentile.

| Scenario | p95 ms |
| --- | ---: |
| Symbolic `x>0 and x<1` | 0.150 |
| Predicate function plus Boolean argument/negation | 0.195 |
| Guarded reciprocal function at zero | 0.160 |
| Clipped scalar function at 1/2 | 0.240 |
| Clip function definition and plot capture | 0.486 |

Reproduce from `kernel/`, using a new output filename for fresh evidence:

```sh
uv run --extra plotting python -m benchmarks.conditions --samples 30 --warmups 5 --output ../docs/benchmarks/data/conditions-local.json
```

The existing scalar acceptance latency tests also passed with the full suite;
these new timings do not replace their original measured scopes.

## Legacy results

[Compatibility evidence](data/s2-legacy-compatibility.json) compares v0.5 against
the pre-v0.5 checkout at `1730662`: **40 cases / 145 public result lines, zero
differences**, with stable source hashes during comparison. It reuses the
[recorded legacy corpus](data/s1-legacy-compatibility.json), not new hand-edited
goldens. This is sampled evidence; newly reserved names and the versioned
Piecewise-calculus restriction are explicit compatibility changes in
[v0.5](../../kernel/specs/v0.5.md).

Check out that reference revision separately, then run from `kernel/`:

```sh
uv run --extra plotting python -m benchmarks.compatibility --reference /absolute/path/to/v04/kernel --cases ../docs/benchmarks/data/s1-legacy-compatibility.json --output compatibility.json
```

The new [conditions example](../../kernel/tests/fixtures/programs/conditions.txt) also exported
SVG and PNG
through the existing isolated host. The preview was visually inspected. Finite
sampling and unknown-coverage warnings remain visible; no plot is a continuity proof.
