Historical record. Superseded by ADR 0010. Not current syntax or instructions.

# 0008: Native VS Code editing and a standard Jupyter kernel

Status: Superseded by 0010.

[ADR 0010](0010-editor-first-host.md) records the current host direction.

Historical decision and implementation record. Jupyter support is no longer
maintained; consult ADR 0010 for the current host direction.

## Context and decision

The owner prioritized using Lemma in VS Code over further solver breadth, followed
by notebook execution one cell at a time. Keep the Python/SymPy core pure and its
v0.6 public results intact. Assign `.lemma` and language id `lemma` to source files.
Existing `.txt` examples remain valid source and are not reassociated globally.

Use a TypeScript extension with native language-feature providers and TextMate
highlighting. A bounded Python worker uses the reference parser for source symbols
and syntax errors; it never evaluates while typing. A shared help catalog serves
both editor and notebook completion. Preserve code-point coordinates in Python and
translate them explicitly to VS Code UTF-16 positions. No third-party runtime npm
libraries, LSP framework or custom webview is needed for this first editor host.

Use standard `.ipynb` files and an optional ipykernel-based Lemma kernel, rather
than invent a notebook format. ipykernel/Jupyter transport are established BSD
licensed host dependencies; nbformat validates the standard example format.
Matplotlib remains the separate optional renderer under ADR 0005. They do not
become core dependencies. Core package=false/import policy remains unchanged.

Each kernel owns one Session. Evaluate cells only on explicit execute requests,
preserve prior successful lines, stop on the first error, and publish text/LaTeX
plus optional PNG. Errors carry Lemma coordinates/suggestions, not Python traces.
Since host v0.1.1, plot output contains PNG and a plain-text fallback, without a
competing LaTeX summary: [VS Code's default display order](https://github.com/microsoft/vscode/blob/main/src/vs/workbench/contrib/notebook/common/notebookCommon.ts#L46)
prefers LaTeX to PNG. Other mathematical outputs retain text/LaTeX. Pure-core
plot presentations are unchanged.
Standard Jupyter interruption/restart controls manage execution; restart resets
all mathematical state. A notebook edit does not retroactively change captured
functions. Do not replay unrelated cells behind the user's back.

## Trust, distribution and limits

The VSIX build copies maintained Python sources into its payload. Python launches
are isolated and use fixed bundle paths, selected interpreters and argument arrays.
Background source analysis requires Workspace Trust and is parse-only, with
bounded input/output and deadlines. Untrusted workspaces retain static highlighting
and builtin help. Notebook execution remains explicit under the frontend's trust
controls. No arbitrary Python expressions, magics, shell commands or source eval
are added to Lemma.

Install kernelspecs into an explicit prefix or the selected environment by default.
The VS Code setup command explicitly chooses user-level registration for frontend
discovery; the CLI offers `--user` or `--prefix`. Existing registrations are
refreshed only when marked as Lemma-owned or using the exact same launcher.
The launcher records an absolute source/bundle path; refresh installation after
moving that payload. Local VSIX distribution is the deliverable; Marketplace
publishing and a public licensing decision are separate owner actions.

Source-based editor intelligence follows preceding source lines/cells, while kernel
completion reflects executed state. Live diagnostics initially report syntax and
statically checkable reserved definitions; shape/domain errors require execution.
Full LSP interoperability, debugger, safe arbitrary-CAS resource guarantees and
automatically reactive notebook execution remain future work.

## Dependency evidence

The maintained language remains SymPy-only. The optional `notebook` extra adds:

| Dependency | Tested version | License in installed metadata | Role |
| --- | --- | --- | --- |
| ipykernel | 7.4.0 | BSD-3-Clause | Standard kernel lifecycle, messages, interrupt/restart |
| nbformat | 5.11.1 | BSD 3-Clause | Validate/read the standard example notebook |
| jupyter-client (ipykernel dependency) | 8.10.0 | BSD 3-Clause | Kernelspec registration and real protocol test client |
| jupyter-core (ipykernel dependency) | 5.9.1 | BSD-3-Clause | Platform-correct user data paths |

Metadata inspected on 2026-11-28; ipykernel requires Python 3.11+, compatible with
the core's floor. The lockfile records the resolved transitive environment.
Matplotlib retains its existing optional role under ADR 0005. These packages are
installed into the selected interpreter, not vendored into the VSIX.

The extension has no runtime npm dependencies. Development-only tools are pinned
in its lockfile: TypeScript (Apache-2.0), VS Code/Node types, vsce, test-electron,
TextMate, Oniguruma and Prettier (MIT). Prettier supplies the formatting gate;
TextMate/Oniguruma execute the actual grammar in tests. A scoped minimatch 11.0.1
override in vsce removes the reported development-tool advisory
GHSA-g3hv-75wg-m249; `npm audit` reports zero vulnerabilities for this resolution.
This records direct tool/dependency evidence, not a public distribution licensing
decision or a guarantee about future dependency versions.

References: [VS Code language features](https://code.visualstudio.com/api/language-extensions/programmatic-language-features),
[Workspace Trust](https://code.visualstudio.com/api/extension-guides/workspace-trust),
[ipykernel](https://ipykernel.readthedocs.io/en/stable/api/ipykernel.html),
[Jupyter messaging](https://jupyter-client.readthedocs.io/en/stable/messaging.html).
