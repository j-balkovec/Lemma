# Engineering standards

How code gets written in Lemma. [AGENTS.md](AGENTS.md) covers *process* (what to work on, when to ask). This file covers *quality* (what good code looks like here). When they conflict, AGENTS.md wins and you flag the conflict.

Work like a staff engineer on a codebase you will maintain for years: understand before changing, keep the design legible, prefer boring code, and leave every file at least as clear as you found it (within the scope of the task).

## 1. Before writing code

- **Read first.** Read the relevant spec, ADRs, and the code you are about to touch, plus its callers. Do not edit a file you have not read.
- **Plan non-trivial work.** If a change touches more than one module, changes language semantics, adds a public type, or is more than ~100 lines, write a short plan first: files touched, new types and their responsibilities, how it is tested, what could break. Wait for approval.
- **Check the blast radius.** Before changing a function signature or a shared type, find every caller. State them in your summary.
- **Never invent APIs.** SymPy has sharp, poorly documented edges. If you are not sure an API exists or behaves as you think, look it up or write a 10-line probe. Do not guess and move on.

## 2. Architecture rules

The layers are described in [architecture.md](architecture.md). Dependencies point one way:

```
session          bindings for one program, public API
  -> evaluator, operations, structured*, templates     semantics over SymPy
  -> parser, pratt, forms, lexer                        syntax, no SymPy
  -> ast, values, results, diagnostics                  immutable data
```

- Syntax modules never import SymPy. SymPy objects stay private to values and evaluation.
- One source of truth per piece of state; all state lives on the `Session`.
- ConditionalValue consumers preserve/check explicit domain requirements. Reject
  unsupported conditioned operations rather than silently unwrap their payloads
  ([ADR 0007](decisions/0007-scoped-assumptions.md)).
- New module, new public type or new boundary: write or update an ADR.
- [Historical spikes](../spikes/README.md) are isolated experiments. Production code never imports from them.

## 3. Python

- Python 3.11+, managed with `uv`. Full type hints; `mypy --strict` passes on `kernel/`.
- `ruff format` and `ruff check` clean.
- **The library never writes to stdout** and never reads files, opens sockets or runs Python source. Hosts own I/O.
- Data: `@dataclass(frozen=True, slots=True)` for AST nodes, values and results. Prefer immutable data and pure functions.
- `lemma_math/` never reads globals; state lives on the `Session`.
- No bare `except:` or `except Exception:` without converting to a typed error value. User mistakes and backend failures become `ErrorResult`s, never crashes.
- No new runtime dependency without an ADR. SymPy is the core dependency;
  Matplotlib is confined to the optional plot host under [ADR 0005](decisions/0005-matplotlib-plot-host.md),
  and ipykernel/nbformat to optional notebook tooling under
  [ADR 0008](decisions/0008-vscode-and-jupyter-hosts.md).
  Optional native MathML display adds latex2mathml under
  [ADR 0009](decisions/0009-notebook-presentation.md).

## 3a. Editor tooling

- TypeScript is strict; keep runtime dependencies minimal and generated Python
  payloads out of source control. Build copies the maintained core and host files.
- Run Prettier, strict compilation, Node/TextMate tests and actual extension-host
  tests. Hosts may do I/O; the core remains pure. Editor analysis never evaluates
  a user's program, and Python launch requires Workspace Trust.
- Use argument arrays and isolated fixed launchers. Kill only owned children;
  enforce analysis deadlines/input/output budgets and reject malformed replies.
- Python coordinates count original Unicode code points; VS Code ranges use
  UTF-16. Notebook source-order intelligence is distinct from executed state.

## 4. Testing

- Test behaviour through public interfaces, not private implementation details.
- Spec acceptance criteria become tests first. Name tests after the behaviour: `test_derivative_of_user_function_uses_latest_definition`.
- Every bug fix ships with a regression test that fails before the fix.
- Parser and LaTeX output: table-driven / golden tests (input, expected AST or expected LaTeX).
- Example programs in `kernel/examples/` are tests too, and numeric results are pinned.
- Performance-sensitive paths get a benchmark checked against the budgets in [vision.md](vision.md).
- Profile representative programs before optimizing. Native extensions require a reproducible bottleneck, a meaningful end-to-end improvement including conversion/startup costs, unchanged conformance results, and justified packaging/maintenance costs ([ADR 0003](decisions/0003-python-sympy-core.md)).

## 5. Comments and docs

- Comments explain *why*, not *what*. If you need a comment to explain what, rename or restructure first.
- Docstrings on every module, public type and public function.
- No commented-out code. Git remembers.
- `TODO(L3): ...` or `TODO(#12): ...` only, always tied to a milestone or issue.
- Changing behaviour described in a spec or ADR means updating that doc in the same change.

## 6. Finishing a task

Before saying "done":

1. Tests pass. Formatter, linter and `mypy --strict` are clean. **Actually run them; never claim they pass without running.**
2. Re-read your own diff as a reviewer would. Remove debug code, dead code, and anything outside the task's scope.
3. Commit in small logical steps with imperative messages (`Add vector dot product`), not one giant commit.
4. End with a summary in this shape:
   - **What changed** (files, types)
   - **Why** (link spec / ADR)
   - **Verified by** (exact commands run and results)
   - **Risks / follow-ups** (edge cases not handled, decisions that need my input)

If you made a mistake I had to correct, add a one-line entry to "Lessons learned" in AGENTS.md.
