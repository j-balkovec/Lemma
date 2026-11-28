# Vision

## One line

A small, precise language for writing math the way you would on a whiteboard, where math is something you *compute*, not just typeset.

## Who it is for

Me first. A technical person who writes derivations and small numerical experiments, and is tired of switching between a CAS's bracket syntax, a Python notebook full of `sympy.Symbol`, and LaTeX that cannot compute anything.

## The differentiator

Plenty of tools render math, and plenty compute it. Few let you write `f(x) = x^2 sin(x)`, then `f'(x)`, then `g = f'` and `g(pi)`, and get exact answers back from text you would happily write by hand. That is the core of Lemma. Everything else supports it.

## Principles

1. **Whiteboard notation over function-call notation.** `f'(x)` beats `diff(f(x), x)`; `2x` and `x sin(x)` just work.
2. **Precise when it matters.** Ambiguous input is an error with a suggestion, never a silent guess. Exact arithmetic by default.
3. **Errors are values.** Every mistake comes back with a line, a column and a hint. No stack traces, no crashes.
4. **Plain text is the source of truth.** Lemma programs are readable, diffable text files.
5. **Own the meaning, borrow the algebra.** Lemma defines its values, scopes and evaluation rules in Python; SymPy supplies the algebra and scalar rendering. This is the chosen architecture ([ADR 0003](decisions/0003-python-sympy-core.md)).
6. **A language first.** The core is a library with no opinions about editors, terminals or documents. Hosts are built on top of it.
7. **Fast feedback.** Established scalar acceptance cases stay under 200 ms p95 in a warm process. Plot capture, sampling, rendering and cold start have [separate measured scopes](benchmarks/s1-integration.md); expensive or oscillatory computations need explicit limits.

## Ambition

Wolfram is the reference for ambition and coherence, not a compatibility target.
The aim is one readable scientific workflow: derive a model, state its assumptions
and units, solve or approximate it, plot it, compare observations and reproduce
the result. That includes probability, statistics, numerical linear algebra,
differential equations and selected advanced physics packages.

S0 correctness fixes, S1 plotting and the first S2 slice of predicates/piecewise
functions and scoped assumptions/conditional scalars are delivered. The
[roadmap](roadmap.md) and [delivery plan](plans/scientific-language.md)
define the sequence and proof of completion. Ambition does not imply a universal
solver: each supported problem family needs independent mathematical validation,
clear domains, numerical diagnostics and explicit limitations.

## Non-goals (for now)

- Writing a computer algebra system from scratch
- Full Wolfram Language or Mathematica compatibility
- A graphical editor of our own (editors are hosts built on the library)
- Executing arbitrary Python from Lemma programs
- Cloud, accounts or telemetry of any kind

Adding anything from this list requires editing this file first.
