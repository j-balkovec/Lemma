# 0002: Math input is ASCII Lemma syntax; LaTeX is output, plus a small alias set

Status: **Proposed**. Partly superseded by [kernel/LANGUAGE_DESIGN.md](../../kernel/LANGUAGE_DESIGN.md): input stays ASCII for now, but no longer as a permanent rule; Unicode and LaTeX-style forms can be added once specified.

## Context

Lemma Math needs an input syntax. The spec draft said "Unicode accepted as input", which agents read as "users write `π` and `√`". That is not the goal: input must be fast to type on a normal keyboard. The real choice is between our own syntax and LaTeX, which I already know and use for writing math.

## Options

- **A. Unicode-first** (`π r²`, `√x`, `∫`). Pretty source, but needs a symbol picker or key combos to type. Rejected.
- **B. LaTeX as the input language**, parsed with `sympy.parsing.latex.parse_latex`. Familiar, and one notation everywhere. But:
  - LaTeX encodes presentation, not meaning. `f(x)`, `\frac{dy}{dx}`, `e`, `i`, `\int x\,dx` are all ambiguous, and the parser silently guesses.
  - Commands become verbose: `\frac{d}{dx}\left(x^{2}\right)` vs `d/dx x^2`. Solve, limits with conditions, and definitions have no standard LaTeX form at all.
  - `parse_latex` needs an extra runtime (ANTLR or Lark), its errors point at grammar internals, not at the user's mistake, and coverage of real-world LaTeX is partial. Error UX is the core of Lemma Math (ADR 0001), so we would end up wrapping and patching it anyway.
- **C. Own ASCII syntax (Lemma Math), LaTeX only as rendered output.** What the spec and spike S3 already do.
- **D. C, plus a fixed set of LaTeX spellings accepted as aliases** (`\pi`, `\frac{a}{b}`, `\sqrt{x}`, `x^{10}`, ...). Muscle memory and pasted snippets mostly work; meaning still comes from Lemma rules.

## Decision

D. Lemma Math source is plain ASCII. Results are typeset via SymPy's LaTeX printer. The LaTeX alias table in the [original v0 spec](../../kernel/specs/v0.md) is the complete list of accepted LaTeX input; anything else is an error suggesting the Lemma form. Pasted Unicode symbols are normalized to ASCII names but never required or suggested.

## Consequences

- The lexer handles `\name` tokens and `{}` grouping. Small, testable, no new dependency.
- Every result is also available as LaTeX, so typeset output never depends on typing LaTeX.
- A later "convert LaTeX to Lemma" tool can reuse the alias lexer.
- Revisit B only if pasting real-world LaTeX turns out to be a primary workflow, and then as an import action, not as the language.
