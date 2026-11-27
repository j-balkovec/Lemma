# 0003: Rewrite the language core in Rust (later)

Status: **Proposed**, to be picked up after the current cleanup. Nothing has been started.

## Context

The reference implementation is pure Python over SymPy (ADR 0001). It was the fastest way to pin down the language: v0, v0.2 and v0.3 are specified, and about 800 tests plus the example programs describe the semantics precisely.

Python has costs that grow as Lemma becomes a real language:

- **Distribution.** Using Lemma means a Python install, a virtual environment and SymPy. A single self-contained binary would be much easier to install and embed.
- **Speed.** Parsing and evaluation run in the interpreter, and importing SymPy alone takes around 650 ms. Fine for a library call, noticeable for a command-line tool started per file.
- **Embedding.** Editor support (a language server), WebAssembly and other host languages are all easier from a native core.
- **Types.** The AST, values and diagnostics are already modelled as immutable data; Rust's enums and ownership fit that model and catch more mistakes at compile time.

## Proposal

Rewrite the language core (lexer, parser, AST, evaluation model, values, structured math, diagnostics) in Rust. Keep the Python implementation as the reference until the Rust core passes the same conformance suite.

## The open question: algebra

SymPy does the heavy algebra today, and Lemma deliberately does not write its own CAS (vision non-goal). A Rust core has to get algebra from somewhere:

| Option | For | Against |
|---|---|---|
| **Rust front end, SymPy via PyO3** | Keeps every algorithm and result identical; the parser, diagnostics and structured math get faster | Still needs Python and SymPy at runtime, so the single-binary goal is lost |
| **An existing Rust CAS library** | Native speed, one binary | Coverage and licensing differ between libraries and need a real evaluation; results may differ from SymPy's, so goldens would change |
| **Own algebra for a core subset, SymPy for the rest** | Fast common cases (polynomials, derivatives) | Two engines to keep consistent, and drift towards writing a CAS |

This needs a spike before any decision: port the v0 acceptance programs to each candidate and compare coverage, results and binary size.

## Proposed order

1. Make the conformance suite implementation-independent: programs and expected results as data files that both implementations run.
2. Port the pure parts first (lexer, Pratt parser, AST, diagnostics). They do not touch algebra and can be checked against the Python parser's golden output.
3. Spike the algebra options above; decide in a follow-up ADR.
4. Port values, evaluation and structured math on the chosen backend.
5. Switch the reference implementation once the Rust core passes the full suite.

## Consequences

- Semantics are frozen per language version so both implementations can be compared; new features land in the Python reference first until the switch.
- The Python package stays usable throughout, possibly as a thin wrapper around the Rust core afterwards.
