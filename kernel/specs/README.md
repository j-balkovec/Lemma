# Language specifications

The maintained release is **v0.7**. Read versions cumulatively: each extension
states its compatibility changes and otherwise preserves earlier rules.

| Version | Scope |
| --- | --- |
| [v0](v0.md) | Original scalar-language draft and historical open questions |
| [v0.2](v0.2.md) | Semantic values, eager capture, composable calculus and substitution; resolves v0 ambiguities |
| [v0.3](v0.3.md) | Lists, vectors, matrices, indexing, broadcasting, linear algebra and exact diagnostics |
| [v0.4](v0.4.md) | Plot capture, inference, bounded sampling, domains and source identity |
| [v0.5](v0.5.md) | Explicit predicates, logic and scalar piecewise functions; versioned reserved names and conditional-calculus restriction |
| [v0.6](v0.6.md) | Scoped finite-real/sign/integer assumptions and retained conditional scalars |
| [v0.7](v0.7.md) | Exact calculation; removes visualization and frees `plot` as an ordinary name |
| [v0.8](../../docs/specs/v0.8.md) | Specified, not implemented: canonical naming, migration, piecewise syntax, options and new exact operations |
| [v0.9](../../docs/specs/v0.9.md) | In progress: canonical built-in capitalization without transitional aliases |

Language-level decisions:

- [Semantic values](decisions/0001-semantic-values.md).
- [Structured values and shape-aware evaluation](decisions/0002-structured-values.md).

[Repository ADRs](../../docs/decisions/) cover the Python/SymPy architecture and
editor host. [Executable examples](../tests/fixtures/programs/) demonstrate supported
programs. The [roadmap](../../docs/roadmap.md) distinguishes delivered S2 conditions
and explicit assumptions from remaining solution sets, precision/options, modules
and other foundations.
