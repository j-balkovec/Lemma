# 0004: Plot values, bounded sampling and host rendering

Status: **Proposed**, 2026-11-27. Documentation only; no new API, syntax,
dependency or runtime behavior is approved or implemented by this document.

## Context

Plotting is the first new feature priority. Users should write `plot(x^2)` or
`plot(f(x))` and see a graph. The current core returns immutable mathematical
values, text/LaTeX snapshots and errors. It performs no I/O and has no plot value.
`ValueResult.presentation` is currently a `MathResult`; session bindings currently
hold mathematical and function values. Adding a figure to rendering alone would
miss these public contracts.

The [research](../research/plotting.md) compares established renderers and numerical
sampling limits. This proposal keeps the [current architecture](../architecture.md)
and [Python/SymPy decision](0003-python-sympy-core.md).

## Proposed boundary

```text
source -> parser binding form -> immutable captured PlotValue
                              -> pure bounded sample_plot(policy)
                              -> PlotData with segments, gaps and diagnostics
                              -> optional host adapter -> view/export
```

These names are candidates, not exported classes or functions today.

- `PlotValue` owns a captured expression snapshot, binder, exact interval and
  display metadata and immutable source spans/document revision. Backend expressions
  stay private. Later changes to session
  definitions cannot change it. It is not a scalar or a numeric collection.
- `SamplingPolicy` specifies the algorithm version, working precision, tolerance
  and allocation/evaluation limits. Sampling does no I/O and has no global state.
- `PlotData` exposes only renderer-independent finite real segments, labels,
  interval, provenance and domain/coverage diagnostics. No raw CAS objects,
  Python callbacks, renderer objects, source strings to execute or file paths.
- A host adapter owns Matplotlib/Plotly figures, resources, image bytes, export
  paths and optional UI actions. Importing/evaluating the core never opens a
  window, sets a global style, writes a file or launches a browser.

Recommend Matplotlib's explicit Figure/canvas API for initial headless PNG/SVG
output. Plotly is a later optional interactive adapter. Each needs a dependency
ADR with pinned license/platform/import-cost evidence before adoption. See the
[Matplotlib API guide](https://matplotlib.org/stable/users/explain/figure/api_interfaces.html)
and [Plotly offline HTML export](https://plotly.com/python/interactive-html-export/).

## Proposed public compatibility contract

1. Extend semantic `Value` and the binding environment deliberately to store
   `PlotValue`; do not smuggle plots into `ScalarValue` or `MathValue`.
2. Keep `evaluate` returning its existing outer result union. A successful plot
   can be a `ValueResult` whose `value` is a `PlotValue` and whose existing
   `MathResult` presentation is a stable text/LaTeX summary. The host dispatches
   on the semantic value. Precise summary strings and type narrowing require
   acceptance fixtures before implementation.
3. Keep `eval_line` and `run` as the existing display-oriented APIs. For plots they
   return that summary, never binary data in the `latex` field. Old programs keep
   their results byte for byte. A host uses `evaluate` to access the rich value.
4. Capture/validate/render a summary before committing `p=plot(...)`. Optional
   later host rendering has no authority to mutate session bindings. Host export
   failures are host failures, distinct from mathematical validation failures.
5. Audit consumers of `Value`, binding annotations, exhaustive kind matches,
   public exports, lists, functions, templates, substitution and serialization.
   A new value kind is a versioned API extension even if old display calls work.
   Initially allow plots as top-level values/aliases; reject arithmetic, numeric
   constructors, function results and collection embedding unless separately
   specified. Freeze diagnostics for unsupported compositions.

The implementation spec must decide when sampling runs and how all-invalid plots
are reported. Recommended separation: structural construction succeeds without
expensive sampling; a sampling result returns data or a typed located diagnostic.
Partial-domain warnings travel with data and must be displayed by the host.
A later sampling failure does not undo an already committed plot binding. Source
origins survive capture; hosts either display them against the matching document
revision or clearly label them historical. No current-call location is fabricated.
Distinguish a proved empty real domain from zero finite samples under a policy:
the latter has unknown coverage and may reflect a missed narrow valid region.

## Proposed semantics and limits

Use the one/four-argument forms in the research: explicit bare-variable binding,
outer-environment bounds, eager capture elsewhere, one-free-symbol inference,
visible default [-10,10], finite increasing intervals and scalar curves.
The candidate `plot` name must have a reserved-name compatibility decision; no
global plotting variable or general keyword-argument grammar is introduced here.

Preserve exact expressions until numeric sampling. Do not silently project
complex results onto the real axis or connect separated domain components.
Budget exhaustion and unknown coverage are explicit. A finite sample cannot
certify that every singularity, oscillation or narrow feature has been found.
Bound aggregate curves/vertices/bytes as well as evaluations and refinement depth.
Those limits cannot interrupt a single expensive backend call. Hosts need worker
isolation with deadlines/cancellation for sampling and symbolic domain analysis;
a timeout reports unknown coverage, not a mathematically invalid interval.

Initial sampling should use direct numeric substitution/evaluation on owned
expressions. SymPy documents that
[`lambdify` uses `exec`](https://docs.sympy.org/latest/modules/utilities/lambdify.html).
Using it would conflict with the present no-source-execution rule. This ADR does
not relax that rule or authorize arbitrary Python input. A faster evaluator needs
its own reviewed design and equivalence/performance evidence.

## Acceptance before adoption

- Freeze grammar, diagnostics, reserved-name treatment, value/result/binding
  changes, aliasing behavior and legacy summaries in a plotting spec.
- Verify direct-expression/function plots, shadowing, capture and failed-definition
  atomicity against the fixtures in the research.
- Verify finite deterministic segments, domain gaps, known poles, aliasing stress
  cases, budget termination and warnings independently of the renderer.
- Show a headless exported plot and a local viewing workflow through a minimal
  host. Test core silence/no writes and missing-renderer errors.
- Measure capture, sampling, rendering and cold start separately. Keep existing
  expression budgets; establish a measured plot budget rather than claiming the
  existing 200 ms test applies to all plots.

## Trade-offs

Direct substitution may be too slow for dense/interactively resampled plots; the
spike must measure it. A plain summary preserves old display APIs but cannot make
them rich renderers. A separate host adds packaging work, yet preserves the core's
testable no-I/O boundary. No performance measurements or dependency approvals are
claimed by this proposal.
