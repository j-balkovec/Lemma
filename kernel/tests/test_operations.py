"""The remaining v0 operations and conservative handling of unclear syntax."""

import pytest

from lemma_math import ErrorResult, MathResult, Session


@pytest.mark.parametrize(
    ("source", "text"),
    [
        ("d/dx x^3", "3*x^2"),
        ("d/dx d^2 + x", "1"),
        ("d/dx x^2 y + y^3", "2*x*y"),
        ("f(x) = x^3\nd/dx f(x)", "3*x^2"),
        ("g(x,y) = x y^2\nd/dx g(x,y)", "y^2"),
        ("g(x,y) = x y^2\nd/dy g(x,y)", "2*x*y"),
        ("x = 7\nd/dx x^3", "3*x^2"),
        ("d/d velocity velocity^3", "3*velocity^2"),
        ("Integrate x^2 dx from 0 to 1", "1/3"),
        ("Integrate x dx from a to b", "-a^2/2 + b^2/2"),
        ("Integrate x dx from 1 to 0", "-1/2"),
        ("Integrate x dx from a+1 to b+1", "-(a + 1)^2/2 + (b + 1)^2/2"),
        ("Integrate Exp(-x) dx from 0 to infinity", "1"),
        ("Integrate Exp(-x^2) dx from -infinity to infinity", "Sqrt(pi)"),
        ("Integrate velocity d velocity from 0 to 2", "2"),
        ("x = 9\nIntegrate x dx from 0 to 2", "2"),
        ("a = 2\nIntegrate x dx from 0 to a", "2"),
        ("f(t) = t^2\nIntegrate f(x) dx from 0 to 3", "9"),
        ("Limit x->0 Sin(x)/x", "1"),
        ("Limit x->a x^2", "a^2"),
        ("Limit x->(a+1) x^2", "(a + 1)^2"),
        ("Limit x->infinity x/(x+1)", "1"),
        ("Limit x->-infinity Exp(x)", "0"),
        ("Limit x->0 1/x^2", "infinity"),
        ("x = 7\nLimit x->0 Sin(x)/x", "1"),
        ("f(t) = Sin(t)/t\nLimit x->0 f(x)", "1"),
        ("Simplify Sin(x)^2 + Cos(x)^2", "1"),
        ("Simplify (x^2-1)/(x-1)", "x + 1"),
        ("Expand (x+1)^3", "x^3 + 3*x^2 + 3*x + 1"),
        ("Factor x^2 - 1", "(x - 1)*(x + 1)"),
        ("Approx 1/3", "Approx(0.3333333333333333)"),
        ("Approx(1/3)", "Approx(0.3333333333333333)"),
        ("Approx pi", "Approx(3.141592653589793)"),
        ("Approx(pi)", "Approx(3.141592653589793)"),
        ("Approx(Sqrt(2)) + 1", "Approx(2.414213562373095)"),
        ("Sum k^2, k = 1..3", "14"),
        ("Sum k^2, k = 1..n", "n^3/3 + n^2/2 + n/6"),
        ("Sum (1/2)^k, k = 0..infinity", "2"),
        ("Sum k, k = -2..2", "0"),
        ("Sum k, k = 2..2", "2"),
        ("Sum k, k = 1..(2+2)", "10"),
        ("k = 99\nSum k, k = 1..3", "6"),
        ("n = 3\nSum k, k = 1..n", "6"),
        ("f(t) = t^2\nSum f(k), k = 1..3", "14"),
    ],
)
def test_v0_operations(source: str, text: str) -> None:
    results = Session().run(source)
    assert all(not isinstance(result, ErrorResult) for result in results), results
    result = results[-1]
    assert isinstance(result, MathResult)
    assert result.text == text
    assert result.latex


@pytest.mark.parametrize(
    ("source", "suggestion"),
    [
        ("d^2/dx^2 x^3", "higher-order"),
        ("d^2/dxdy x y", "mixed"),
        ("d/dx^2 x^3", "higher-order"),
        ("d/dx d/dy x y", "mixed"),
        ("d/dx (d/dy x y)", "mixed"),
        ("d/dvelocity velocity^3", "d/d velocity"),
        ("d/d1 x^2", "variable"),
        ("d/dx", "operand"),
        ("Integrate x dx from 0", "to"),
        ("Integrate x dx from to 1", "operand"),
        ("Integrate x dx from 0 to", "operand"),
        ("Integrate x from 0 to 1", "dx"),
        ("Limit x->0 1/x", "left and right"),
        ("Limit x->infinity Sin(x)", "does not converge"),
        ("Limit x->0 Sin(1/x)", "does not converge"),
        ("Limit x->a+1 x", "parentheses"),
        ("Limit x->0+ x", "parentheses"),
        ("Limit x->x x", "independent"),
        ("Limit x->0sin(x)", "space"),
        ("Limit x 0 x", "->"),
        ("Limit x->0", "operand"),
        ("Simplify", "operand"),
        ("Expand", "operand"),
        ("Factor", "operand"),
        ("Approx", "operand"),
        ("Approx()", "1 or 2 arguments"),
        ("Approx(1,2,3)", "1 or 2 arguments"),
        ("Approx'(x)", "approximation"),
        ("Sum k^2 k = 1..3", ","),
        ("Sum k^2, k = 1", ".."),
        ("Sum k^2, k = ..3", "operand"),
        ("Sum k^2, k = 1..", "operand"),
        ("Sum k, k = 1..1.5", "integer"),
        ("Sum k, k = 3..1", "increasing"),
    ],
)
def test_invalid_operation_returns_helpful_error(source: str, suggestion: str) -> None:
    result = Session().eval_line(source, line=12)
    assert isinstance(result, ErrorResult), result
    assert result.error.line == 12
    assert result.error.column >= 1
    assert suggestion in result.error.suggestion


def test_bound_variables_do_not_mutate_session() -> None:
    session = Session()
    session.eval_line("k = 99")
    session.eval_line("Sum k, k = 1..3")
    result = session.eval_line("k")
    assert isinstance(result, MathResult)
    assert result.text == "99"


@pytest.mark.parametrize(
    ("source", "latex"),
    [
        ("d/dx x^3", "3 x^{2}"),
        ("Integrate x dx from a to b", r"- \frac{a^{2}}{2} + \frac{b^{2}}{2}"),
        ("Limit x->0 Sin(x)/x", "1"),
        ("Factor x^2 - 1", r"\left(x - 1\right) \left(x + 1\right)"),
        ("Sum k, k = 1..n", r"\frac{n^{2}}{2} + \frac{n}{2}"),
        ("Approx(pi)", "3.14159265358979"),
    ],
)
def test_operation_latex_golden(source: str, latex: str) -> None:
    result = Session().eval_line(source)
    assert isinstance(result, MathResult)
    assert result.latex == latex
