"""v0.11 phase 2: certified complete exact solutions of polynomial systems."""

import pytest

from lemma_math import ErrorResult, Session, ValueResult
from lemma_math.values import SolutionSetValue


def solve(source: str) -> ValueResult | ErrorResult:
    session = Session()
    lines = source.splitlines()
    for line in lines[:-1]:
        assert isinstance(session.evaluate(line), ValueResult), line
    result = session.evaluate(lines[-1])
    assert isinstance(result, (ValueResult, ErrorResult))
    return result


CRITICAL = "f(x, y) = x^3 - 3*x*y + y^3\nfx = Diff(f(x, y), x)\nfy = Diff(f(x, y), y)\n"


def test_motivating_system_returns_every_exact_critical_point() -> None:
    result = solve(CRITICAL + "Solve fx = 0, fy = 0 for [x, y]")
    assert isinstance(result, ValueResult)
    assert isinstance(result.value, SolutionSetValue)
    assert result.presentation.text == (
        "{x = 0, y = 0}, {x = 1, y = 1}, "
        "{x = -1/2 - Sqrt(3)*i/2, y = -1/2 + Sqrt(3)*i/2}, "
        "{x = -1/2 + Sqrt(3)*i/2, y = -1/2 - Sqrt(3)*i/2}"
    )
    assert result.presentation.latex.startswith(
        r"\left\{x = 0, y = 0\right\},\quad \left\{x = 1, y = 1\right\}"
    )


def test_real_declarations_keep_only_real_points() -> None:
    result = solve(CRITICAL + "Solve fx = 0, fy = 0 for [real(x), real(y)]")
    assert isinstance(result, ValueResult)
    assert result.presentation.text == "{x = 0, y = 0}, {x = 1, y = 1}"


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("Solve x + y = 1, x - y = 0 for [x, y]", "{x = 1/2, y = 1/2}"),
        ("Solve x + y = 1, x + y = 2 for [x, y]", "no solution"),
        ("Solve 1/x = 1, y = 2 for [x, y]", "{x = 1, y = 2}"),
        ("Solve (x^2 - 1)/(x - 1) = 0, y = x for [x, y]", "{x = -1, y = -1}"),
        ("Solve x^2 = 4, x^2 = 4 for x", "x = -2, x = 2"),
        (
            "Solve x^2 = 2, y^2 = x for [real(x), real(y)]",
            "{x = Sqrt(2), y = -2^(1/4)}, {x = Sqrt(2), y = 2^(1/4)}",
        ),
        (
            "Solve x^2 + y^2 = 1, x = y for [real(x), positive(y)]",
            "{x = Sqrt(2)/2, y = Sqrt(2)/2}",
        ),
        (
            "Solve x^2 = 1, y = 2*x, z = x + y for [x, y, z]",
            "{x = -1, y = -2, z = -3}, {x = 1, y = 2, z = 3}",
        ),
        ("x = 7\nSolve x + y = 3, x - y = 1 for [x, y]", "{x = 2, y = 1}"),
    ],
)
def test_linear_rational_and_inconsistent_systems(source: str, expected: str) -> None:
    result = solve(source)
    assert isinstance(result, ValueResult), result
    assert result.presentation.text == expected


@pytest.mark.parametrize(
    ("source", "message"),
    [
        ("Solve x^5 - x - 1 = 0, y = x for [x, y]", "every solution exactly"),
        ("Solve x + y = 1 for [x, y]", "infinitely many"),
        ("Solve 1/x = y, x*y = 1 for [x, y]", "infinitely many"),
        ("Solve x + y = a, x - y = 0 for [x, y]", "parameters"),
        ("Solve Sin(x) = 0, y = x for [x, y]", "polynomial or rational"),
        ("Solve Sqrt(2)*x = 1, y = x for [x, y]", "polynomial or rational"),
        ("Solve x = Approx(1/2), y = x for [x, y]", "exact coefficients"),
        ("Solve x = 1, y = 2", "needs its variables"),
        ("Solve x = 1, y = 2 for [x, x]", "Repeated"),
        ("Solve x = x, y = y for [x, y]", "identity"),
        ("Solve x = 1, y = 2 for x, y", "written as a list"),
    ],
)
def test_unsolvable_systems_are_located_errors(source: str, message: str) -> None:
    result = solve(source)
    assert isinstance(result, ErrorResult), result
    assert message in result.error.message
    assert result.error.line == source.count("\n") + 1


def test_single_equation_behavior_is_unchanged_and_declarations_filter() -> None:
    assert solve("Solve x^2 = 4 for x").presentation.text == "x = -2, x = 2"  # type: ignore[union-attr]
    assert solve("Solve x^2 = -1 for x").presentation.text == "x = -i, x = i"  # type: ignore[union-attr]
    assert solve("Solve x^2 = -1 for real(x)").presentation.text == "no solution"  # type: ignore[union-attr]
    assert solve("Solve x^2 = 4 for positive(x)").presentation.text == "x = 2"  # type: ignore[union-attr]
    assert solve("Solve x^3 = 8 for integer(x)").presentation.text == "x = 2"  # type: ignore[union-attr]
    undecided = solve("Solve x^2 = a for real(x)")
    assert isinstance(undecided, ErrorResult)
    assert "could not be decided" in undecided.error.message
