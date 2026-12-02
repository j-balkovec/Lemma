# Documentation

Lemma's maintained implementation is Python/SymPy. The VS Code extension is
the primary host and provides a cursor-following Infoview and automatic or
manual runs. The [language reference](reference/index.md) is the starting
point for using the implemented language; the remaining S2 work and S3–S6 are
future work.

## Start here

| Task                                   | Read                                                                            |
| -------------------------------------- | ------------------------------------------------------------------------------- |
| Learn the language                     | [Language guide](guides/language.md)                                            |
| Run the language from Python           | [Kernel README and public API](../kernel/README.md)                             |
| Edit Lemma programs in VS Code         | [VS Code guide](guides/vscode.md)                                               |
| Use conditions and explicit domains    | [Logic and domains reference](reference/logic-domains.md)                       |
| Do calculus, systems and ODEs         | [Calculus guide](guides/calculus.md)                                            |
| Update programs to v0.12 syntax       | [v0.12 migration guide](guides/migrating-to-v0.12.md)                           |
| Try a complete program                 | [Example program](../kernel/examples/main.lemma)                               |
| Find exact language rules              | [Versioned specifications](../kernel/specs/README.md)                           |
| Look up implemented language behavior  | [Language reference](reference/index.md)                                        |
| See what is built and what is next     | [Roadmap](roadmap.md)                                                           |
| Work on the repository                 | [Agent operating manual](AGENTS.md) and [engineering standards](engineering.md) |

## Design and delivery

- [Vision](vision.md): product goals, performance budgets and non-goals.
- [Architecture](architecture.md): core/host boundaries and evaluation pipeline.
- [Editor-first host decision](decisions/0010-editor-first-host.md): primary
  host direction.
- [VS Code session inspector](decisions/0011-vscode-session-inspector.md):
  explicit execution, worker limits, panel behavior and offline math rendering.
- [Portable Python runtime](decisions/0017-portable-python-runtime.md): interpreter discovery and bundled dependencies.
- [Automatic editor runs](decisions/0013-automatic-editor-runs.md): trusted workspace scheduling and cancellation.
- [v0.9 specification](specs/v0.9.md): implemented built-in capitalization.
- [v0.10 specification](specs/v0.10.md): conditional structured results and exact linear algebra.
- [v0.11 specification](specs/v0.11.md): Infinity, calculus results as Lemma values, multivariable calculus, systems and ODEs.
- [v0.12 specification](specs/v0.12.md): syntax coherence: calls, relations, variable lists, names and display.
- [v0.8 specification](specs/v0.8.md): broader proposed changes, apart from naming adopted in v0.9.
- [Migration guide](guides/migrating-to-v0.9.md): direct migration from v0.7 to v0.9.
- [v0.8 syntax decision](decisions/0014-v08-syntax.md): naming, options and piecewise forms.
- [Calculus results decision](decisions/0015-calculus-results.md): Infinity, predicate requirements and case splits.
- [v0.12 syntax rules](decisions/0016-v012-syntax-rules.md): the language-wide rules behind v0.12.
- [Language direction](../kernel/LANGUAGE_DESIGN.md): long-term language design.
- [System requirements](system_requirements.md): host and editor requirements;
  consult the roadmap and guide for delivered scope.
- [Repository ADRs](decisions/): architecture and dependency decisions, each with
  its own status. Language-level decisions live with the specifications.
- [Scientific-language plan](plans/scientific-language.md): S0–S6 dependencies,
  acceptance gates and open decisions.
- [S0/S1 implementation record](plans/s0-s1-implementation.md): delivered changes,
  validation and limits.
- [First S2 implementation record](plans/s2-conditions.md): v0.5 contracts,
  compatibility limits and verification.
- [Scoped assumptions implementation record](plans/s2-assumptions.md): v0.6
  requirements, validation and consequences for future solver/results design.
- [Info panel plan](plans/info-panel.md): proposed cursor-following results and scope.
- [Extension UX review](plans/extension-ux-review.md): prioritized observed issues and scenarios.
- [Backlog](plans/todo.md): the owner's working list of next steps.
- [Syntax redesign brief](plans/syntax-redesign-brief.md): the owner's open design questions.
- [Syntax redesign proposal](plans/syntax-redesign-proposal.md): options, migration estimates and recommendations.
- [Changelog](../CHANGELOG.md): the owner's project history.
- [Repository organization record](plans/repository-organization.md): this layout
  cleanup and verification.

## Supporting material

- [Research index](research/README.md): sourced proposals and historical v0.3 notes.
- [Benchmark evidence](benchmarks/README.md): readable reports and preserved raw data.
- [Historical spikes](../spikes/README.md) and [branding](../branding/README.md).

Specifications own implemented behavior. Guides explain how to use it; research
and future plans do not introduce supported APIs.
