# Maintaining the GitHub Wiki

`Home.md` is the proposed GitHub Wiki landing page. The repository's guides and
catalog-backed reference are the authoritative documentation; the landing page
links to them rather than maintaining a second copy. Its `main` links will show
the corresponding content only after these changes are integrated into `main`.

To publish, copy `Home.md` into the repository's GitHub Wiki as its Home page.
Publishing is separate from changing this repository. When language behavior
changes, update its specification, tests, catalog and affected repository docs;
review the landing page when navigation or scope changes. Run the language
reference tests to check catalog coverage and executable examples.
