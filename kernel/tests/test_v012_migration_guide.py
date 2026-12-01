"""Every new error message in the v0.12 migration guide is real and triggerable."""

import re
from pathlib import Path

import pytest

from lemma_math import ErrorResult, Session

GUIDE = Path(__file__).resolve().parents[2] / "docs/guides/migrating-to-v0.12.md"

TRIGGERS = {
    "'{word}' is not a command.": "integrate x^2 dx",
    "'{name}' is not a defined function.": "integrate(x^2, x)",
    "'where' is not input syntax.": "x where x > 0",
    "'**' is not an operator.": "2**3",
    "This hybrid form was removed in v0.12.": "Integrate(x^2) dx",
    "'{word}' is a declaration word.": "real = 3",
    "'{name}' is not a Lemma name.": "Infinity",
    "This is an equation, not a definition.": "Det(A) = 0",
    "At binding {x} does not occur in the expression.": "At(x^2, z=1)",
    "An equation needs = or ==.": "Solve x > 1 for x",
    "Inside a call, an equation is written with ==.": "Solve(x^2 = 4, x)",
    "An equation argument is written lhs == rhs.": "Solve(x^2, x)",
    "Expected a variable, a declaration or a list.": "Solve(x == 1, [x, 2])",
    "Several variables are written as a list.": "Solve x = 1, y = 2 for x, y",
    "Solve needs at least one equation.": "Solve(x)",
    "DSolve needs the unknown as its last argument.": "DSolve(y' == y, y)",
    "A solution set is not a mathematical value.": "Solve(x^2 == 1, x) + 1",
    "A solution is a set of bindings, not a mathematical value.": (
        "Solve(x == 1, y == 2, [x, y])[1] + 1"
    ),
    "At expects name=value bindings or one solution.": "At(x, 3)",
    "A solution set takes one index.": "Solve(x == 1, y == 2, [x, y])[1, 1]",
    "An equation carries a requirement on a solve variable.": (
        "Solve(Assuming(x^2, positive(x)) == 4, x)"
    ),
    "The solution needs functions Lemma cannot write ({names}).": (
        "Solve(x*Exp(x) == 1, x)"
    ),
    "* multiplies by a scalar only.": "Matrix([[1]]) * Matrix([[1]])",
    "Matrix powers are limited to |n| <= 1000.": "Matrix([[1]])^1001",
    "Log needs a base.": "Log(8)",
}


def _guide_messages() -> list[str]:
    section = GUIDE.read_text().split("## New error messages", 1)[1]
    return [
        message.replace("\\|", "|")
        for message in re.findall(r"^\|\s*`(.+?)`\s*\|", section, re.MULTILINE)
    ]


def test_guide_lists_exactly_the_triggered_messages() -> None:
    assert sorted(_guide_messages()) == sorted(TRIGGERS)


@pytest.mark.parametrize(("message", "source"), TRIGGERS.items())
def test_each_guide_message_is_a_located_error(message: str, source: str) -> None:
    result = Session().evaluate(source)
    assert isinstance(result, ErrorResult), (source, result)
    pattern = re.escape(message)
    pattern = re.sub(r"\\\{\w+\\\}", ".+", pattern)
    assert re.fullmatch(pattern, result.error.message), (source, result.error.message)
    assert result.error.line == 1 and result.error.column >= 1
    assert result.error.suggestion
