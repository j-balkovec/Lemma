# Plotting in Lemma v0.4

Plot real functions with exact captured expressions, then export PNG/SVG through
the optional local host. The Python/SymPy core never opens windows or writes files.

## First graph

Run from the repository root:

```sh
cd kernel
uv sync --python 3.12 --extra plotting
uv run --extra plotting python -m lemma_host --expr 'plot(x^2)' --output square.svg
```

Open the exported file in your normal viewer. The first use of a new renderer
cache can take several seconds to discover fonts; later commands reuse fonts
while starting a fresh computation process. No account or network is needed.

## Functions, ranges and multiple curves

```text
f(t) = t^2 sin(t)
plot(f(x),x,-5,5)
plot([sin(x),cos(x)],x,-pi,pi)
plot(3,t,-2,2)
```

Save a UTF-8 program, or run the included example:

```sh
uv run --extra plotting python -m lemma_host examples/plotting.txt --output curves.svg
```

Several plot results produce `curves-1.svg`, `curves-2.svg`, etc. A `.png` suffix
selects PNG. Summaries go to stdout; warnings/errors go to stderr. Evaluation
failure or timeout creates no images. A multiple-file filesystem failure may
leave already completed exports.

![Sine and cosine from the local host](../examples/plotting-preview.png)

Generated examples: [square](../examples/plotting-1.svg),
[function](../examples/plotting-2.svg), [two curves](../examples/plotting-3.svg).

## Capture and variable inference

`plot(expr)` evaluates existing bindings, requires exactly one free symbol and
uses the visible default [-10,10]. It never guesses other parameters. The explicit
`plot(expr,x,lower,upper)` locally binds x; finite real increasing endpoints use
the outer scope.

```text
x=3
plot(x^2)             # error: x^2 already evaluates to 9
plot(x^2,x,-2,2)      # local x; outer x remains 3
a=x^2
plot(a,x,-2,2)        # a captured 9, so this is a constant curve
```

Stored plots retain their meaning after later function/parameter redefinitions.
Use a fresh Session to recompute edited documents. `plot` is newly reserved in
v0.4; rename any older variable/function using that name.

## Domains and limitations

Known poles in `1/x` and affine tangent curves split segments. A square-root plot
over negative and positive inputs samples only finite real points and reports
unresolved regions; it does not project complex values onto the real axis.
`sin(1/x)` and rapid oscillations can exhaust refinement. Every dataset warns that
finite sampling cannot certify all features or continuity. A smooth image is not
a proof.

A proved-empty curve fails the whole sampling request instead of silently being
omitted. Finding no finite samples without a proof leaves coverage unknown.
Sampling is deferred: failure does not delete a successfully captured plot.
Source spans and document/revision identity remain tied to its original source.

S1 supports at most 16 scalar curves, finite real ranges and static export. Named
options, axis-range controls, data plots, 3D, interactive zoom and plot-valued
functions are future work. Default vertical autoscaling can be unhelpful near
poles; choose an appropriate interval and inspect warnings. Export coordinates
are binary floats, even when internal working precision is increased.

## Python API

```python
from lemma_math import PlotData, PlotValue, Session, ValueResult, sample_plot

result = Session().evaluate("plot(x^2)", document_id="demo", revision="v1")
assert isinstance(result, ValueResult)
assert isinstance(result.value, PlotValue)
data = sample_plot(result.value)
assert isinstance(data, PlotData)
```

`PlotData` exposes finite segments, gaps, labels, policy, coverage and warnings.
`SamplingPolicy` sets precision/refinement limits; invalid settings return errors.
The pure sampler cannot interrupt an individual CAS call: use the isolated host
when a deadline is required. `eval_line`/`run` retain text/math/error results with
plot summaries; `evaluate` exposes the semantic value. Plots are rejected in
arithmetic, collections and function results. See [v0.4](../../kernel/specs/v0.4.md).

## Deadline and font cache

```sh
uv run --extra plotting python -m lemma_host --expr 'plot(x^2)' --output square.png --timeout 15
uv run --extra plotting python -m lemma_host --help
```

The deadline covers worker evaluation, sampling, rendering and transport draining.
Only the owned worker is killed/reaped. File loading/export remain host I/O,
not hard real-time operations. The renderer never uses pyplot, TeX execution or
automatic browser launching.

Host font caches use `~/Library/Caches/Lemma/matplotlib` on macOS, the local user
application cache on Windows, and XDG user cache on Linux. Override with
`LEMMA_PLOT_CACHE`. Mathematical bindings, samples and source are never cached
there. Only macOS ARM64 is verified so far; other platforms need CI evidence.

See [performance evidence](../benchmarks/s1-integration.md) and the
[implementation record](../plans/s0-s1-implementation.md) for exact checks/limits.
