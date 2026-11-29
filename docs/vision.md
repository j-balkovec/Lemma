# Vision

## One line

A small, precise language for writing math the way you would on a whiteboard, where math is something you _compute_, not just typeset.

## Who it is for

A technical person who writes derivations and small numerical experiments and
wants readable mathematical notation, exact computation and useful feedback in
one environment.

## The differentiator

Lemma lets you write `f(x) = x^2 sin(x)`, then `f'(x)`, then `g = f'` and
`g(pi)`, and get exact answers from text that reads like mathematics. That is
the core of Lemma. Everything else should make that workflow clearer and easier
to use.

## Principles

1. **Whiteboard notation over function-call notation.** `f'(x)` beats `diff(f(x), x)`; `2x` and `x sin(x)` just work.
2. **Precise when it matters.** Ambiguous input is an error with a suggestion, never a silent guess. Exact arithmetic by default.
3. **Errors are values.** Every mistake comes back with a line, a column and a hint. No stack traces, no crashes.
4. **Plain text is the source of truth.** Lemma programs are readable, diffable text files.
5. **Own the meaning, borrow the algebra.** Lemma defines its values, scopes and evaluation rules in Python; SymPy supplies the algebra and scalar rendering. This is the chosen architecture ([ADR 0003](decisions/0003-python-sympy-core.md)).
6. **An editor-first experience, with an independent language core.** The VS Code
   extension is the primary interface; the Python/SymPy core remains reusable
   and owns language semantics.
7. **Fast feedback.** Established scalar acceptance cases stay under 200 ms p95 in a warm process. Plot capture, sampling, rendering and cold start have [separate measured scopes](benchmarks/s1-integration.md); expensive or oscillatory computations need explicit limits.

## Product direction

The primary workflow is a plain-text `.lemma` program beside a session panel
that makes executed variables, their definitions and their mathematical values
easy to inspect. This is an editor extension, not a new standalone editor.
The first inspector workflow runs the current buffer explicitly in a fresh
session and marks its values stale after edits; automatic execution while typing
is not part of the current contract.

The ambition remains one readable scientific workflow: derive a model, state
assumptions and units, solve or approximate it, plot it, compare observations
and reproduce the result. Lemma may take inspiration from Lean's clarity and
structured feedback, but it is not currently a proof assistant and does not
provide formal proof checking.

S0 correctness fixes, S1 plotting and the first S2 slice of predicates/piecewise
functions and scoped assumptions/conditional scalars are delivered. The
[roadmap](roadmap.md) and [delivery plan](plans/scientific-language.md)
define the sequence and proof of completion. Ambition does not imply a universal
solver: each supported problem family needs independent mathematical validation,
clear domains, numerical diagnostics and explicit limitations.

## Non-goals (for now)

- Writing a computer algebra system from scratch
- Full Wolfram Language or Mathematica compatibility
- A standalone graphical editor built from scratch
- Executing arbitrary Python from Lemma programs
- Cloud, accounts or telemetry of any kind

Adding anything from this list requires editing this file first.
