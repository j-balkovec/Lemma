# Roadmap

Each milestone ends in something I would actually use. Language milestones follow [kernel/LANGUAGE_DESIGN.md](../kernel/LANGUAGE_DESIGN.md); specs are written with examples before code.

Status: ✅ done, 🚧 in progress, unmarked = not started.

## L0: v0 language ✅

The [v0 spec](specs/lemma-math.md): definitions, derivatives, integrals, limits, sums, `solve`, `simplify`, `expand`, `factor`, numeric values, located errors. Proven first by spike S3 ([ADR 0001](decisions/0001-lemma-math-on-sympy.md)).

## L1: Language foundation ✅

[v0.2](../kernel/specs/v0.2.md): typed mathematical values, reusable functions and derivative functions (`g = f'`), composable calculus forms (`diff`, `integrate`, `limit`, `sum`), simultaneous substitution with `at(...)`, documented binding and evaluation rules. Validated with a neuron loss and gradients checked against finite differences.

## L2: Structured math 🚧

[v0.3](../kernel/specs/v0.3.md): lists, one-based indexing, vectors, matrices, dot products, elementwise operators, `linsolve`, shape diagnostics. Implemented; six regression tests are still failing on purpose (substitution shadowing, calculus metadata, derivative presentation, diagnostic spans) and need fixing before L2 is done.

## L3: Symbolic programming

Local bindings, reusable modules, mappings, conditions and piecewise functions, assumptions, specified transformation rules. Validate ReLU boundary behaviour, conditional identities and reusable math code.

## L4: Breadth and tooling

- Mathematical breadth as examples demand: probability, optimisation, differential equations, plotting values, numerical workloads.
- Packaging and releases: an installable package with versioned releases.
- A terminal host: run a Lemma file, and an interactive prompt.
- A file extension for Lemma programs (still undecided).
- Editor support: syntax highlighting first, then a language server.

## Later: Rust core

Rewrite the language core in Rust once the semantics have settled, keeping the Python implementation and its tests as the reference. See [ADR 0003](decisions/0003-rust-rewrite.md) for the reasons, the open question of the algebra backend, and the proposed order.

## Later, maybe

- Units (`3 m/s * 2 s`)
- Unicode and LaTeX-style input, once identifier normalization and source coordinates are specified
- Plot values (`plot f(x), x in -5..5`)
