# S1 construction and sampling measurements

Measured 2026-11-28 on Apple M5, macOS 27.0.1 arm64, Python 3.12.13 and
SymPy 1.14.0. [Raw evidence](data/s1-sampling.json) includes all 20 timed samples
per case, the complete sampling policy, implementation file hashes, source
revision, evaluation/vertex counts, coverage and warnings.

Each case received five untimed warmups in one warmed Python process. Immediately
before **every** warmup and measured capture/sampling pair, SymPy's cache was
cleared with `sympy.core.cache.clear_cache()`. This measures a warmed interpreter
with a reset algebra cache, not a repeatedly cached expression. `time.perf_counter`
measured construction and sampling separately. Construction includes
`Session.evaluate` parsing, capture and summary rendering; creating the Session
and clearing caches are outside the timer. Sampling includes `sample_plot`'s
bounded analysis and numerical evaluation. p50 is the median; p95 uses
`statistics.quantiles(samples, n=100, method="inclusive")[94]`.

| Program | Construction p50 / p95 (ms) | Sampling p50 / p95 (ms) | Evaluations | Vertices | Coverage |
| --- | --- | --- | --- | --- | --- |
| `plot(x^2)` | 0.137 / 0.190 | 30.816 / 37.624 | 953 | 721 | sampled |
| `plot(sin(x),x,-pi,pi)` | 0.377 / 0.433 | 24.228 / 26.397 | 473 | 401 | sampled |
| `plot([sin(x),cos(x)],x,-pi,pi)` | 0.448 / 0.498 | 45.178 / 50.354 | 946 | 802 | sampled |
| `plot(1/x,x,-1,1)` | 0.195 / 0.220 | 82.332 / 87.574 | 2142 | 1544 | unknown |
| `plot(tan(x),x,-pi,pi)` | 0.404 / 0.475 | 291.401 / 312.280 | 4075 | 2867 | unknown |
| `plot(sin(200x),x,0,2pi)` | 0.763 / 0.948 | 349.864 / 361.484 | 4097 | 2817 | unknown |

Counts and coverage were identical across all measured repetitions. Smooth
polynomial and trigonometric examples produce sampled data; this never certifies
all features. Singular or highly oscillatory examples exhaust local refinement
or evaluation limits and explicitly retain unknown coverage. `sin(200x)` reaches
the 4097-evaluation cap. Known poles are split before rendering.

These are local measurements, not enforced acceptance budgets. Rendering,
worker startup, interpreter import and file export are excluded. Other local
integration work may have been active; the machine was not reserved exclusively.
The existing expression p95 budget remains separate from plot sampling. In
particular, the tangent and high-frequency cases do **not** meet a 200 ms sampling
target. Later numerical acceleration must preserve the no-generated-source and
exact-capture contracts in the [plotting specification](../../kernel/specs/v0.4.md).
