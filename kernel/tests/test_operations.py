"""The remaining v0 operations and conservative handling of unclear syntax."""

import pytest

from lemma_math import ErrorResult, MathResult, Session


@pytest.mark.parametrize(
    ("source", "text"),
    [
        ("d/dx x^3", "3*x**2"),
        ("d/dx d^2 + x", "1"),
        ("d/dx x^2 y + y^3", "2*x*y"),
        ("f(x) = x^3\nd/dx f(x)", "3*x**2"),
        ("g(x,y) = x y^2\nd/dx g(x,y)", "y**2"),
        ("g(x,y) = x y^2\nd/dy g(x,y)", "2*x*y"),
        ("x = 7\nd/dx x^3", "3*x**2"),
        ("d/d velocity velocity^3", "3*velocity**2"),
        ("integrate x^2 dx from 0 to 1", "1/3"),
        ("integrate x dx from a to b", "-a**2/2 + b**2/2"),
        ("integrate x dx from 1 to 0", "-1/2"),
        ("integrate x dx from a+1 to b+1", "-(a + 1)**2/2 + (b + 1)**2/2"),
        ("integrate exp(-x) dx from 0 to inf", "1"),
        ("integrate exp(-x^2) dx from -inf to inf", "sqrt(pi)"),
        ("integrate velocity d velocity from 0 to 2", "2"),
        ("x = 9\nintegrate x dx from 0 to 2", "2"),
        ("a = 2\nintegrate x dx from 0 to a", "2"),
        ("f(t) = t^2\nintegrate f(x) dx from 0 to 3", "9"),
        ("lim x->0 sin(x)/x", "1"),
        ("lim x->a x^2", "a**2"),
        ("lim x->(a+1) x^2", "(a + 1)**2"),
        ("lim x->inf x/(x+1)", "1"),
        ("lim x->-inf exp(x)", "0"),
        ("lim x->0 1/x^2", "oo"),
        ("x = 7\nlim x->0 sin(x)/x", "1"),
        ("f(t) = sin(t)/t\nlim x->0 f(x)", "1"),
        ("simplify sin(x)^2 + cos(x)^2", "1"),
        ("simplify (x^2-1)/(x-1)", "x + 1"),
        ("expand (x+1)^3", "x**3 + 3*x**2 + 3*x + 1"),
        ("factor x^2 - 1", "(x - 1)*(x + 1)"),
        ("approx 1/3", "0.333333333333333"),
        ("N(1/3)", "0.333333333333333"),
        ("approx pi", "3.14159265358979"),
        ("N(pi)", "3.14159265358979"),
        ("N(sqrt(2)) + 1", "2.41421356237309"),
        ("sum k^2, k = 1..3", "14"),
        ("sum k^2, k = 1..n", "n**3/3 + n**2/2 + n/6"),
        ("sum (1/2)^k, k = 0..inf", "2"),
        ("sum k, k = -2..2", "0"),
        ("sum k, k = 2..2", "2"),
        ("sum k, k = 1..(2+2)", "10"),
        ("k = 99\nsum k, k = 1..3", "6"),
        ("n = 3\nsum k, k = 1..n", "6"),
        ("f(t) = t^2\nsum f(k), k = 1..3", "14"),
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
        ("integrate x dx from 0", "to"),
        ("integrate x dx from to 1", "operand"),
        ("integrate x dx from 0 to", "operand"),
        ("integrate x from 0 to 1", "dx"),
        ("lim x->0 1/x", "left and right"),
        ("lim x->inf sin(x)", "does not converge"),
        ("lim x->0 sin(1/x)", "does not converge"),
        ("lim x->a+1 x", "parentheses"),
        ("lim x->0+ x", "parentheses"),
        ("lim x->x x", "independent"),
        ("lim x->0sin(x)", "space"),
        ("lim x 0 x", "->"),
        ("lim x->0", "operand"),
        ("simplify", "operand"),
        ("expand", "operand"),
        ("factor", "operand"),
        ("approx", "operand"),
        ("N()", "1 argument"),
        ("N(1,2)", "1 argument"),
        ("N'(x)", "approximation"),
        ("sum k^2 k = 1..3", ","),
        ("sum k^2, k = 1", ".."),
        ("sum k^2, k = ..3", "operand"),
        ("sum k^2, k = 1..", "operand"),
        ("sum k, k = 1..1.5", "integer"),
        ("sum k, k = 3..1", "increasing"),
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
    session.eval_line("sum k, k = 1..3")
    result = session.eval_line("k")
    assert isinstance(result, MathResult)
    assert result.text == "99"


@pytest.mark.parametrize(
    ("source", "latex"),
    [
        ("d/dx x^3", "3 x^{2}"),
        ("integrate x dx from a to b", r"- \frac{a^{2}}{2} + \frac{b^{2}}{2}"),
        ("lim x->0 sin(x)/x", "1"),
        ("factor x^2 - 1", r"\left(x - 1\right) \left(x + 1\right)"),
        ("sum k, k = 1..n", r"\frac{n^{2}}{2} + \frac{n}{2}"),
        ("N(pi)", "3.14159265358979"),
    ],
)
def test_operation_latex_golden(source: str, latex: str) -> None:
    result = Session().eval_line(source)
    assert isinstance(result, MathResult)
    assert result.latex == latex
