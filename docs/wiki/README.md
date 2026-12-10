# Maintaining the GitHub Wiki

`Home.md` is the source for the GitHub Wiki landing page. The repository's
guides and catalog-backed reference are authoritative. The published Wiki holds
snapshots of those pages with links rewritten to Wiki pages or repository
sources; it does not synchronize automatically.

When language behavior changes, update its specification, tests, catalog and
affected repository docs first. Review the current Wiki for edits, refresh its
corresponding snapshots and links, and review the landing page and sidebar when
navigation changes. Publish repository `main` before the Wiki snapshots so
their source links match. Do not overwrite independent Wiki edits silently.
Run the language reference tests to check catalog coverage and examples.
