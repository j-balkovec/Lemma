"""Sampled trapezoids integrate the stated linear interpolant exactly."""

import pytest

from lemma_math import ErrorResult, Session, ValueResult


def text(session: Session, source: str) -> str:
    result = session.evaluate(source)
    assert isinstance(result, ValueResult), result
    return result.presentation.text


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("Trapz(Vector([0,1,3]),Vector([0,2,2]))", "5"),
        ("Trapz(Vector([0,1,2]),Vector([0,1,4]))", "3"),
        ("Trapz(Vector([-1,1]),Vector([-2,2]))", "0"),
        ("Trapz(Vector([0,1/2,2]),Vector([1,-1,3]))", "3/2"),
    ],
)
def test_exact_interpolant_area(source: str, expected: str) -> None:
    assert text(Session(), source) == expected


def test_conditional_inputs_keep_their_requirements() -> None:
    session = Session()
    text(session, "v=Simplify(Inverse(Matrix([[a,0],[0,1]])) @ Vector([a,2]))")
    assert text(session, "Trapz(Vector([0,1]),v)") == "3/2 where a != 0"
    error = session.evaluate("At(Trapz(Vector([0,1]),v),a=0)")
    assert isinstance(error, ErrorResult)
    assert "a != 0" in error.error.message


@pytest.mark.parametrize(
    "source",
    [
        "Trapz(Vector([]),Vector([]))",
        "Trapz(Vector([0]),Vector([1]))",
        "Trapz(Vector([0,1]),Vector([1]))",
        "Trapz(Vector([0,0]),Vector([1,2]))",
        "Trapz(Vector([1,0]),Vector([1,2]))",
        "Trapz(Vector([0,x]),Vector([1,2]))",
        "Trapz(Vector([0,1]),Vector([1,i]))",
        "Trapz(Vector([0,1]),Vector([1,Approx(2)]))",
        "Trapz([0,1],Vector([1,2]))",
        "Trapz(Vector([0,2^5000]),Vector([1,2]))",
        "Trapz(Vector([0,1]))",
    ],
)
def test_invalid_samples_produce_located_errors(source: str) -> None:
    result = Session().evaluate(source)
    assert isinstance(result, ErrorResult), result
    assert result.error.suggestion


def test_sample_count_is_bounded() -> None:
    samples = ",".join("0" for _ in range(10001))
    result = Session().evaluate(f"Trapz(Vector([{samples}]),Vector([{samples}]))")
    assert isinstance(result, ErrorResult)
    assert result.error.message == "Invalid sampled integration shape."


def test_rational_bit_budget_is_enforced() -> None:
    result = Session().evaluate("Trapz(Vector([0,2^5000]),Vector([1,2]))")
    assert isinstance(result, ErrorResult)
    assert "size limit" in result.error.message
