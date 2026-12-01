Historical record. Superseded by ADR 0012. Not current syntax or instructions.

# 0005: Optional Matplotlib host and isolated plot export

Status: **Superseded by [ADR 0012](0012-exact-calculation-only.md)**. Decided by the implementation agent under
owner delegation for the S0/S1 implementation.

## Context

[ADR 0004](0004-plot-values-and-host-rendering.md) separates captured plot values,
pure sampling and host-owned rendering. S1 needs an actual local export workflow
without giving the core filesystem, GUI or source-execution responsibilities.

## Decision

Add `matplotlib>=3.10,<4` only to the optional `plotting` extra. The lock file pins
the resolved dependency tree; the implementation environment uses Matplotlib
3.11.2 with Python 3.12.13 on macOS ARM64. Base installation remains SymPy-only.
`lemma_math` never imports `lemma_host` or Matplotlib.

Use Matplotlib's explicit `Figure`, `FigureCanvasAgg` and `FigureCanvasSVG` APIs
for headless PNG/SVG. These APIs are documented in the
[CanvasAgg example](https://matplotlib.org/stable/gallery/user_interfaces/canvasagg.html)
and [backend reference](https://matplotlib.org/stable/api/backend_agg_api.html).
The host imports the renderer lazily. It never imports `pyplot`, changes the global
backend/style/rcParams, opens a window or starts a browser. Text artists explicitly
disable TeX and math parsing; user labels remain literal text. Known-domain breaks
remain separate line segments. No callable or source expression enters the renderer.

`python -m lemma_host` accepts a UTF-8 file or `--expr`, a PNG/SVG `--output`, and a
`--timeout`. A fresh owned subprocess evaluates the whole program, samples plots
and renders images under a single deadline. The parent sends JSON source/policy,
receives bounded JSON/base64 image bytes, and exports only after complete success.
There is no pickle, Python expression evaluation, remote JavaScript or telemetry.
Timeout/output overflow kills and reaps that exact owned process; no process-name
matching is used. A worker error or timeout produces no image files. All sampling
warnings and original source locations appear in the CLI summary. Empty unknown
sampling is an explicit error, never a successful blank graph.

Transport pipes are nonblocking and draining shares the same deadline, including
when an exited worker leaves a pipe inherited elsewhere. Cleanup cannot replace
the original filesystem diagnostic with an exception. File input is capped before
UTF-8 decoding/allocation, and source revisions are SHA-256 snapshots.

The host reuses only Matplotlib's font files in a private user cache (macOS
`~/Library/Caches/Lemma/matplotlib`, user-local application cache on Windows,
XDG cache on Linux). `LEMMA_PLOT_CACHE` overrides the location. This is host-owned
filesystem state, never mathematical Session/source/sample state. The first
font discovery remains slower; repeated exports start fresh workers using the
cache. Local measurements and the retained pre-cache baseline are in the
[performance data](../benchmarks/data/s1-integration.json).

Limits are 1 MiB UTF-8 source, 16 plot results, 32768 rendered points per result,
8 MiB per image, 16 MiB total image bytes and 24 MiB worker JSON. The deadline
defaults to 30 seconds and is configurable up to 3600 seconds. Multiple plots use
deterministic `name-1.svg`, `name-2.svg`, etc. Each completed file is replaced
atomically from a temporary file in its destination directory. A filesystem failure
during a multiple-file replacement can leave a subset of completed images; this is
reported as an export error and is distinct from timeout/evaluation failure.

## Dependency and license evidence

Matplotlib's [license documentation](https://matplotlib.org/stable/project/license.html)
describes its PSF-based BSD-compatible terms. Retain its bundled license/copyright
notices, including font and compiled-component notices, in redistributed environments.
No Matplotlib code is modified or vendored. Official
[installation guidance](https://matplotlib.org/stable/install/index.html) provides
macOS, Windows and Linux wheels and documents noninteractive Agg/SVG backends.
Only macOS ARM64 is exercised in this implementation run; other platforms still
need CI evidence before claiming support.

The installed wheel metadata was inspected on 2026-11-28. These optional direct
and transitive dependencies are brought in for plotting; none is a core dependency:

| Resolved dependency | Version inspected | License metadata / bundled terms |
| --- | --- | --- |
| Matplotlib | 3.11.2 | PSF-based Matplotlib terms; bundled component/font notices |
| contourpy | 1.4.0 | BSD-3-Clause |
| cycler | 0.12.1 | BSD-3-Clause |
| fonttools | 4.69.1 | MIT |
| kiwisolver | 1.5.1 | BSD-3-Clause |
| NumPy | 2.5.5 | BSD-3-Clause, 0BSD, MIT, Zlib, CC0-1.0 |
| packaging | 26.4 | Apache-2.0 OR BSD-2-Clause |
| Pillow | 13.0.0 | MIT-CMU |
| pyparsing | 3.3.3 | MIT |
| python-dateutil | 4.0.0 | BSD-3-Clause |

This records the development wheel's metadata and included notices, not an audit of
every platform's future binary distribution. Recheck notices when updating the lock
or packaging standalone application binaries. No optional GUI toolkit is selected.

## Verification and consequences

Host acceptance tests cover genuine PNG/SVG output, literal escaped labels, no TeX,
no `pyplot` import or global style changes, missing optional renderer, finite-data
limits, timeout kill/reap, worker output overflow, no files after timeout, and
end-to-end direct/function plots with original diagnostic locations and warnings.
Image bytes are not mathematical correctness or cross-version image goldens;
independent core sampling tests establish numeric correctness and domain handling.

The CLI exports static plots. A user can open the resulting file in their preferred
viewer. Interactive windows, browser adapters, zoom resampling and Plotly remain
future host work. Cold process/import/render costs are measured separately from
the existing core expression latency budget in the implementation record.
