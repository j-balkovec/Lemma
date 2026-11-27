"""Language behavior and regressions for the ADR 0003 findings."""

import pytest

from lemma_math import ErrorResult, MathResult, Session, TextResult


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("2x", "2*x"),
        ("x^2 sin(x)", "x**2*sin(x)"),
        ("2(x+1)", "2*x + 2"),
        ("x y", "x*y"),
        ("2^3^2", "512"),
        ("-x^2", "-x**2"),
        ("(-x)^2", "x**2"),
        ("2^-3", "1/8"),
        ("1/3", "1/3"),
        ("(1/2)x", "x/2"),
        ("1/2*x", "x/2"),
        ("1/(2x)", "1/(2*x)"),
        ("2x/4", "x/2"),
        ("1 - 2 - 3", "-4"),
        ("3.14", "157/50"),
        ("1e-3", "1/1000"),
        ("velocity", "velocity"),
        ("d = 3\nd^2", "9"),
        ("d/x", "d/x"),
        ("d^2/x", "d**2/x"),
        ("a d^2", "a*d**2"),
        ("d^2 + 1/dx", "d**2 + 1/dx"),
        ("alpha", "alpha"),
        ("pi + e + i", "E + pi + I"),
        ("sin(pi/2) + cos(0) + tan(0)", "2"),
        ("asin(0) + acos(1) + atan(0)", "0"),
        ("ln(e) + log(e) + exp(0)", "3"),
        ("sqrt(4) + abs(-3)", "5"),
        ("a = 3\nf(x) = x^2 + a x\nf(2)", "10"),
        ("a = 3\nf(x) = a x\na = 5\nf(2)", "6"),
        ("x = 9\nf(x) = x^2\nf(2)", "4"),
        ("f(x) = x^3\nf''(x)", "6*x"),
        ("f(x) = x\nf'", "(x) -> 1"),
        ("f(x) = x\nf", "(x) -> x"),
        ("sin", "(x) -> sin(x)"),
        ("f(x) = x^2\nf(x) = x^3\nf'(x)", "3*x**2"),
        ("g(x,y) = x y^2\ng(2,3)", "18"),
        ("g(x,y) = x + 2y\ng(y,x)", "2*x + y"),
        ("a = 3\na (x+1)", "3*x + 3"),
        ("a = 3\na*(x+1)", "3*x + 3"),
        ("integrate x^2 d x", "x**3/3"),
        ("integrate velocity^2 d velocity", "velocity**3/3"),
        ("solve x^2 - 4 = 0", "x = -2, x = 2"),
        ("solve x^2 + 1 = 0 for x", "x = -I, x = I"),
        ("solve x = x+1 for x", "no solution"),
        ("pi # trailing comment", "pi"),
        ("π + θ", "theta + pi"),
    ],
)
def test_expression_results(source: str, expected: str) -> None:
    results = Session().run(source)
    assert all(not isinstance(result, ErrorResult) for result in results), results
    result = results[-1]
    assert isinstance(result, MathResult)
    assert result.text == expected


@pytest.mark.parametrize(
    ("source", "suggestion"),
    [
        ("a = 3\na(x+1)", "a (x+1)"),
        ("f(x,x) = x", "distinct"),
        ("f(x) = x\nf(1,2)", "1 argument"),
        ("f(x,y) = x y\nf'(x,y)", "d/dx"),
        ("x^ + 2", "operand"),
        ("1/2x", "(1/2)*x"),
        ("1/2 x", "parentheses"),
        ("integrate x delta", "d delta"),
        ("integrate x dvelocity", "d velocity"),
        ("e = 3", "different name"),
        ("x = 1\ny = 2\nxy", "x y"),
        ("solve x+y = 1", "for x"),
        ("solve x = x for x", "identity"),
        (r"\int x dx", "integrate"),
        (r"\frac{1}{2}", "(a)/(b)"),
        ("x.__class__", "ASCII"),
    ],
)
def test_user_errors_include_actionable_suggestions(
    source: str, suggestion: str
) -> None:
    result = Session().run(source)[-1]
    assert isinstance(result, ErrorResult), result
    assert suggestion in result.error.suggestion


def test_blank_and_comment_lines_are_text_results() -> None:
    for source in ("", " ", "# note"):
        result = Session().eval_line(source)
        assert isinstance(result, TextResult)
        assert result.text == ""


def test_definitions_are_session_local() -> None:
    first = Session()
    first.eval_line("a = 3")
    result = Session().eval_line("a")
    assert isinstance(result, MathResult)
    assert result.text == "a"
