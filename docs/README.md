# Documentation

Lemma's maintained implementation is Python/SymPy. S0 correctness fixes and S1
plotting are delivered; v0.5 adds the first S2 slice of conditions and piecewise
functions; v0.6 adds scoped assumptions and retained conditional scalar results.
The local VS Code extension and standard Jupyter kernel are delivered under
[ADR 0008](decisions/0008-vscode-and-jupyter-hosts.md). Remaining S2 work and S3–S6
are planned extensions.

## Start here

| Task | Read |
| --- | --- |
| Run the language from Python | [Kernel README and public API](../kernel/README.md) |
| Edit in VS Code or execute notebook cells | [Editor and notebook guide](guides/vscode-notebooks.md) |
| Export a graph | [Plotting guide](guides/plotting.md) |
| Use conditions and piecewise functions | [Conditions guide](guides/conditions.md) |
| Simplify under explicit domains | [Scoped assumptions guide](guides/assumptions.md) |
| Try complete programs | [Executable examples](../kernel/examples/README.md) |
| Find exact language rules | [Versioned specifications](../kernel/specs/README.md) |
| See what is built and what is next | [Roadmap](roadmap.md) |
| Work on the repository | [Agent operating manual](AGENTS.md) and [engineering standards](engineering.md) |

## Design and delivery

- [Vision](vision.md): product goals, performance budgets and non-goals.
- [Architecture](architecture.md): core/host boundaries and evaluation pipeline.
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
- [Editor/notebook implementation record](plans/vscode-notebooks.md): delivered
  host scope, packaging, validation and remaining usability work.
- [Notebook presentation repair](plans/notebook-presentation.md): inline images,
  HTML/MathML/text controls, saved-output migration and visible frontend evidence.
- [Repository organization record](plans/repository-organization.md): this layout
  cleanup and verification.

## Supporting material

- [Research index](research/README.md): sourced proposals and historical v0.3 notes.
- [Benchmark evidence](benchmarks/README.md): readable reports and preserved raw data.
- [Generated plot examples](examples/): images used by the plotting guide;
  executable source programs live in the kernel examples.
- [Historical spikes](../spikes/README.md) and [branding](../branding/README.md).

Specifications own implemented behavior. Guides explain how to use it; research
and future plans do not introduce supported APIs.
