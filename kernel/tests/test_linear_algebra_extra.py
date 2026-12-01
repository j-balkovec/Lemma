"""Public acceptance tests for additional exact linear algebra operations."""

import pytest

from lemma_math import ErrorResult, MathResult, Session


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("Rank(Matrix([[1,2],[2,4]]))", "1"),
        ("Rank(Matrix([[1,0,0],[0,1,0]]))", "2"),
        ("Rank(Matrix([[0,0]]))", "0"),
    ],
)
def test_rank_is_exact(source: str, expected: str) -> None:
    result = Session().eval_line(source)
    assert isinstance(result, MathResult), result
    assert result.text == expected


@pytest.mark.parametrize("source", ["Rank(1)", "Rank()", "Rank(Matrix([[a]]))"])
def test_rank_rejects_bad_or_parameter_dependent_inputs(source: str) -> None:
    result = Session().evaluate(source)
    assert isinstance(result, ErrorResult), result
    assert result.error.suggestion
