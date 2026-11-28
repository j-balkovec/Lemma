# Lemma Math as an independent language

**Status:** S0 closes v0.3 regressions; S1 plots are v0.4; S2 conditions/piecewise are v0.5 and scoped assumptions/conditional scalars are v0.6. Remaining S2/S3–S6 are proposed.
**Date:** Updated 2026-11-28
**Decider:** Jakob

## Context

Lemma is a mathematical language. It should support substantial mathematical
computation on its own: from a library, a terminal, or an editor. Wolfram is a reference for ambition and coherence.
Easy typing is a preference alongside readability, precision, and expressiveness.
ASCII-only input is no longer a permanent constraint; Unicode and LaTeX-style
forms are candidates when their grammar and meaning are specified.
This direction supersedes the earlier ASCII-only requirement for future design.
The [v0.2 specification](specs/v0.2.md) documents extensions and reserved-name changes.

## Architecture direction

1. Give Lemma Math its own language specification, versions, tests, examples,
   documentation, and distributable package. Hosts consume a versioned API.
2. Keep the language core free of editor, document-format, transport, and I/O
   concerns. A runtime host owns processes and execution limits; clients own UI.
3. Own expression values, functions, scopes, substitution, evaluation order,
   precision, and domain/shape rules. Use SymPy for supported algebraic work.
4. Separate parsing, semantic evaluation, backend operations, and presentation.
   Returned display strings must not become the representation used to compose math.
5. Define new notation through one semantic model and explicit precedence rules.
   Specify identifier normalization and source coordinates before expanding Unicode.
6. Preserve working v0 programs; version deliberate semantic changes explicitly.
7. Keep the repository layout during this phase. Package independence comes first;
   repository extraction and broader platform packaging need decisions. New editor
   source uses `.lemma` under [ADR 0008](../docs/decisions/0008-vscode-and-jupyter-hosts.md).

## Options considered

| Approach | Benefit | Cost |
| --- | --- | --- |
| Host-specific syntax wrapper | Small implementation and integration surface | One host's needs can constrain language composition and reuse |
| Independent language using established math engines | Own semantics and tooling; reuse algebra algorithms | Requires a specification, runtime value model, and compatibility policy |
| New language and new algebra engine together | Full implementation control | Much larger algorithm and validation effort |

The implementation remains Python with SymPy as the chosen algebra backend
([ADR 0003](../docs/decisions/0003-python-sympy-core.md)). Native acceleration is
considered only for profiled bottlenecks with demonstrated end-to-end gains and
unchanged language behavior.
The existing AST and pure library are a starting point. Backend-specific values
are currently internal to evaluation; a richer semantic layer should grow incrementally.

## Trade-offs and consequences

Language work is organised in its own milestones and versions. Standalone
library use precedes hosts. Optional plotting, VS Code and standard Jupyter hosts
now consume the pure library; their protocols and I/O stay outside `lemma_math/`.
Additional notation increases lexical ambiguity and source-mapping work.
One expression model makes composition predictable, but evaluation timing and
bound-variable capture must be settled before exposing new function behavior.
The Python/SymPy backend and synchronous library remain; execution isolation belongs
to a host. Any new runtime dependency still needs a separate decision.
Matching Wolfram's breadth is a long-term ambition with no feature-parity promise.

## Milestones and acceptance

L0/v0 and L1/v0.2 establish the scalar language and reusable semantic values.
L2/v0.3 adds lists, vectors, matrices, indexing, contractions, broadcasting and
restricted exact linear solves. S0 fixes the six known regressions and strict checks.

The [roadmap](../docs/roadmap.md) and
[scientific-language plan](../docs/plans/scientific-language.md) now own delivery
order: close the correctness baseline, make plots visible through a minimal host,
then build scientific foundations, numerics, quantities/constants, statistics and
selected advanced packages. Existing L3 symbolic-programming work maps to S2 in
that plan; plotting need not wait for all of it.

`plot(x^2)` / `plot(f(x))` are supported in [v0.4](specs/v0.4.md).
[ADR 0004](../docs/decisions/0004-plot-values-and-host-rendering.md)
keeps values/sampling separate from optional Matplotlib host display/export.
The [guide](../docs/guides/plotting.md) documents the working commands. Each later
solver/statistics/physics family needs independent analytical or numerical oracles,
specified domains, precision/status metadata and bounded execution.

## Language-foundation implementation

The v0.2 specification and executable reference cases implement the first milestone.
They define eager capture, reusable functions, composable calculus, and simultaneous
substitution, retaining existing precision/domain defaults and display APIs.
The semantic-value API is additive; no caller changes are required.
Tests cover scope hygiene, symbolic/numeric agreement, independent finite differences,
diagnostics, v0 regression cases, and the original prototype spike S3 performance budget.
Structured math is specified in [v0.3](specs/v0.3.md), with its known regressions
closed in S0. [v0.4](specs/v0.4.md) adds plot values and sampling. Further
scientific extensions remain proposals and do not alter the existing contracts.

[v0.5](specs/v0.5.md) now implements the first S2 slice: explicit predicates,
three-valued truth inspection, Boolean logic and guarded scalar piecewise
functions. Its versioned limits defer piecewise calculus and implicit inference of
all algebraic domains. [v0.6](specs/v0.6.md) now retains explicit scoped requirements
through scalar composition, calls, substitution and plotting. The
[conditions](../docs/guides/conditions.md) and [assumptions](../docs/guides/assumptions.md)
guides describe supported workflows. The owner prioritized usable editing and
cell execution next; that host milestone is delivered under
[ADR 0008](../docs/decisions/0008-vscode-and-jupyter-hosts.md). Conditional
solution/result contracts remain the next mathematical foundation;
conditional calculus and structured algebra still need specifications.

## Related documents and references

The repository's vision, roadmap and operating instructions follow this direction.
The v0 spec and ADR 0001 record the starting point; this direction supersedes
ADR 0002's permanent ASCII-only rule for future design.
References: [v0 spec](specs/v0.md),
[Wolfram expression model](https://reference.wolfram.com/language/guide/Expressions.html.en),
[Wolfram evaluation rules](https://reference.wolfram.com/language/tutorial/Evaluation.html.en),
[SymPy symbols and substitution](https://docs.sympy.org/latest/tutorials/intro-tutorial/gotchas.html).
