# Lemma language reference

This reference describes the implemented language through [v0.17](../specs/v0.17.md), including exact mechanical quantities, sampled integration, root-bracketing and earlier packets.
The plain-text program executes one line at a time, in order, in a session. Each
`lemma` code block is an independent example: a `# =>` comment pins the exact
plain-text result of the preceding expression. Error messages include a location
and a suggested repair. The language version v0.17 is distinct from the VS Code
extension version.

- [Syntax and precedence](syntax.md)
- [Scalar functions](scalar-functions.md)
- [Calculus](calculus.md)
- [Algebra and substitution](algebra.md)
- [Structures and linear algebra](structures.md)
- [Exact mechanical quantities](quantities.md)
- [Logic and domains](logic-domains.md)
- [Constants](constants.md)
- [Diagnostics](errors.md)
- [Infoview operation labels](operation-labels.md)

The source and tests take precedence if an older specification differs. See
[the language guide](../guides/language.md) for a practical introduction,
[versioned specifications](../../kernel/specs/README.md) for historical
contracts, [the VS Code guide](../guides/vscode.md) for the host, and
[ADR 0012](../decisions/0012-exact-calculation-only.md) for the removal of
plotting. No plotting syntax is built in: `plot` is an ordinary identifier.
