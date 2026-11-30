# Lemma v0.7 language reference

This reference describes the maintained v0.7 implementation, not the planned
[v0.8 specification](../specs/v0.8.md); it will remain the v0.7 reference until
v0.8 ships.
The plain-text program executes one line at a time, in order, in a session. Each
`lemma` code block is an independent example: a `# =>` comment pins the exact
plain-text result of the preceding expression. Error messages include a location
and a suggested repair. The language version v0.7 is distinct from the VS Code
extension version.

- [Syntax and precedence](syntax.md)
- [Scalar functions](scalar-functions.md)
- [Calculus](calculus.md)
- [Algebra and substitution](algebra.md)
- [Structures and linear algebra](structures.md)
- [Logic and domains](logic-domains.md)
- [Constants](constants.md)
- [Diagnostics](errors.md)
- [Infoview operation labels](operation-labels.md)

The source and tests take precedence if an older specification differs. See
[versioned specifications](../../kernel/specs/README.md) for historical
contracts, [the VS Code guide](../guides/vscode.md) for the host, and
[ADR 0012](../decisions/0012-exact-calculation-only.md) for the removal of
plotting. No plotting syntax is built in: `plot` is an ordinary identifier.
