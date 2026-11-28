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
- Python/SymPy remains authoritative. Historical memory describing a planned
  rewrite is superseded by accepted ADR 0003 and the owner's current instructions.
- Further decisions, commands, results and limitations are recorded below.
