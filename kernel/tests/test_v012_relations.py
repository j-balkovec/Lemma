"""v0.12 phase 2: == is the relation; statement sugar accepts = or ==."""

import pytest

from lemma_math import ErrorResult, Session, ValueResult


@pytest.mark.parametrize(
    ("sugar", "relation"),
    [
        ("Solve x^2 = 4 for x", "Solve x^2 == 4 for x"),
        (
            "Solve x + y = 1, x - y = 0 for [x, y]",
            "Solve x + y == 1, x - y == 0 for [x, y]",
        ),
        ("DSolve y' = y, y(0) = 1 for y(t)", "DSolve y' == y, y(0) == 1 for y(t)"),
    ],
)
def test_statement_sugar_reads_equals_as_relation(sugar: str, relation: str) -> None:
    first, second = Session().evaluate(sugar), Session().evaluate(relation)
    assert isinstance(first, ValueResult) and isinstance(second, ValueResult)
    assert first.presentation == second.presentation


def test_comparisons_are_relations_and_inequalities_are_not_equations() -> None:
    result = Session().evaluate("x^2 == 4")
    assert isinstance(result, ValueResult) and result.presentation.text == "x^2 == 4"
    for source in ("Solve x > 1 for x", "Solve x != 1, y = 2 for [x, y]"):
        error = Session().evaluate(source)
        assert isinstance(error, ErrorResult)
        assert error.error.message == "An equation needs = or ==."
