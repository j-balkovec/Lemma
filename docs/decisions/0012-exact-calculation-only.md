# 0012: Keep Lemma focused on exact calculation

Status: Accepted by owner direction, 2026-11-29.

## Decision

Lemma is a language for exact calculation. Plotting, plot sampling and plot
rendering are out of scope. The language no longer reserves `plot`; users may
define it as an ordinary name. The removal is specified by
[v0.7](../../kernel/specs/v0.7.md). The Python/SymPy calculation core and the
editor host remain independent.

This decision supersedes [ADR 0004](0004-plot-values-and-host-rendering.md) and
[ADR 0005](0005-matplotlib-plot-host.md). Those decisions and historical language
versions remain as records of earlier releases, not current capabilities.
