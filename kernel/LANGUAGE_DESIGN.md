# Lemma Math as an independent language

**Status:** Product direction confirmed; architecture and milestones proposed.
**Date:** 2026-11-27
**Decider:** Jakob

## Context

Lemma has two products: a notebook application and a mathematical language.
The language should support substantial mathematical computation independently
of the application. Wolfram is a reference for ambition and coherence.
Easy typing is a preference alongside readability, precision, and expressiveness.
ASCII-only input is no longer a permanent constraint; Unicode and LaTeX-style
forms are candidates when their grammar and meaning are specified.
This direction supersedes the earlier ASCII-only requirement for future design.
The current v0 implementation and its compatibility guarantees remain unchanged.

## Decision proposed

1. Give Lemma Math its own language specification, versions, tests, examples,
   documentation, and distributable package. The app consumes a versioned API.
2. Keep the language core free of notebook, Markdown, AppKit, transport, and I/O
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
| App-specific syntax wrapper | Small implementation and integration surface | App needs can constrain language composition and reuse |
| Independent language using established math engines | Own semantics and tooling; reuse algebra algorithms | Requires a specification, runtime value model, and compatibility policy |
| New language and new algebra engine together | Full implementation control | Much larger algorithm and validation effort |

Recommend the independent language with SymPy as the initial algebra backend.
The existing AST and pure library are a starting point. Backend-specific values
are currently internal to evaluation; a richer semantic layer should grow incrementally.

## Trade-offs and consequences

Language work gets its own milestones, separate from app releases. Standalone
library use precedes terminal and editor hosts; no protocol or CLI is added here.
Additional notation increases lexical ambiguity and source-mapping work.
One expression model makes composition predictable, but evaluation timing and
bound-variable capture must be settled before exposing new function behavior.
The initial backend and synchronous library remain; execution isolation belongs
to a host. Any new runtime dependency still needs a separate decision.
Matching Wolfram's breadth is a long-term ambition with no feature-parity promise.

## Proposed milestones and acceptance

1. **Language foundation:** expression-valued calculus, explicit substitution,
   reusable function/gradient values, and documented binding/evaluation semantics.
   Specify syntax with examples before coding. Validate a scalar neuron loss,
   symbolic gradients, gradients evaluated at parameter values, and one update.
   Check gradients against independent finite differences and pin numeric results.
2. **Structured math:** lists, indexing, vectors, matrices, dot products,
   elementwise operations, and shape diagnostics. Validate a multi-input neuron,
   batch loss, and a linear-system notebook without expanding scalar formulas by hand.
3. **Symbolic programming:** local bindings, reusable modules, mappings,
   conditions/piecewise functions, assumptions, and specified transformation rules.
   Validate ReLU boundary behavior, conditional identities, and reusable math code.
4. **Mathematical breadth and tooling:** extend through probability, optimization,
   differential equations, plotting values, and numerical workloads as examples demand.
   Add independent packaging/release checks, a terminal host, then editor tooling.

## Next implementation plan for review

The next checkpoint is a v0.2 semantic specification and executable reference cases.
Keep proposed syntax clearly marked until approved. Define immediate versus
deferred definitions, scope/capture, substitution, function values, and how calculus
composes. Review precision, domains, reserved names, and ambiguity policy explicitly.
Then extend the AST/parser, evaluator, operations, and public values only as required
by those cases; keep the existing Session display interface compatible.
Tests must cover scope hygiene, substitution order, symbolic/numeric agreement,
diagnostic locations, existing v0 behavior, and the established performance budget.
Read and review every affected caller before changing public types.

## Parent-document follow-ups and references

The parent vision, roadmap, language spec, operating instructions, and ADRs 0003/0005
need alignment with this direction. They are listed here because this worktree's
authorized write scope remains kernel-only. No parent document is changed here.
References: [v0 spec](../docs/specs/lemma-math.md),
[Wolfram expression model](https://reference.wolfram.com/language/guide/Expressions.html.en),
[Wolfram evaluation rules](https://reference.wolfram.com/language/tutorial/Evaluation.html.en),
[SymPy symbols and substitution](https://docs.sympy.org/latest/tutorials/intro-tutorial/gotchas.html).
