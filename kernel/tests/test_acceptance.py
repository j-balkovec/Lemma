"""S3 acceptance criteria exercised through the production Session API."""

import statistics
import time

import pytest
from sympy.core.cache import clear_cache

from lemma_math import ErrorResult, MathResult, Session


@pytest.mark.parametrize(
    ("source", "text", "latex"),
    [
        ("f(x) = x^2\nf'(x)", "2*x", "2 x"),
        (
            "f(x) = x^2 sin(x)\nf'(x)",
            "x**2*cos(x) + 2*x*sin(x)",
            r"x^{2} \cos{\left(x \right)} + 2 x \sin{\left(x \right)}",
        ),
        ("integrate x^2 dx", "x**3/3", r"\frac{x^{3}}{3}"),
        (
            "solve x^2 - 4 = 0 for x",
            "x = -2, x = 2",
            r"x = -2, \quad x = 2",
        ),
    ],
)
def test_s3_math_results(source: str, text: str, latex: str) -> None:
    results = Session().run(source)
    assert all(not isinstance(result, ErrorResult) for result in results)
    result = results[-1]
    assert isinstance(result, MathResult)
    assert (result.text, result.latex) == (text, latex)


@pytest.mark.parametrize(
    ("source", "line", "column"),
    [
        ("f(x) = x^ + 2", 1, 11),
        ("a = 3\nb = (a + 2", 2, 11),
        ("x $ 2", 1, 3),
        ("solve x^2 - 4 for x", 1, 15),
        ("integrate x^2", 1, 14),
    ],
)
def test_s3_syntax_errors_have_locations(source: str, line: int, column: int) -> None:
    result = Session().run(source)[line - 1]
    assert isinstance(result, ErrorResult)
    assert (result.error.line, result.error.column) == (line, column)
    assert result.error.message and result.error.suggestion
    assert "Traceback" not in result.error.message


@pytest.mark.parametrize(
    "source",
    [
        "f(x) = x^2\nf'(x)",
        "f(x) = x^2 sin(x)\nf'(x)",
        "integrate x^2 dx",
        "solve x^2 - 4 = 0 for x",
    ],
)
def test_s3_warm_p95_under_200_ms(source: str) -> None:
    for _ in range(5):
        Session().run(source)
    samples: list[float] = []
    for _ in range(100):
        clear_cache()
        start = time.perf_counter()
        results = Session().run(source)
        samples.append((time.perf_counter() - start) * 1000)
        assert all(not isinstance(result, ErrorResult) for result in results)
    p95 = statistics.quantiles(samples, n=100, method="inclusive")[94]
    assert p95 < 200, f"{source}: warm p95 {p95:.2f} ms (CAS cache cleared)"


def test_error_does_not_stop_later_lines() -> None:
    results = Session().run("f(x) = x^\nintegrate x^2 dx")
    assert isinstance(results[0], ErrorResult)
    assert isinstance(results[1], MathResult)
