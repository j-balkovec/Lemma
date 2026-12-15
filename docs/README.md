# Documentation

Lemma v0.17 is the current implemented language; the VS Code extension is the
primary host. Start with the [language guide](guides/language.md),
[language reference](reference/index.md), [VS Code guide](guides/vscode.md),
[roadmap](roadmap.md), or [agent manual](AGENTS.md). Specifications and accepted
ADRs define behavior; historical records and proposals are not current APIs.

## Specifications

- [README](../kernel/specs/README.md) — index.
- [v0.2](../kernel/specs/v0.2.md) — historical version; later specifications supersede conflicting behavior.
- [v0.3](../kernel/specs/v0.3.md) — historical version; later specifications supersede conflicting behavior.
- [v0.4](../kernel/specs/v0.4.md) — historical version; later specifications supersede conflicting behavior.
- [v0.5](../kernel/specs/v0.5.md) — historical version; later specifications supersede conflicting behavior.
- [v0.6](../kernel/specs/v0.6.md) — historical version; later specifications supersede conflicting behavior.
- [v0.7](../kernel/specs/v0.7.md) — historical version; later specifications supersede conflicting behavior.
- [v0](../kernel/specs/v0.md) — historical version; later specifications supersede conflicting behavior.
- [v0.10](specs/v0.10.md) — implemented; conflicting syntax superseded by v0.12.
- [v0.11](specs/v0.11.md) — implemented; conflicting syntax superseded by v0.12.
- [v0.12](specs/v0.12.md) — implemented syntax rules.
- [v0.13](specs/v0.13.md) — bounded scalar case-split arithmetic.
- [v0.14](specs/v0.14.md) — bounded explicit numerical precision.
- [v0.15](specs/v0.15.md) — certified exact polynomial root brackets.
- [v0.16](specs/v0.16.md) — sampled trapezoidal integration.
- [v0.17](specs/v0.17.md) — bounded exact mechanical quantities.
- [v0.18](specs/v0.18.md) — draft: guarded function definitions and their derivatives.
- [v0.8](specs/v0.8.md) — partially superseded proposal.
- [v0.9](specs/v0.9.md) — implemented; extended by later versions.

## Architecture decisions

