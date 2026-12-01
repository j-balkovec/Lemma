"""Calculus and substitution compose as mathematical expressions."""

import pytest

from lemma_math import ErrorResult, MathResult, ScalarValue, Session, ValueResult


@pytest.mark.parametrize(
    ("source", "text"),
    [
        ("Diff(x^3,x) + 1", "3*x^2 + 1"),
        ("Diff(x^2*y+y^3,x)", "2*x*y"),
        ("Diff(Diff(x^2*y^3,x),y)", "6*x*y^2"),
        ("Diff(Diff(x^3,x),x)", "6*x"),
        ("x = 9\nDiff(x^3,x)", "3*x^2"),
        ("Diff(velocity^3,velocity)", "3*velocity^2"),
        ("f(x) = x^3\ng(x) = Diff(f(x),x)\ng(2)", "12"),
        ("Integrate(x^2,x) + 1", "x^3/3 + 1"),
        ("2*Integrate(x^2,x,0,1)", "2/3"),
        ("Integrate(x,x,a,b)", "-a^2/2 + b^2/2"),
        ("Integrate(Exp(-x),x,0,infinity)", "1"),
        ("Diff(Integrate(x^2,x),x)", "x^2"),
        ("Limit(Sin(x)/x,x,0) + 1", "2"),
        ("Limit(x/(x+1),x,infinity)", "1"),
        ("Sum(k^2,k,1,n)", "n^3/3 + n^2/2 + n/6"),
        ("Sum(Diff(k*x^2,x),k,1,3)", "12*x"),
        ("f(x) = Sum(k*x,k,1,3)\nf(2)", "12"),
        ("a = Simplify(Sin(x)^2 + Cos(x)^2)\na", "1"),
        ("Expand((x+1)^2) + Factor(x^2-1)", "x^2 + 2*x + (x - 1)*(x + 1) + 1"),
        ("Approx(Integrate(x^2,x,0,1))", "Approx(0.3333333333333333)"),
        ("Approx(1/3)", "Approx(0.3333333333333333)"),
        ("At(x^2, x=3)", "9"),
        ("At(x,x=2)", "2"),
        ("f(t)=y\nf(2)", "y"),
        ("At(x+y, x=y, y=1)", "y + 1"),
        ("At(x+y, x=y, y=x)", "x + y"),
        ("x = 7\nAt(x^2,x=2)", "4"),
        ("y = 3\nAt(x+y,x=y,y=1)", "4"),
        ("f(x) = x^2\nAt(f(x),x=3)", "9"),
        ("At(Diff(x^3,x),x=2)", "12"),
        ("derivative = Diff(x^3,x)\nAt(derivative,x=2)", "12"),
        ("At(At(x+y,x=y),y=2)", "4"),
        ("f(t) = At(x^2,x=t)\nf(3)", "9"),
        ("At(Sum(k*x,k,1,3),x=2)", "12"),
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
        ("Diff(x)", "2 or more arguments"),
        ("Diff(x,2)", "right after its variable"),
        ("Diff(x,x,0)", "right after its variable"),
        ("Diff(x,x+1)", "variable name"),
        ("Diff(x,e)", "different name"),
        ("Integrate(x,x,0)", "2 or 4"),
        ("Limit(x,x)", "3 arguments"),
        ("Limit(1/x,x,0)", "left and right"),
        ("Sum(k,k,3,1)", "increasing"),
        ("Sum(k,k,1,1.5)", "integer"),
        ("Simplify(x,y)", "1 argument"),
        ("Integrate'(x)", "diff"),
        ("At(x)", "binding"),
        ("At(x, x=1, x=2)", "distinct"),
        ("At(x, x)", "="),
        ("At(x, 2=3)", "name"),
        ("At(x, x=)", "operand"),
        ("At(x, x=1/0)", "zero"),
        ("f(x)=x\nAt(f,x=2)", "Call f(x)"),
        ("f(x)=x\nAt(x,x=f)", "Call f(x)"),
        ("At(x, e=2)", "different name"),
        ("At(x, x=1", "Close"),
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
        "At(Integrate(x^x+y,x,0,1), y=x)",
        "f(y) = Integrate(x^x+y,x,0,1)\nf(x)",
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
    ["At(Sum(k^k+x,k,1,n),x=k)", "f(x)=Sum(k^k+x,k,1,n)\nf(k)"],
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
    session.eval_line("At(x^2, x=2)")
    session.eval_line("At(x^2, x=1/0)")
    result = session.eval_line("x")
    assert isinstance(result, MathResult)
    assert result.text == "9"


@pytest.mark.parametrize(
    ("source", "message"),
    [
        ("At(y,x=2)", "At binding x does not occur in the expression."),
        ("x = 7\na = x^2\nAt(a,x=2)", "At binding x does not occur in the expression."),
        (
            "At(Integrate(x^2,x,0,1),x=2)",
            "At binding x does not occur in the expression.",
        ),
        ("Integrate(x^2) dx", "This hybrid form was removed in v0.12."),
        ("Integrate(x+1)^2 dx", "This hybrid form was removed in v0.12."),
        ("Sum(k^2), k = 1..3", "This hybrid form was removed in v0.12."),
    ],
)
def test_v012_strict_at_and_removed_hybrids(source: str, message: str) -> None:
    result = Session().run(source)[-1]
    assert isinstance(result, ErrorResult), result
    assert result.error.message == message
