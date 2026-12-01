"""v0.12 phase 5: plain results round-trip and requirements print as relations."""

import pytest
import sympy as sp

from lemma_math import (
    BooleanValue,
    ErrorResult,
    ListValue,
    MatrixValue,
    ScalarValue,
    Session,
    ValueResult,
    VectorValue,
)
from lemma_math.values import EigenvaluesValue, MathValue

CORPUS = [
    "1/3",
    "2^(1/3)",
    "Sqrt(8)",
    "-x^2 + 3*x/2",
    "a^(-2)",
    "e^x",
    "Exp(1)",
    "pi*i",
    "(1 + i)^3",
    "Sqrt(3)*i/2 - 1/2",
    "Ln(8)",
    "Log(x, 2)",
    "Abs(x - 1)",
    "Sin(x)^2 + Cos(x)",
    "Asin(x) + Acos(x) + Atan(x) + Tan(x)",
    "Approx(1/3)",
    "Approx(pi)",
    "infinity",
    "-infinity",
    "x == 3",
    "x != 1",
    "x > 0 and y <= 2",
    "x < 0 or y > 0",
    "not (x > 0)",
    "true",
    "Piecewise(1, x > 0, x^2, x < -1, 0)",
    "[1, [2, x], []]",
    "Vector([1/2, x, Sqrt(2)])",
    "Matrix([[1, x], [0, 1/3]])",
    "Diff(x^3*y, x, y)",
    "Integrate(x^2, x)",
    "Integrate(Exp(-x^2), x)",
    "Integrate(Exp(-x^2), x, -infinity, infinity)",
    "Integrate(x^x, x, 0, 1)",
    "Integrate(Sin(x)/x, x)",
    "Diff(Abs(x), x)",
    "Sum(1/k^p, k, 1, infinity)",
    "Sum(k^2, k, 1, n)",
    "Limit(Sin(x)/x, x, 0)",
    "Limit(1/x^2, x, 0)",
    "Gradient(x^2*y, [x, y])",
    "Hessian(x^3 - 3*x*y + y^3, [x, y])",
    "Jacobian([x^2*y, Sin(x*y)], [x, y])",
    "Inverse(Matrix([[1, 2], [3, 4]]))",
    "Matrix([[1, 2], [3, 4]])^3",
    "Simplify(Sin(x)^2 + Cos(x)^2)",
    "Factor(x^2 - 1)",
    "Expand((x + 1)^3)",
    "At(x^2 + y, x=2)",
    "Det(Matrix([[a, b], [c, d]]))",
    "Dot(Vector([1, i]), Vector([1, 2]))",
    "Log(8, 2)",
]


def _plain(value: object) -> bool:
    return isinstance(
        value, (ScalarValue, BooleanValue, ListValue, VectorValue, MatrixValue)
    ) and not isinstance(value, EigenvaluesValue)


def _equal(first: MathValue | BooleanValue, second: MathValue | BooleanValue) -> bool:
    if type(first) is not type(second):
        return False
    if isinstance(first, ScalarValue) and isinstance(second, ScalarValue):
        a, b = first._expression, second._expression
        return bool(a == b or sp.simplify(a - b) == 0)
    if isinstance(first, BooleanValue) and isinstance(second, BooleanValue):
        return bool(first._expression == second._expression)
    if isinstance(first, ListValue) and isinstance(second, ListValue):
        return len(first.items) == len(second.items) and all(
            _equal(a, b) for a, b in zip(first.items, second.items, strict=True)
        )
    if isinstance(first, VectorValue) and isinstance(second, VectorValue):
        return len(first.entries) == len(second.entries) and all(
            _equal(a, b) for a, b in zip(first.entries, second.entries, strict=True)
        )
    assert isinstance(first, MatrixValue) and isinstance(second, MatrixValue)
    return first.shape == second.shape and all(
        _equal(a, b)
        for row_a, row_b in zip(first.rows, second.rows, strict=True)
        for a, b in zip(row_a, row_b, strict=True)
    )


@pytest.mark.parametrize("source", CORPUS)
def test_plain_result_text_round_trips(source: str) -> None:
    first = Session().evaluate(source)
    assert isinstance(first, ValueResult), (source, first)
    assert _plain(first.value), (source, first.value)
    again = Session().evaluate(first.presentation.text)
    assert isinstance(again, ValueResult), (source, first.presentation.text, again)
    assert isinstance(
        first.value, (ScalarValue, BooleanValue, ListValue, VectorValue, MatrixValue)
    )
    assert isinstance(
        again.value, (ScalarValue, BooleanValue, ListValue, VectorValue, MatrixValue)
    )
    assert _equal(first.value, again.value), (source, first.presentation.text)
    assert again.presentation.text == first.presentation.text


def test_requirements_print_as_relations_with_one_latex_wording() -> None:
    session = Session()
    for source, text in (
        ("Assuming(Sqrt(x^2), positive(x))", "x where x > 0"),
        ("Assuming(Sqrt(x^2), negative(x))", "-x where x < 0"),
        ("Assuming(x + 1, integer(x))", "x + 1 where integer(x)"),
        (
            "Inverse(Matrix([[1, 0], [0, a]]))",
            "Matrix([[1, 0], [0, 1/a]]) where a != 0",
        ),
        ("Rank(Matrix([[1, 0], [0, a]]))", "2 where a != 0; 1 where a == 0"),
    ):
        result = session.evaluate(source)
        assert isinstance(result, ValueResult), result
        assert result.presentation.text == text
    vector = session.evaluate("Inverse(Matrix([[1, 0], [0, a]]))")
    scalar = session.evaluate("Assuming(Sqrt(x^2), positive(x))")
    assert isinstance(vector, ValueResult) and isinstance(scalar, ValueResult)
    assert r"\text{where }" in vector.presentation.latex
    assert r"\text{where } x > 0" in scalar.presentation.latex
    violated = session.evaluate("At(Assuming(x, positive(x)), x=-1)")
    assert isinstance(violated, ErrorResult)
    assert violated.error.message == "Assumption violated: -1 > 0."
