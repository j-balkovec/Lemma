"""Structured display text can be evaluated back to the same value."""

import pytest

from lemma_math import Session, ValueResult


@pytest.mark.parametrize(
    "source",
    [
        "Vector([])",
        "Vector([1,2/3,-4])",
        "Vector([x^2,Sin(x),Sqrt(x),i,e,pi])",
        "Vector([Piecewise(1,x>0,0)])",
        "Vector([Piecewise(1,x==0,0)])",
        "Vector([Approx(1/3)])",
        "Vector([infinity,-infinity])",
        "Matrix([[1,2],[3,4]])",
        "Matrix([[x^2,Sin(x)],[i,1/3]])",
        "[Vector([1,2]),Matrix([[x]]),[3,4]]",
    ],
)
def test_structured_text_round_trips(source: str) -> None:
    original = Session().evaluate(source)
    assert isinstance(original, ValueResult), original
    again = Session().evaluate(original.presentation.text)
    assert isinstance(again, ValueResult), (original.presentation.text, again)
    assert again.value == original.value


def test_unresolved_predicate_text_round_trips() -> None:
    original = Session().evaluate("x==2")
    assert isinstance(original, ValueResult)
    again = Session().evaluate(original.presentation.text)
    assert isinstance(again, ValueResult), again
    assert again.value == original.value
