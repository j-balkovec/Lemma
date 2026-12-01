Historical record. Superseded by ADR 0010. Not current syntax or instructions.

# 0009: Portable, explicit notebook presentation

Status: Superseded by 0010.

[ADR 0010](0010-editor-first-host.md) records the current host direction.

Historical notebook-host decision. Its presentation implementation has been
retired; consult ADR 0010 for the current host direction.

## Context

The owner wants inline plots, readable mathematics and an explicit plain-text
option beneath notebook cells. Two live notebooks still used host 0.1.0 after
0.1.1 was installed; output transport tests did not prove visible frontend results.
Keep v0.6 mathematics and all core presentation contracts unchanged.

## Decision

Host 0.2.0 emits self-contained HTML. Plots embed the computed PNG, retaining
PNG/plain-text alternatives. Equations use native MathML converted from the
existing LaTeX by optional `latex2mathml` (MIT, pure Python, no transitive runtime
dependencies). No browser scripts, CDN requests, external TeX installation or
new graphical editor are needed. HTML escapes source/text, validates generated
MathML against an element/attribute allowlist, bounds conversion, and falls back
to readable text when a formula cannot be converted safely.

Outputs align left, inherit theme colors, scroll long equations, and offer text
and LaTeX disclosure panels. Automatic mode uses text for function definitions,
including shape-generic templates whose core LaTeX is only a definition marker.
Do not evaluate functions again merely to manufacture a display equation.

Comment directives belong to the notebook host, not the language grammar:
`#% display auto`, `#% display text`, `#% display math` (or `latex`), and
`#% font-size 18` (12–32 px). They apply to one cell and never leak to another.
Text mode offers only plain text for mathematical values; plots remain images.
Invalid directives fail before any lines execute. Silent requests retain state
without rendering. Domain requirements remain visible in every representation.

Kernel picker names include the host version; output metadata and HTML identify
the producing host. Setup explicitly offers kernel selection. Detect legacy
plot bundles and explain that updating registration does not update a live
process. Preserve running state; switching/restarting remains a deliberate user
action. Saved output migration may change only presentation bundles, preserving
source, execution counts, mathematical values, PNG bytes and user metadata.

## Alternatives and consequences

- Keeping only LaTeX/PNG leaves layout and old-kernel confusion unresolved.
- A custom KaTeX renderer would require browser assets, fonts and renderer
  selection configuration. Native MathML plus ordinary HTML is smaller and
  portable; conversion coverage needs explicit fallback tests.
- A new notebook controller or results/chat panel duplicates existing transport
  and adds unnecessary state. Retain the standard Jupyter kernel.

`playwright-core` is a pinned Apache-2.0 development dependency for testing the
actual installed VS Code renderer over a loopback debugging port in an isolated
test profile. It downloads no browser. Verify real rendered images, MathML
geometry and text disclosure controls, alongside existing core/protocol checks.

References: [latex2mathml](https://github.com/roniemartinez/latex2mathml),
[VS Code notebook output](https://code.visualstudio.com/api/extension-guides/notebook#output-types).

Dependency evidence inspected on 2026-11-28: latex2mathml 3.81.1 reports MIT,
Python 3.10+ and no runtime dependencies; playwright-core 1.65.1 reports
Apache-2.0 and Node 20+. They are respectively an optional notebook dependency
and a development-only renderer-test dependency. Installed-editor verification
uses VS Code 1.148.0; no public release or license decision is implied.
