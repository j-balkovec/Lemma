"""Explicit precision applies only to exact, finite real scalar inputs."""

import pytest
import sympy as sp

from lemma_math import ErrorResult, Session, ValueResult
from lemma_math.values import ScalarValue


@pytest.mark.parametrize("digits", [2, 15, 30, 50, 100])
def test_exact_input_round_trips_at_requested_precision(digits: int) -> None:
    session = Session()
    original = session.evaluate(f"Approx(pi, {digits})")
    assert isinstance(original, ValueResult)
    assert isinstance(original.value, ScalarValue)
    assert original.value._expression == sp.pi.evalf(digits, strict=True)
    reconstructed = Session().evaluate(original.presentation.text)
    assert isinstance(reconstructed, ValueResult)
    assert isinstance(reconstructed.value, ScalarValue)
    assert reconstructed.value._expression == original.value._expression
    assert reconstructed.value._expression._prec == original.value._expression._prec


@pytest.mark.parametrize(
    "source",
    [
        "Approx(pi, 1)",
        "Approx(pi, 101)",
        "Approx(pi, -2)",
        "Approx(pi, 2+3)",
        "Approx(pi, n)",
        "Approx(x, 30)",
        "Approx(i, 30)",
        "Approx(infinity, 30)",
        "Approx(Vector([1]), 30)",
        "Approx(Approx(1/3), 30)",
        "Approx(Assuming(x, positive(x)), 30)",
    ],
)
def test_invalid_precision_or_input_reports_located_error(source: str) -> None:
    result = Session().evaluate(source)
    assert isinstance(result, ErrorResult), result
    assert result.error.suggestion


def test_legacy_approximation_is_unchanged() -> None:
    result = Session().evaluate("Approx(1/3)")
    assert isinstance(result, ValueResult)
    assert result.presentation.text == "Approx(0.3333333333333333)"


def test_zero_preserves_requested_precision() -> None:
    value = Session().evaluate("Approx(0, 30)")
    assert isinstance(value, ValueResult)
    assert isinstance(value.value, ScalarValue)
    assert isinstance(value.value._expression, sp.Float)
    assert value.value._expression._prec == sp.Float(0, 30)._prec
    again = Session().evaluate(value.presentation.text)
    assert isinstance(again, ValueResult)
    assert isinstance(again.value, ScalarValue)
    assert again.value._expression._prec == value.value._expression._prec


def test_erased_approximation_provenance_is_not_treated_as_exact() -> None:
    session = Session()
    assert isinstance(session.evaluate("x=Approx(1/3)"), ValueResult)
    for source in (
        "Approx(Approx(1/3)-Approx(1/3), 50)",
        "Approx(0*Approx(1/3), 50)",
        "Approx(x-x, 50)",
    ):
        assert isinstance(session.evaluate(source), ErrorResult), source
