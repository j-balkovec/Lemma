# 0001: Own semantic values behind the existing display API

Status: Accepted for the approved language-foundation milestone.

## Context

The independent language needs reusable mathematical answers. The v0 public API
returns display strings; internal bindings contain raw CAS expressions/functions.
Clients should inspect mathematical kinds without parsing rendered output.
The application must keep using its existing display result contract.

## Decision

Introduce immutable ScalarValue, FunctionValue, and SolutionValue types. Keep
their current SymPy representations private. Session.evaluate returns a ValueResult
with the semantic value and a derived presentation snapshot; eval_line/run keep
their existing display result union. Session is the only owner of mutable bindings.
Render before committing definitions, preserving recovery from backend failures.
First-class function aliases and univariate derivative functions capture values
eagerly, consistently with existing definitions. Function bodies return scalars.

Composable calculus lowers to the same operation AST/evaluator as v0 commands.
Substitution is an explicit scoped form with simultaneous replacements; it must
respect bound variables. Parsing and semantic evaluation remain separate from
presentation. No client, process, transport, or serialization logic enters the core.

## Alternatives and consequences

Exposing raw SymPy answers would bind clients to backend types and conventions.
Replacing all backend representation immediately would add unnecessary algebraic
machinery. Private CAS fields provide an incremental boundary: language semantics
and public inspection are owned here, while algebra is delegated to SymPy.
New value kinds can be added deliberately as collections and matrices arrive.
Public callers continue to consume stable display results, or opt into typed values.

The parent ADR 0003 needs alignment once parent-document edits are authorized.
