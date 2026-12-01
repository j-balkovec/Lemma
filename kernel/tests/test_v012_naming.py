"""v0.12 phase 4: lowercase constants, renamed built-ins, @, M^n, Log and rows."""

import pytest

from lemma_math import ConditionalValue, ErrorResult, Session, ValueResult


def text(source: str, session: Session | None = None) -> str:
    result = (session or Session()).evaluate(source)
    assert isinstance(result, ValueResult), (source, result)
    return result.presentation.text


def error(source: str) -> tuple[str, str]:
    result = Session().evaluate(source)
    assert isinstance(result, ErrorResult), (source, result)
    return result.error.message, result.error.suggestion


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("infinity", "infinity"),
        ("-infinity", "-infinity"),
        ("∞", "infinity"),
        ("Integrate(Exp(-2*x), x, 0, infinity)", "1/2"),
        ("Limit(1/x^2, x, 0)", "infinity"),
        ("LinSolve(Matrix([[1,2],[3,4]]), Vector([1,1]))", "Vector([-1, 1])"),
        ("AsRow(Vector([1,2]))", "Matrix([[1, 2]])"),
        ("AsColumn(Vector([1,2]))", "Matrix([[1], [2]])"),
        (
            "Matrix([[1,2],[3,4]]) @ Matrix([[1,2],[3,4]])",
            "Matrix([[7, 10], [15, 22]])",
        ),
        ("2 * Matrix([[1,2],[3,4]])", "Matrix([[2, 4], [6, 8]])"),
        ("Matrix([[1,2],[3,4]])^2", "Matrix([[7, 10], [15, 22]])"),
        ("Matrix([[1,2],[3,4]])^0", "Matrix([[1, 0], [0, 1]])"),
        ("Matrix([[1,2],[3,4]])^-1", "Matrix([[-2, 1], [3/2, -1/2]])"),
        ("Matrix([[1,2],[3,4]])^(-2)", "Matrix([[11/2, -5/2], [-15/4, 7/4]])"),
        ("Log(8, 2)", "3"),
        ("Log(x, b)", "Ln(x)/Ln(b)"),
        ("Log(Vector([4, 8]), 2)", "Vector([2, 3])"),
        ("Matrix([[1,2],[3,4]])[2]", "Vector([3, 4])"),
        ("Matrix([[1,2],[3,4]])[2][1]", "3"),
        ("Matrix([[1,2],[3,4]])[2, 1]", "3"),
    ],
)
def test_v012_names_and_operators(source: str, expected: str) -> None:
    assert text(source) == expected


def test_negative_matrix_power_carries_the_inverse_condition() -> None:
    result = Session().evaluate("Matrix([[2,1],[1,a]])^(-1)")
    assert isinstance(result, ValueResult)
    assert isinstance(result.value, ConditionalValue)
    assert result.presentation.text.endswith("where a != 1/2")
    singular = Session().evaluate("Matrix([[1,2],[2,4]])^(-1)")
    assert isinstance(singular, ErrorResult)
    assert singular.error.message == "Matrix is singular and cannot be inverted."


@pytest.mark.parametrize(
    ("source", "message", "suggestion"),
    [
        ("Infinity", "'Infinity' is not a Lemma name.", "Did you mean infinity?"),
        ("inf", "'inf' is not a Lemma name.", "Did you mean infinity?"),
        ("oo", "'oo' is not a Lemma name.", "Did you mean infinity?"),
        ("Linsolve(A, b)", "'Linsolve' is not a Lemma name.", "Did you mean LinSolve?"),
        ("Asrow(v)", "'Asrow' is not a Lemma name.", "Did you mean AsRow?"),
        ("Ascolumn(v)", "'Ascolumn' is not a Lemma name.", "Did you mean AsColumn?"),
        ("Matmul(A, B)", "'Matmul' is not a Lemma name.", "@"),
        ("Matrix([[1]]) * Matrix([[1]])", "* multiplies by a scalar only.", "Use @"),
        ("Matrix([[1]]) * Vector([1])", "* multiplies by a scalar only.", "Use @"),
        ("Vector([1]) * Vector([1])", "* multiplies by a scalar only.", "Dot(u, v)"),
        ("Matrix([[1,2]])^2", "Invalid arguments for ^.", "square matrix"),
        ("Matrix([[1]])^(1/2)", "Invalid arguments for ^.", "exact integer"),
        ("Matrix([[1]])^1001", "Matrix powers are limited to |n| <= 1000.", "smaller"),
        ("Log(8)", "Log needs a base.", "Ln(x)"),
        ("Map(Log, Vector([1]))", "Log needs a base.", "Log(x, b)"),
        ("Log = 3", "'Log' is reserved.", "different name"),
        ("infinity = 1", "'infinity' is reserved.", "different name"),
    ],
)
def test_old_spellings_are_located_errors(
    source: str, message: str, suggestion: str
) -> None:
    actual, hint = error(source)
    assert actual == message
    assert suggestion in hint
