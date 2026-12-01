Historical record. Superseded by v0.9 and ADR 0012. Not current syntax or instructions.

# Scoped assumptions: verification and measurements

Measured 2026-11-28 on macOS ARM64, Python 3.12.13, SymPy 1.14.0.
[Raw timing evidence](data/s2-assumptions.json) preserves programs, complete samples,
environment, harness hash and core source hashes. These are local observations.

Five warmups and 30 measurements per scenario, in a warm interpreter. Clear
SymPy's memo cache before every fresh Session. Include all program lines, parsing,
local refinement, requirement propagation and rendered summaries. Exclude plot
sampling/rendering, process startup and I/O. p95 is the inclusive percentile.

| Scenario | Warm p95 ms |
| --- | ---: |
| Square-root refinement under real x | 0.468 |
| Square-root refinement under positive x | 0.295 |
| Guarded constant, cancellation and numeric discharge | 0.413 |
| Scoped function definition and concrete call | 0.250 |
| Domain-restricted plot capture | 0.404 |

Reproduce from `kernel/`, choosing a fresh output filename:

```sh
uv run --extra plotting python -m benchmarks.conditions --suite assumptions --samples 30 --warmups 5 --output ../docs/benchmarks/data/assumptions-local.json
```

These timings do not replace existing scalar acceptance tests or establish a
latency bound for arbitrary algebra or sampling.

## Legacy compatibility

The [comparison report](data/s2-assumptions-compatibility.json) found **zero
differences across 51 programs / 196 public result lines** against v0.5 revision
`79b1bc3`, with stable source fingerprints. The
[case corpus](data/s2-assumptions-cases.json) extends the original 40-case corpus
with v0.5 predicates, functions, piecewise, capture, error and example programs.
Expected answers came from the reference interpreter rather than hand-edited
goldens. Sampled compatibility does not prove equivalence for every possible input.

Check out that reference revision separately and run from `kernel/`:

```sh
uv run --extra plotting python -m benchmarks.compatibility --reference /absolute/path/to/v05/kernel --cases ../docs/benchmarks/data/s2-assumptions-cases.json --output compatibility.json
```

## Complete workflow and review

The full suite passed **1132 tests**, including 96 new scoped-domain fixtures.
Formatting/lint and strict types passed. Tests cover ambient-context isolation,
canonical symbol identity, strict sign/integer boundaries, nested lexical scopes,
guard retention/discharge, budget errors, diagnostic names and plot filtering.
Independent review found two private-name diagnostic defects; both are fixed with
exact regressions and the reviewer confirmed no remaining blockers.

The [example](../../kernel/tests/fixtures/programs/assumptions.txt) exported genuine
SVG and PNG
through the isolated host. Visual inspection confirmed a curve restricted to
positive x. Finite-sampling/unknown-domain warnings remain explicit. Full commands
and decision consequences are in the [implementation record](../plans/s2-assumptions.md).
