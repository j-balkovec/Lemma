# Current backlog

Working list, checked 2026-12-02; the [roadmap](../roadmap.md) owns milestone
direction. Dogfood real problems first and use what they expose to choose the
next mathematical packet. Items below are not delivery commitments.

<a id="next-language-docs-then-syntax"></a>

## Editor and Infoview

- Add pin and pause controls; distinguish changed lines within stale results.
- Improve long values and copying; offer notation examples in completion and
  hover, and explain eager capture near results when definitions change.
- Measure rendering on long files before deciding whether to optimize it.
- Inline result hints, `# =>` pin checks and diagnostic quick fixes are
  delivered (2026-12-15); measure whether hints need rendering limits on long files.

## Verification

- Test behavior in a genuinely untrusted VS Code workspace. The current trust
  helper has unit coverage, but extension-host tests disable Workspace Trust.
- Automate visual verification of the rendered webview; existing DOM and host
  tests do not establish its appearance in VS Code.

## Housekeeping and dependencies

- Decide whether the tracked `kernel/examples/main.lemma` is intended as a
  maintained example or owner scratch work before changing tracking. Do not
  modify it as routine cleanup.
- The Claude Project copy was stale as of 2026-12-02 (v0.6 with plotting);
  the owner or Claude must resync it manually.
- Review the high-severity npm audit advisory on development packaging
  dependency `minimatch` 11.0.1, already present in the pre-portability lockfile.
  This is a build-tool dependency; no dependency change was made in this audit.
