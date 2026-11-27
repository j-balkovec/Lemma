"""Calculus and substitution compose as mathematical expressions."""

import pytest

from lemma_math import ErrorResult, MathResult, ScalarValue, Session, ValueResult


@pytest.mark.parametrize(
    ("source", "text"),
    [
        ("diff(x^3,x) + 1", "3*x**2 + 1"),
        ("diff(x^2*y+y^3,x)", "2*x*y"),
        ("diff(diff(x^2*y^3,x),y)", "6*x*y**2"),
        ("diff(diff(x^3,x),x)", "6*x"),
        ("x = 9\ndiff(x^3,x)", "3*x**2"),
        ("diff(velocity^3,velocity)", "3*velocity**2"),
        ("f(x) = x^3\ng(x) = diff(f(x),x)\ng(2)", "12"),
        ("integrate(x^2,x) + 1", "x**3/3 + 1"),
        ("integrate(x^2) dx", "x**3/3"),
        ("integrate(x+1)^2 dx", "x**3/3 + x**2 + x"),
        ("sum(k^2), k = 1..3", "14"),
        ("2*integrate(x^2,x,0,1)", "2/3"),
        ("integrate(x,x,a,b)", "-a**2/2 + b**2/2"),
        ("integrate(exp(-x),x,0,inf)", "1"),
        ("diff(integrate(x^2,x),x)", "x**2"),
        ("limit(sin(x)/x,x,0) + 1", "2"),
        ("limit(x/(x+1),x,inf)", "1"),
        ("sum(k^2,k,1,n)", "n**3/3 + n**2/2 + n/6"),
        ("sum(diff(k*x^2,x),k,1,3)", "12*x"),
        ("f(x) = sum(k*x,k,1,3)\nf(2)", "12"),
        ("a = simplify(sin(x)^2 + cos(x)^2)\na", "1"),
        ("expand((x+1)^2) + factor(x^2-1)", "x**2 + 2*x + (x - 1)*(x + 1) + 1"),
        ("N(integrate(x^2,x,0,1))", "0.333333333333333"),
        ("approx(1/3)", "0.333333333333333"),
        ("at(x^2, x=3)", "9"),
        ("at(x,x=2)", "2"),
        ("at(y,x=2)", "y"),
        ("f(t)=y\nf(2)", "y"),
        ("at(x+y, x=y, y=1)", "y + 1"),
        ("at(x+y, x=y, y=x)", "x + y"),
        ("x = 7\nat(x^2,x=2)", "4"),
        ("x = 7\na = x^2\nat(a,x=2)", "49"),
        ("y = 3\nat(x+y,x=y,y=1)", "4"),
        ("f(x) = x^2\nat(f(x),x=3)", "9"),
        ("at(diff(x^3,x),x=2)", "12"),
        ("derivative = diff(x^3,x)\nat(derivative,x=2)", "12"),
        ("at(at(x+y,x=y),y=2)", "4"),
        ("f(t) = at(x^2,x=t)\nf(3)", "9"),
        ("at(sum(k*x,k,1,3),x=2)", "12"),
        ("at(integrate(x^2,x,0,1),x=2)", "1/3"),
    ],
)
def test_composable_math(source: str, text: str) -> None:
    results = Session().run(source)
    assert all(not isinstance(result, ErrorResult) for result in results), results
    result = results[-1]
    assert isinstance(result, MathResult)
    assert result.text == text


@pytest.mark.parametrize(
    ("source", "suggestion"),
    [
        ("diff(x)", "2 arguments"),
        ("diff(x,x,2)", "nested diff"),
        ("diff(x,2)", "variable name"),
        ("diff(x,x+1)", "variable name"),
        ("diff(x,e)", "different name"),
        ("integrate(x,x,0)", "2 or 4"),
        ("limit(x,x)", "3 arguments"),
        ("limit(1/x,x,0)", "left and right"),
        ("sum(k,k,3,1)", "increasing"),
        ("sum(k,k,1,1.5)", "integer"),
        ("simplify(x,y)", "1 argument"),
        ("integrate'(x)", "diff"),
        ("at(x)", "binding"),
        ("at(x, x=1, x=2)", "distinct"),
        ("at(x, x)", "="),
        ("at(x, 2=3)", "name"),
        ("at(x, x=)", "operand"),
        ("at(x, x=1/0)", "zero"),
        ("f(x)=x\nat(f,x=2)", "Call f(x)"),
        ("f(x)=x\nat(x,x=f)", "Call f(x)"),
        ("at(x, e=2)", "different name"),
        ("at(x, x=1", "Close"),
    ],
)
def test_invalid_forms_are_structured_errors(source: str, suggestion: str) -> None:
    result = Session().run(source)[-1]
    assert isinstance(result, ErrorResult), result
    assert result.error.line >= 1 and result.error.column >= 1
    assert suggestion in result.error.suggestion


@pytest.mark.parametrize(
    "source",
    [
        "at(integrate(x^x+y,x,0,1), y=x)",
        "f(y) = integrate(x^x+y,x,0,1)\nf(x)",
    ],
)
def test_replacements_cannot_capture_bound_integral_variables(source: str) -> None:
    session = Session()
    for line in source.splitlines()[:-1]:
        assert not isinstance(session.eval_line(line), ErrorResult)
    result = session.evaluate(source.splitlines()[-1])
    assert isinstance(result, ValueResult), result
    assert isinstance(result.value, ScalarValue)
    assert result.value.free_symbols == frozenset({"x"})


@pytest.mark.parametrize(
    "source",
    ["at(sum(k^k+x,k,1,n),x=k)", "f(x)=sum(k^k+x,k,1,n)\nf(k)"],
)
def test_replacements_cannot_capture_bound_sum_indices(source: str) -> None:
    session = Session()
    for line in source.splitlines()[:-1]:
        assert not isinstance(session.eval_line(line), ErrorResult)
    result = session.evaluate(source.splitlines()[-1])
    assert isinstance(result, ValueResult), result
    assert isinstance(result.value, ScalarValue)
    assert result.value.free_symbols == frozenset({"k", "n"})


def test_substitution_does_not_mutate_the_session() -> None:
    session = Session()
    session.eval_line("x = 9")
    session.eval_line("at(x^2, x=2)")
    session.eval_line("at(x^2, x=1/0)")
    result = session.eval_line("x")
    assert isinstance(result, MathResult)
    assert result.text == "9"
