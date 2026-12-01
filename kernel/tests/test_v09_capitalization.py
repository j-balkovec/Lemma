"""Acceptance coverage for the v0.9 built-in namespace."""

import pytest

from lemma_math import ErrorResult, MathResult, Session


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("Diff(x^3,x)", "3*x**2"),
        ("Integrate(x,x)", "x**2/2"),
        ("Sin(pi/2)", "1"),
        ("Sqrt(4)", "2"),
        ("Limit(Sin(x)/x,x,0)", "1"),
        ("Limit x->0 Sin(x)/x", "1"),
        ("Dot(Vector([1,2]),Vector([3,4]))", "11"),
        ("At(x^2,x=2)", "4"),
    ],
)
def test_capitalized_builtins(source: str, expected: str) -> None:
    result = Session().eval_line(source)
    assert isinstance(result, MathResult), result
    assert result.text == expected


def test_lowercase_user_bindings_do_not_replace_builtins() -> None:
    session = Session()
    assert isinstance(session.eval_line("exp(2)"), ErrorResult)
    assert isinstance(session.eval_line("exp(x)=x+1"), MathResult)
    value = session.eval_line("exp(2)")
    assert isinstance(value, MathResult) and value.text == "3"
    assert isinstance(session.eval_line("Exp(x)=x+1"), ErrorResult)
    assert isinstance(session.eval_line("sin=3"), MathResult)
    assert isinstance(session.eval_line("sin(2)"), ErrorResult)
    assert isinstance(session.eval_line("Sin(pi/2)"), MathResult)


@pytest.mark.parametrize(
    ("source", "suggestion"),
    [
        ("Vector(1)", "Vector([scalar, ...])"),
        ("Transpose(1)", "Transpose(v) or Transpose(A)"),
        ("Linsolve(1,2)", "Linsolve(A, b)"),
        ("Map(1,2)", "Map(f, value)"),
        ("Row(1,1)", "Row(A, i)"),
        ("[1]+1", "Vector(...) or rectangular rows with Matrix(...)"),
        ("Vector([1])*Vector([2])", "Dot(u,v)"),
        ("Matrix([[1]])[1,2,3]", "Row(A,i) and Column(A,j)"),
    ],
)
def test_diagnostic_suggestions_use_current_builtin_names(
    source: str, suggestion: str
) -> None:
    result = Session().evaluate(source)
    assert isinstance(result, ErrorResult)
    assert suggestion in result.error.suggestion


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("Det(Matrix([[1,2],[3,4]]))", "-2"),
        ("Det(Matrix([[x,1],[0,2]]))", "2*x"),
        ("Det(Matrix([[1,2],[2,4]]))", "0"),
    ],
)
def test_determinant_is_exact(source: str, expected: str) -> None:
    result = Session().eval_line(source)
    assert isinstance(result, MathResult)
    assert result.text == expected


@pytest.mark.parametrize(
    "source",
    ["Det(1)", "Det(Matrix([[1,2]]))", "Det()", "Det(Assuming(x,positive(x)))"],
)
def test_determinant_rejects_invalid_input(source: str) -> None:
    assert isinstance(Session().evaluate(source), ErrorResult)


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("Trace(Matrix([[1,2],[3,4]]))", "5"),
        ("Trace(Matrix([[x,1],[0,2]]))", "x + 2"),
        ("Trace(Matrix([[-2,1],[0,2]]))", "0"),
    ],
)
def test_trace_is_exact(source: str, expected: str) -> None:
    result = Session().eval_line(source)
    assert isinstance(result, MathResult)
    assert result.text == expected


@pytest.mark.parametrize(
    "source",
    ["Trace(1)", "Trace(Matrix([[1,2]]))", "Trace()", "Trace(Assuming(x,positive(x)))"],
)
def test_trace_rejects_invalid_input(source: str) -> None:
    assert isinstance(Session().evaluate(source), ErrorResult)


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("Inverse(Matrix([[2,0],[0,1]]))", "matrix([[1/2, 0], [0, 1]])"),
        ("Inverse(Matrix([[1,x],[0,1]]))", "matrix([[1, -x], [0, 1]])"),
        ("Inverse(Matrix([[0,1],[1,0]]))", "matrix([[0, 1], [1, 0]])"),
    ],
)
def test_inverse_is_exact(source: str, expected: str) -> None:
    result = Session().eval_line(source)
    assert isinstance(result, MathResult)
    assert result.text == expected


@pytest.mark.parametrize(
    ("source", "message"),
    [
        ("Inverse(Matrix([[1,2],[2,4]]))", "Matrix is singular"),
        (
            "Inverse(Matrix([[x,0],[0,1]]))",
            "invertibility: determinant depends on symbols",
        ),
        ("Inverse(Matrix([[1,2]]))", "Invalid arguments for Inverse"),
        ("Inverse(1)", "Invalid arguments for Inverse"),
        ("Inverse()", "Invalid arguments for Inverse"),
        ("Inverse(Assuming(x,positive(x)))", "conditional values"),
    ],
)
def test_inverse_reports_invalid_or_unproven_cases(source: str, message: str) -> None:
    result = Session().evaluate(source)
    assert isinstance(result, ErrorResult)
    assert message in result.error.message
