"""Scalar case-split arithmetic retains branch and shared requirements."""

import pytest

from lemma_math import ErrorResult, Session, ValueResult


def result(session: Session, source: str) -> str:
    value = session.evaluate(source)
    assert isinstance(value, ValueResult), value
    return value.presentation.text


def test_arithmetic_maps_over_scalar_branches() -> None:
    session = Session()
    result(session, "C=Integrate(x^k,x)")
    assert result(session, "At(C+1,k=-1)") == "Ln(x) + 1"
    assert result(session, "At(1-C,k=-1)") == "1 - Ln(x)"
    assert result(session, "At(2*C,k=2)") == "2*x^3/3"


def test_shared_requirements_survive_arithmetic() -> None:
    session = Session()
    result(
        session, "M=Simplify(Inverse(Matrix([[a,0],[0,1]])) @ Matrix([[a,0],[0,a-1]]))"
    )
    result(session, "S=Rank(M)")
    assert result(session, "At(S+1,a=1)") == "2"
    error = session.evaluate("At(S+1,a=0)")
    assert isinstance(error, ErrorResult)
    assert "a != 0" in error.error.message


@pytest.mark.parametrize(
    "expression", ["C/2", "C^2", "C+C", "C+x", "C+Approx(1)", "C+Vector([1])"]
)
def test_unsupported_combinations_remain_errors(expression: str) -> None:
    session = Session()
    result(session, "C=Integrate(x^k,x)")
    error = session.evaluate(expression)
    assert isinstance(error, ErrorResult)
    assert error.error.message == "This operation does not accept a case split."
