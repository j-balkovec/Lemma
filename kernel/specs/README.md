# Language specifications

The maintained release is **v0.4**. Read versions cumulatively: each extension
states its compatibility changes and otherwise preserves earlier rules.

| Version | Scope |
| --- | --- |
| [v0](v0.md) | Original scalar-language draft and historical open questions |
| [v0.2](v0.2.md) | Semantic values, eager capture, composable calculus and substitution; resolves v0 ambiguities |
| [v0.3](v0.3.md) | Lists, vectors, matrices, indexing, broadcasting, linear algebra and exact diagnostics |
| [v0.4](v0.4.md) | Plot capture, inference, bounded sampling, domains and source identity |

Language-level decisions:

- [Semantic values](decisions/0001-semantic-values.md).
- [Structured values and shape-aware evaluation](decisions/0002-structured-values.md).

[Repository ADRs](../../docs/decisions/) cover the Python/SymPy architecture and
optional host. [Executable examples](../examples/README.md) demonstrate supported
programs. The [roadmap](../../docs/roadmap.md) owns future stages; S2 is not yet a
language version or an implemented API.