- [0001: Lemma Math is a syntax layer over SymPy, not a new CAS](decisions/0001-lemma-math-on-sympy.md) — proposed, historical.
- [0002: Math input is ASCII Lemma syntax; LaTeX is output, plus a small alias set](decisions/0002-math-input-syntax.md) — proposed, partly superseded.
- [0003: Keep the language core in Python with SymPy](decisions/0003-python-sympy-core.md) — accepted.
- [0004: Plot values, bounded sampling and host rendering](decisions/0004-plot-values-and-host-rendering.md) — superseded by 0012.
- [0005: Optional Matplotlib host and isolated plot export](decisions/0005-matplotlib-plot-host.md) — superseded by 0012.
- [0006: Explicit predicates and ordered scalar piecewise expressions](decisions/0006-conditions-and-piecewise.md) — accepted.
- [0007: Scoped assumptions with explicit conditional values](decisions/0007-scoped-assumptions.md) — accepted.
- [0008: Native VS Code editing and a standard Jupyter kernel](decisions/0008-vscode-and-jupyter-hosts.md) — superseded by 0010.
- [0009: Portable, explicit notebook presentation](decisions/0009-notebook-presentation.md) — superseded by 0010.
- [0010: Make the VS Code extension Lemma's primary host](decisions/0010-editor-first-host.md) — accepted; execution policy partly superseded by 0013.
- [0011: Run programs in an explicit VS Code session inspector](decisions/0011-vscode-session-inspector.md) — accepted; execution policy partly superseded by 0013.
- [0012: Keep Lemma focused on exact calculation](decisions/0012-exact-calculation-only.md) — accepted.
- [0013: Schedule trusted editor runs](decisions/0013-automatic-editor-runs.md) — accepted.
- [ADR 0014: v0.8 naming, piecewise forms and exact operations](decisions/0014-v08-syntax.md) — accepted specification; conflicting parts superseded by 0016.
- [ADR 0015: calculus results as Lemma values](decisions/0015-calculus-results.md) — accepted; conflicting parts superseded by 0016.
- [ADR 0016: v0.12 language-wide syntax rules](decisions/0016-v012-syntax-rules.md) — accepted.
- [0017: Package portable Python dependencies](decisions/0017-portable-python-runtime.md) — accepted.
- [0018: Begin numerical roots with exact rational brackets](decisions/0018-certified-root-brackets.md) — implemented bounded slice.
- [0019: Integrate sampled data by exact trapezoids](decisions/0019-sampled-trapezoidal-integration.md) — implemented bounded slice.
- [0020: Exact mechanical quantities as distinct values](decisions/0020-exact-mechanical-quantities.md) — implemented bounded slice.

## Guides

- [Scoped assumptions in v0.6](guides/assumptions.md) — historical syntax.
- [Calculus workflows](guides/calculus.md) — current.
- [Working with requirements and case splits](guides/requirements.md) — current.
- [Conditions and piecewise functions in v0.5](guides/conditions.md) — historical syntax.
- [Getting started with Lemma](guides/language.md) — current.
- [Migrating to v0.12](guides/migrating-to-v0.12.md) — current.
- [Migrating from v0.7 to v0.9](guides/migrating-to-v0.9.md) — historical syntax.
- [Lemma in VS Code](guides/vscode.md) — current.

## Plans and reviews

- [VS Code extension UX review](plans/extension-ux-review.md) — historical review; some items delivered.
- [Cursor-following info panel](plans/info-panel.md) — partially delivered; remaining work proposed.
- [Machine-learning losses](plans/ml-losses.md) — dogfood findings and proposed packets.
- [Repository organization](plans/repository-organization.md) — historical record.
- [S0 and S1 implementation record](plans/s0-s1-implementation.md) — historical record.
- [S2 scoped assumptions and retained domains](plans/s2-assumptions.md) — historical record.
- [S2 first slice: conditions and piecewise expressions](plans/s2-conditions.md) — historical record.
- [Scientific-language delivery plan](plans/scientific-language.md) — long-term proposal; earlier milestone status historical.
- [Syntax coherence review](plans/syntax-coherence.md) — historical decision review.
- [Syntax redesign brief](plans/syntax-redesign-brief.md) — historical brief.
- [Syntax redesign proposal](plans/syntax-redesign-proposal.md) — historical proposal.
- [Current backlog](plans/todo.md) — current backlog.

## Reports and research

- [Benchmark and compatibility evidence](benchmarks/README.md) — benchmark evidence or navigation.
- [Scoped assumptions: verification and measurements](benchmarks/s2-assumptions.md) — historical evidence.
- [First S2 slice: performance and compatibility](benchmarks/s2-conditions.md) — historical evidence.
- [Per-line cache benchmark](benchmarks/snapshot-cache.md) — benchmark evidence or navigation.
- [Research](research/README.md) — research or navigation.
- [Physics, quantities and numerical computing](research/physics-and-numerics.md) — research or navigation.
- [Statistics and data: research and proposed scope](research/statistics-and-data.md) — research or navigation.
- [Collections and indexing research](research/structured-math/01-collections-indexing.md) — research or navigation.
- [Elementwise operations and broadcasting research](research/structured-math/02-elementwise-broadcasting.md) — research or navigation.
- [Vector and matrix notation research](research/structured-math/03-vector-matrix-notation.md) — research or navigation.
- [SymPy structured backend research](research/structured-math/04-sympy-structured.md) — research or navigation.
- [Shape and index diagnostic UX](research/structured-math/05-shape-error-ux.md) — research or navigation.
- [Structured-math research](research/structured-math/README.md) — research or navigation.
- [Repository state audit](../reports/state-audit-2026-12.md) — dated historical report.

## Other entry points

- [Lemma authoring skill](../.claude/skills/lemma/SKILL.md) for agents writing `.lemma` programs.
- [Wiki landing page draft](wiki/Home.md) and [maintenance notes](wiki/README.md).
- [Vision](vision.md), [architecture](architecture.md), [engineering standards](engineering.md), and [system requirements](system_requirements.md).
- [Kernel and Python API](../kernel/README.md), [language direction](../kernel/LANGUAGE_DESIGN.md), and [changelog](../CHANGELOG.md).
- [Historical spikes](../spikes/README.md), [branding](../branding/README.md), and [benchmark data](benchmarks/data/).
