Historical record. Superseded by v0.9 and ADR 0012. Not current syntax or instructions.

# S0 and S1 implementation record

Started 2026-11-28 under owner authorization to implement S0, then S1 autonomously.
The existing scientific roadmap and plotting research define scope. Routine
decisions and the plotting/dependency ADRs are resolved during implementation;
no separate plan-approval pause is required by this delegation.

## Work packets and ownership

| Packet | Files / responsibility | Owner | Gate |
| --- | --- | --- | --- |
| S0 | evaluator/templates/rendering and regression tests; six existing failures, formatting and test typing | S0 worker, isolated branch | Complete pytest/format/lint/strict types green |
| S1 contract | v0.4 spec, plotting ADR, plot value/data types and API integration | lead | Acceptance fixtures precede implementation |
| S1 sampling | pure sampling module and independent numeric/domain/budget tests | sampling worker, isolated branch | Deterministic finite segments, explicit gaps/status, limits and no I/O |
| S1 host | optional Matplotlib renderer, isolated process/CLI host, export and host tests | host worker, isolated branch | Headless visible/exported graph and controlled failure/cancellation |
| Integration/review | public API compatibility, examples, docs, performance and final review | lead + independent reviewers | Full Python checks, end-to-end exports and measured performance |

Workers own disjoint files. New shared interfaces are frozen by the lead before
dependent work begins. S0 legacy-module ownership transfers back to the lead only
after its green commit is integrated. Never force-push, rewrite history, or kill
processes by name. Hosts kill/reap only their own exact child processes.

## Public boundary and implementation strategy

- Existing successful programs retain values/text/LaTeX/diagnostics. S0 repairs
  the six documented discrepancies against v0.3's intended contract.
- Add a versioned plotting form with one or four positional arguments, explicit
  binder locality, outer bounds, eager capture and one-free-symbol inference.
- Plot values store private exact curves and original spans. Sampling returns
  immutable backend-independent segments, gaps and diagnostics; no source eval.
- Keep display result unions and MathResult summaries compatible. Permit plot
  aliases; reject plots in arithmetic, containers and function results initially.
- Optional renderer and process/CLI host own all I/O, files and deadlines. Pure
  core never imports Matplotlib/pyplot, opens files or launches a worker.
- Tests must distinguish proved empty domain, zero valid samples and incomplete
  coverage. Finite sampling cannot certify every pole or oscillation.

## Verification

From kernel: `uv run pytest`, `uv run ruff format --check .`, `uv run ruff check .`,
`uv run mypy --strict .`. Add plot grammar/semantic goldens, independent polynomial
and trigonometric oracles, capture/shadowing/atomicity tests, domain/pole/aliasing
fixtures, resource limits, host timeout cleanup and actual PNG/SVG exports.
Measure warm construction/sampling/rendering separately from cold start. Existing
200 ms acceptance budgets remain; plot targets require measured evidence.

## Live results and decisions

- Starting baseline: 797 passed / 6 failed; lint clean; two format violations;
  strict typing has one existing test narrowing error. Confirmed 2026-11-28.
- Python/SymPy remains authoritative under accepted ADR 0003.
- S0 repaired all six failures and added 29 focused capture/diagnostic regressions.
  Independent review found a nested-Dummy name leak; that is fixed and covered.
- S1 added versioned plot capture/inference, pure bounded sampling, typed data,
  optional static exports, a JSON worker and explicit deadlines. Review found
  scope-shadowing, span, inherited-pipe, file-size, cleanup and legend defects;
  each was fixed with a regression before sign-off.
- Metadata for shape-generic functions is conservative before invocation;
  actual evaluated values and plot inference use exact free symbols.
- Any proved-empty curve fails a multi-curve sampling request as a whole.
- Renderer-cache profiling found repeated font discovery around 8 seconds.
  Host-owned font caching preserves new-worker isolation while avoiding repeated
  discovery; cache initialization and fresh-process latency are reported separately.
- [Raw sampling evidence](../benchmarks/data/s1-sampling.json),
  [integration performance](../benchmarks/data/s1-integration.json) and
  [legacy compatibility](../benchmarks/data/s1-legacy-compatibility.json) preserve
  environments, inputs, complete samples/results and source fingerprints.
- The compatibility comparison found zero differences in 40 cases / 145 public
  result lines against the fixed S0 baseline. This is sampled evidence, not a
  universal proof for every possible program.

## Final verification, 2026-11-28

All commands below ran from `kernel/` on macOS ARM64 with Python 3.12.13.

| Command / check | Observed result |
| --- | --- |
| `uv run --extra plotting pytest -q --tb=short` | 936 passed in 15.35 s; includes all original tests and plot/host regressions |
| `uv run --extra plotting ruff format --check .` | 66 files already formatted |
| `uv run --extra plotting ruff check .` | All checks passed |
| `uv run --extra plotting mypy --strict .` | 53 source files clean |
| Isolated core-only `uv run --locked pytest -q --tb=short` | 927 passed, 9 renderer-specific tests skipped in 5.36 s; Matplotlib absent |
| Isolated core-only `uv run --locked mypy --strict .` | 53 source files clean |
| Final configurable compatibility helper against fixed S0 | 40 cases / 145 result lines, zero differences; stable source hashes |
| Two simultaneous isolated exports | Correct independent `a=2` / `a=7` bindings, distinct revisions and genuine SVG bytes |
| Independent inherited-pipe deadline review | Five controlled deadline errors in 0.101–0.105 s at 0.1 s timeout; thread count 1→1 |
| CLI example and direct expression | Three real example SVGs and one visually inspected PNG exported |
| Fresh locked plotting environment | Installed 24 packages and exported a real function SVG with the documented workflow |
| External working directory | Host launch with explicit PYTHONPATH kept the SVG in the caller's directory |
| Documentation checks | Local targets/reference links/code fences valid; benchmark JSON parses; measured runtime hashes match final source |

The core-only run used a separate environment selected by
`UV_PROJECT_ENVIRONMENT`, created with `uv sync --locked --python 3.12` without
plotting extras. It did not remove dependencies from the full test environment.
The skipped tests require actual Matplotlib rendering and passed in the full run.

Performance, raw sample sizes and methodology are in
[the integration data](../benchmarks/data/s1-integration.json). Representative p95:
default x^2 construction 0.18 ms, sampling 31.42 ms, warm PNG/SVG rendering
22.09/15.38 ms, and fresh CLI with initialized font cache 525.07 ms.
An empty font cache makes the first command about 8.29 s. Tangent and high-frequency
sampling are slower and can retain unknown coverage; no blanket plot latency or
complete-domain guarantee is claimed.

## Delivered scope and follow-ups

S0 and S1 are delivered. Accepted ADRs 0004/0005, v0.4, the public API, the host,
examples, guide and roadmap now agree. The renderer is optional and the core
remains SymPy-only. No source evaluation, alternate CAS, graphical editor,
interactive plotting or S2 implementation was added.

Remaining limits: macOS ARM64 is the verified platform; first font discovery is
slow; vertical autoscaling can be unhelpful near poles; finite sampling may miss
features; source-domain holes erased by eager algebra cannot be reconstructed;
and a multiple-file filesystem error may leave a subset of completed exports.
The next scoped implementation task is S2's relation/Boolean/piecewise contract.
