# 0001: Lemma Math is a syntax layer over SymPy, not a new CAS

Status: **Proposed** (confirm or reject after spike S3)

## Context

I want Wolfram-style math that is easy to type. Writing a computer algebra system from scratch (simplification, integration, solving) is a multi-decade effort. Designing a pleasant syntax is not.

## Decision

Lemma Math is our own small language (see the [original v0 spec](../../kernel/specs/v0.md)), parsed by a hand-written Pratt parser in Python, translated to SymPy expressions, and rendered via SymPy's LaTeX printer.

## Alternatives considered

- **Wolfram Engine:** best math, but proprietary, licensed, and cannot be shipped. Rejected.
- **Mathics (open Wolfram Language clone):** gives Wolfram syntax for free, but Wolfram syntax (`D[x^2, x]`) is not the "easy to type" goal, and it is heavy. Rejected.
- **Giac / Symbolica:** faster than SymPy in places, but harder to embed and less familiar. Revisit if SymPy is too slow.
- **Raw SymPy syntax:** zero work, but `diff(x**2, x)` is exactly the ergonomics we want to escape.

## Consequences

- Our parser and error messages are where the UX lives; they deserve tests.
- The CAS backend can be swapped later because the parser produces our own AST first.

## Spike S3 results (draft, 2026-11-27)

Spike: [spikes/s3-lemma-math](../../spikes/s3-lemma-math/README.md). Pure Python 3.12, SymPy 1.14.0 as the only runtime dependency (pytest for tests only). Hand-written Pratt parser (~300 lines) producing our own AST, lowered to SymPy, printed with `sympy.latex`. Machine: Apple Silicon Mac, macOS 27.

### Acceptance criteria

| Criterion | Result |
|---|---|
| `f(x) = x^2` then `f'(x)` returns `2 x` | Pass (LaTeX `2 x`) |
| `f(x) = x^2 sin(x)` then `f'(x)` returns `x^2 cos(x) + 2x sin(x)` | Pass (`x^{2} \cos{\left(x \right)} + 2 x \sin{\left(x \right)}`) |
| `integrate x^2 dx` returns `x^3/3` | Pass (`\frac{x^{3}}{3}`) |
| `solve x^2 - 4 = 0 for x` returns `x = -2, x = 2` | Pass (`x = -2, \quad x = 2`) |
| Each under 200 ms p95 in a warm process | Pass, p95 under 2 ms (see below) |
| Syntax error returns line and column, not a stack trace | Pass (5 cases tested; errors are `Result` values, later lines still run) |

### Timings (ms, `uv run python bench.py`, n = 500, each run = fresh `Session` incl. definition line, parse, SymPy, LaTeX)

| Case | Cold first call | Warm p50 | Warm p95 | Warm p95, SymPy cache hit |
|---|---|---|---|---|
| `f(x) = x^2`; `f'(x)` | 38 | 0.57 | 0.62 | 0.14 |
| `f(x) = x^2 sin(x)`; `f'(x)` | 43 | 1.52 | 1.73 | 0.26 |
| `integrate x^2 dx` | 58 | 0.50 | 0.57 | 0.12 |
| `solve x^2 - 4 = 0 for x` | 39 | 1.22 | 1.31 | 0.27 |

`import lemma_math` (dominated by SymPy import): ~650 ms median. Start-up time matters for any host that launches Lemma per run.

"Warm" columns clear SymPy's global memo cache before each run; without that, repeated inputs are cache hits and the numbers flatter us by ~5x. Even the cold first call in a fresh process is well under 200 ms. These are trivial expressions; harder integrals and solves will be much slower, so whatever runs Lemma programs needs timeouts and cancellation.

### Findings that should feed back into the v0 spec

- **Unary `+`** is not in the grammar. Allowing it makes `x^ + 2` silently parse as `x^(+2)`; the spike leaves it out so that is a syntax error.
- **`name(` call vs implicit multiplication.** `2(x+1)` is multiplication, but `a(x+1)` is ambiguous. Spike rule: a name directly followed by `(` is a call; with a space it is multiplication. If the name is not a function, error with "write `a (x+1)` or `a*(x+1)`". This makes whitespace significant.
- **`1/2x`** parses as `(1/2)x` because implicit multiplication shares precedence with `/`, as the grammar says. Whiteboard readers often mean `1/(2x)`. Consider binding implicit mul tighter than `/`, or erroring.
- **Differential vs multi-letter names.** The grammar says `"d" name`, but multi-letter identifiers lex `dx` as one name. Spike rule: a trailing identifier `d<name>` (or `d` `name`) is the differential. `integrate x delta` would integrate w.r.t. `elta`.
- **Decimals are exact** (`3.14` becomes `157/50`) per "exact by default"; confirm that is wanted for decimals, not only `1/3`.
- **Definition capture.** Values referenced in a function body are substituted at definition time (`a = 3` then `f(x) = x^2 + a x` stores `x^2 + 3x`). Recomputing after an edit therefore means re-evaluating the program top-down, not lazy binding; the spec should say which.
- **`f'` on a multi-variable function** is an error (suggesting `d/dx`); the spec does not say.
- **Solution order** for `solve` is unspecified; the spike sorts with SymPy's default sort key.
- **Column units.** Columns are 1-based Python code points. Tools that use UTF-16 offsets (many editors) need a mapping; the spec should name the unit (matters for `π`, `θ`).
- **"Warm"** should be defined in the spec as "imported and warmed, SymPy cache not hit", or p95 targets are meaningless.

### Recommendation

Accept: the syntax-layer-over-SymPy approach meets every S3 criterion with two orders of magnitude of headroom on latency, and the parser is small enough that UX (errors, ambiguity rules) stays in our hands. Final status left to the author.
