# S1 integration performance

Measured 2026-11-28 on macOS ARM64, Python 3.12.13, SymPy 1.14.0,
Matplotlib 3.11.2 and NumPy 2.5.5. These are local observations, not universal
latency guarantees. [Raw evidence](data/s1-integration.json) includes all samples,
source hashes, the complete policy, versions and measured scopes.

## Construction and sampling

Five warmups and 20 measurements per case in a warmed interpreter; clear SymPy's
cache before every capture/sample pair. Construction includes a new Session,
parsing, exact capture and summary rendering. Sampling excludes rendering and I/O.
p95 is the inclusive 95th percentile; finite samples never certify all features.

| Program | Construction p95 ms | Sampling p95 ms | Coverage |
| --- | --- | --- | --- |
| `plot(x^2)` | 0.182 | 31.423 | sampled |
| `plot(sin(x),x,-pi,pi)` | 0.463 | 27.482 | sampled |
| `plot([sin(x),cos(x)],x,-pi,pi)` | 0.539 | 53.311 | sampled |
| `plot(1/x,x,-1,1)` | 0.218 | 86.450 | unknown |
| `plot(tan(x),x,-pi,pi)` | 0.455 | 304.144 | unknown |
| `plot(sin(200x),x,0,2pi)` | 0.810 | 354.488 | unknown |

## Renderer and complete command

Warm rendering uses precomputed default x^2 data, five warmups and 20 samples.
PNG p50/p95: **20.57/22.09 ms**;
SVG: **13.78/15.38 ms**.
These numbers exclude sampling, startup and filesystem export.

A complete fresh CLI interpreter plus worker, capture, sample, SVG and file export
with the host font cache already initialized has p50/p95
**516.3/525.1 ms** over five measurements.
This small n is indicative, not a reliability bound. Initial empty-cache font
discovery plus the command took **8.29 s**, measured
separately. The font cache is host-owned and contains no mathematical state.

The [pre-cache raw baseline](data/s1-integration-before-cache.json) recorded repeated
CLI exports around 8.2 s because every worker rediscovered fonts in a new temporary
directory. An isolated renderer probe confirmed fresh caches around 7.8–8.0 s
and the same cache reused around 0.19 s (renderer-only). Cache reuse addresses
that measured cost while preserving per-command process isolation and deadlines.

## Scope and limits

The established scalar acceptance p95 budget remains 200 ms. Default x^2 capture,
sampling and warm rendering each fit that threshold locally; the whole fresh CLI
with cached fonts fits a separate one-second local target. Neither claim applies
to arbitrary expressions or first font initialization. Tangent and high-frequency
cases exceed 200 ms sampling and can retain unknown coverage. No acceleration
using generated Python source, Rust or a second algebra backend was introduced.

Concurrent local work may affect timings. Do not compare renderer-only numbers
with complete-process latency. Image bytes/font paths need not be identical across
platforms or future dependency versions. Independent numeric/domain tests, rather
than image snapshots, establish mathematical behavior.

## Reproduce

From kernel:

```sh
uv sync --python 3.12 --extra plotting
uv run --extra plotting python -m benchmarks.plotting --samples 20 --warmups 5 --cold-samples 5 --output ../docs/benchmarks/data/plotting-local.json
```

The first CLI run creates a fresh temporary host font cache and is timed separately;
later CLI samples use that cache but each interpreter/worker is new. Full input
programs are stored in the harness and raw data. The earlier independent
[sampling report](s1-sampling.md) supplies a second measured sample set.

## Legacy compatibility

The [original detailed corpus](data/s1-legacy-compatibility.json) and
[final comparison](data/s1-final-compatibility.json) found zero display/kind/error
differences for 40 cases / 145 result lines against fixed S0. This is sampled
evidence only. To rerun, check out fixed S0 commit 6ef394b into a separate folder
and pass that folder's kernel path to:

```sh
uv run python -m benchmarks.compatibility --reference /absolute/path/to/s0/kernel --cases ../docs/benchmarks/data/s1-legacy-compatibility.json --output compatibility.json
```

The absolute temporary paths in the original raw report preserve provenance; the
new helper accepts configurable paths and does not require those old directories.
