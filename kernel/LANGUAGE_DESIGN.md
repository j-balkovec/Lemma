# Lemma Math as an independent language

**Status:** Direction and milestone plan approved; v0.2 language foundation implemented.
**Date:** 2026-11-27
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
   repository extraction, the language file extension, and platform support need decisions.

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
library use precedes terminal and editor hosts; no protocol or CLI is added here.
Additional notation increases lexical ambiguity and source-mapping work.
One expression model makes composition predictable, but evaluation timing and
bound-variable capture must be settled before exposing new function behavior.
The Python/SymPy backend and synchronous library remain; execution isolation belongs
to a host. Any new runtime dependency still needs a separate decision.
Matching Wolfram's breadth is a long-term ambition with no feature-parity promise.

## Milestones and acceptance

1. **Language foundation:** expression-valued calculus, explicit substitution,
   reusable function/gradient values, and documented binding/evaluation semantics.
   Specify syntax with examples before coding. Validate a scalar neuron loss,
   symbolic gradients, gradients evaluated at parameter values, and one update.
   Check gradients against independent finite differences and pin numeric results.
2. **Structured math:** lists, indexing, vectors, matrices, dot products,
   elementwise operations, and shape diagnostics. Validate a multi-input neuron,
   batch loss, and a linear-system program without expanding scalar formulas by hand.
3. **Symbolic programming:** local bindings, reusable modules, mappings,
   conditions/piecewise functions, assumptions, and specified transformation rules.
   Validate ReLU boundary behavior, conditional identities, and reusable math code.
4. **Mathematical breadth and tooling:** extend through probability, optimization,
   differential equations, plotting values, and numerical workloads as examples demand.
   Add independent packaging/release checks, a terminal host, then editor tooling.

## Language-foundation implementation

The v0.2 specification and executable reference cases implement the first milestone.
They define eager capture, reusable functions, composable calculus, and simultaneous
substitution, retaining existing precision/domain defaults and display APIs.
The semantic-value API is additive; no caller changes are required.
Tests cover scope hygiene, symbolic/numeric agreement, independent finite differences,
diagnostics, v0 regression cases, and the established S3 performance budget.
The next milestone is structured math. Indexing, shapes, vector/matrix multiplication,
and elementwise/broadcasting rules require their own explicit specification first.

## Related documents and references

The repository's vision, roadmap and operating instructions follow this direction.
The v0 spec and ADR 0001 record the starting point; this direction supersedes
ADR 0002's permanent ASCII-only rule for future design.
References: [v0 spec](../docs/specs/lemma-math.md),
[Wolfram expression model](https://reference.wolfram.com/language/guide/Expressions.html.en),
[Wolfram evaluation rules](https://reference.wolfram.com/language/tutorial/Evaluation.html.en),
[SymPy symbols and substitution](https://docs.sympy.org/latest/tutorials/intro-tutorial/gotchas.html).
