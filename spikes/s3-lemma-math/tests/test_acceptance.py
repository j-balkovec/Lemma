"""S3 acceptance criteria (docs/decisions/0001-lemma-math-on-sympy.md), one test per criterion."""

from __future__ import annotations

import statistics
import time

import pytest
import sympy as sp
from sympy.core.cache import clear_cache

from lemma_math import Session

x = sp.Symbol("x")


def run(*lines: str):
    """Evaluate lines in one session; return the last result, asserting the rest succeeded."""
    session = Session()
    results = session.run("\n".join(lines))
    for r in results[:-1]:
        assert r.ok, r.error
    return results[-1]


# --- [ ] f(x) = x^2 then f'(x) returns 2 x ---------------------------------


def test_derivative_of_square():
    r = run("f(x) = x^2", "f'(x)")
    assert r.ok, r.error
    assert sp.simplify(r.value - 2 * x) == 0
    assert r.latex == "2 x"


# --- [ ] f(x) = x^2 sin(x) then f'(x) returns x^2 cos(x) + 2x sin(x) -------


def test_derivative_product_rule_with_implicit_multiplication():
    r = run("f(x) = x^2 sin(x)", "f'(x)")
    assert r.ok, r.error
    expected = x**2 * sp.cos(x) + 2 * x * sp.sin(x)
    assert sp.simplify(r.value - expected) == 0
    assert "\\cos" in r.latex and "\\sin" in r.latex


# --- [ ] integrate x^2 dx returns x^3/3 ------------------------------------


def test_indefinite_integral():
    r = run("integrate x^2 dx")
    assert r.ok, r.error
    assert sp.simplify(r.value - x**3 / 3) == 0
    assert r.latex == "\\frac{x^{3}}{3}"


# --- [ ] solve x^2 - 4 = 0 for x returns x = -2, x = 2 ---------------------


def test_solve_quadratic():
    r = run("solve x^2 - 4 = 0 for x")
    assert r.ok, r.error
    assert r.text == "x = -2, x = 2"
    assert r.latex == "x = -2, \\quad x = 2"


# --- [ ] Each of the above under 200 ms p95 on a warm kernel ---------------

TIMED_CASES = {
    "f'(x) of x^2": ("f(x) = x^2", "f'(x)"),
    "f'(x) of x^2 sin(x)": ("f(x) = x^2 sin(x)", "f'(x)"),
    "integrate x^2 dx": ("integrate x^2 dx",),
    "solve x^2 - 4 = 0": ("solve x^2 - 4 = 0 for x",),
}
WARMUP = 5
ITERATIONS = 100
BUDGET_MS = 200.0


def p95(samples: list[float]) -> float:
    return statistics.quantiles(samples, n=100, method="inclusive")[94]


@pytest.mark.parametrize("name", list(TIMED_CASES))
def test_p95_under_budget_on_warm_kernel(name):
    """Time the whole scenario (definition + query, parse + SymPy + LaTeX) in a fresh
    Session each iteration, in an already-warm process. SymPy's global memo cache is
    cleared before each run, otherwise repeats are cache hits and the number lies."""
    lines = "\n".join(TIMED_CASES[name])
    for _ in range(WARMUP):
        Session().run(lines)
    samples = []
    for _ in range(ITERATIONS):
        clear_cache()
        t0 = time.perf_counter()
        results = Session().run(lines)
        samples.append((time.perf_counter() - t0) * 1000)
        assert all(r.ok for r in results)
    assert p95(samples) < BUDGET_MS, f"{name}: p95 {p95(samples):.2f} ms"


# --- [ ] A syntax error returns a message with line and column -------------

SYNTAX_ERRORS = [
    # (document, expected line, expected column)  columns are 1-based
    ("f(x) = x^ + 2", 1, 11),  # missing exponent operand at '+'
    ("a = 3\nb = (a + 2", 2, 11),  # unclosed paren, reported at end of line
    ("x $ 2", 1, 3),  # unknown character
    ("solve x^2 - 4 for x", 1, 15),  # equation without '='
    ("integrate x^2", 1, 14),  # missing differential
]


@pytest.mark.parametrize("doc,line,col", SYNTAX_ERRORS)
def test_syntax_error_has_line_and_column_not_stack_trace(doc, line, col):
    results = Session().run(doc)
    bad = results[line - 1]
    assert not bad.ok
    assert bad.error.line == line
    assert bad.error.column == col
    msg = str(bad.error)
    assert f"line {line}" in msg and f"column {col}" in msg
    assert "Traceback" not in msg and 'File "' not in msg


def test_errors_are_values_and_later_lines_still_run():
    results = Session().run("f(x) = x^\nintegrate x^2 dx")
    assert not results[0].ok
    assert results[1].ok
