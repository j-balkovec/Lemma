# 0003: Keep the language core in Python with SymPy

Status: **Accepted** by the project owner, 2026-11-27.

## Context

Lemma owns its syntax, values, scoping, shape rules and diagnostics. SymPy supplies
the algebra algorithms, exact arithmetic and scalar text/LaTeX rendering. The
Python library and its conformance tests already describe these semantics.

Changing the implementation language of the frontend would retain the Python
dependency while SymPy remains the backend. Replacing SymPy would also require
reproducing its algebraic behavior and presentation. Neither change establishes a
performance benefit without measurement, and maintaining two complete cores adds
work that does not advance the language itself.

## Decision

Keep `kernel/lemma_math/` as the maintained Python implementation, backed by SymPy.
Develop language features, packaging and hosts around its existing public API.
Keep backend objects private, syntax independent of SymPy, and mutable state on
`Session`, as described in the [architecture](../architecture.md).

This replaces the previous whole-core migration proposal. There is no planned
replacement implementation or promise of a self-contained native binary.

## Performance policy

Start with profiling representative Lemma programs. Optimize Python code or
backend usage where the measurements identify wasted work. Consider a small
native extension, including Rust, only when:

1. A reproducible profile identifies a bottleneck that the extension can address.
2. An end-to-end benchmark demonstrates a meaningful gain after conversion,
   boundary-crossing and startup costs; a faster isolated microbenchmark is
   insufficient.
3. The conformance suite preserves exact values, text, LaTeX, diagnostics, source
   positions and binding behavior.
4. Packaging, supported platforms and maintenance costs justify the gain.

Record the workload, baseline, candidate measurements and trade-offs in an ADR
before adopting an accelerator. Keep the public API and language semantics intact.
No accelerator is selected by this decision. The warm p95 target remains under
200 ms for the established acceptance cases in the [vision](../vision.md).

## Consequences

- Python and SymPy remain runtime requirements; distribution is a packaging task.
- There is one implementation to maintain and one language conformance suite.
- Exact symbolic behavior takes precedence over speculative speed improvements.
- Lemma continues to borrow established algebra rather than build its own CAS.
- Future native code must earn its place through measured user-visible benefit.
