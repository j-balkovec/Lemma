"""v0.12 phase 1: silent traps become located errors."""

import pytest

from lemma_math import ErrorResult, Session, ValueResult


def error(source: str) -> tuple[str, str, int]:
    session = Session()
    lines = source.splitlines()
    for line in lines[:-1]:
        assert isinstance(session.evaluate(line), ValueResult), line
    result = session.evaluate(lines[-1])
    assert isinstance(result, ErrorResult), result
    return result.error.message, result.error.suggestion, result.error.column


@pytest.mark.parametrize(
    ("source", "command"),
    [
        ("integrate x^2 dx", "Integrate"),
        ("solve x^2 = 4 for x", "Solve"),
        ("lim x->0 Sin(x)/x", "Limit"),
        ("dsolve y' = y for y(t)", "DSolve"),
        ("diff x^2, x", "Diff"),
        ("sum k, k = 1..3", "Sum"),
        ("simplify x", "Simplify"),
    ],
)
def test_lowercase_commands_are_not_products(source: str, command: str) -> None:
    message, suggestion, column = error(source)
    assert message.endswith("is not a command.")
    assert f"Did you mean {command}?" in suggestion
    assert column == 1


def test_undefined_lowercase_command_call_suggests_capitalized() -> None:
    message, suggestion, _ = error("integrate(x^2, x)")
    assert message == "'integrate' is not a defined function."
    assert "Did you mean Integrate(x^2, x)?" in suggestion


def test_user_bindings_named_like_commands_need_explicit_operators() -> None:
    session = Session()
    assert isinstance(session.evaluate("sum = 3"), ValueResult)
    result = session.evaluate("sum*2")
    assert isinstance(result, ValueResult) and result.presentation.text == "6"


@pytest.mark.parametrize(
    ("source", "message", "suggestion"),
    [
        ("x where x > 0", "'where' is not input syntax.", "Assuming"),
        ("where = 1", "'where' is not input syntax.", "Piecewise"),
        ("2**3", "'**' is not an operator.", "Use ^"),
        (
            "Integrate(x^2) dx",
            "This hybrid form was removed in v0.12.",
            "Integrate(f, x)",
        ),
        (
            "Sum(k^2), k = 1..3",
            "This hybrid form was removed in v0.12.",
            "Sum(f, k, 1, 3)",
        ),
        ("real = 3", "'real' is a declaration word.", "real(x)"),
        ("x = positive", "'positive' is a declaration word.", "positive(x)"),
        ("integer(2)", "'integer' is a declaration word.", "Assuming"),
        ("negative(x) = x < 0", "'negative' is reserved.", "different name"),
        ("Pi", "'Pi' is not a Lemma name.", "Did you mean pi?"),
        ("PI = 3", "'PI' is not a Lemma name.", "Did you mean pi?"),
        ("True", "'True' is not a Lemma name.", "Did you mean true?"),
        ("False and true", "'False' is not a Lemma name.", "Did you mean false?"),
        ("oo", "'oo' is not a Lemma name.", "Did you mean"),
        ("f(x) = Pi*x", "'Pi' is not a Lemma name.", "Did you mean pi?"),
        ("Diff(x^2, Pi)", "'Pi' is not a Lemma name.", "Did you mean pi?"),
        ("Det(A) = 0", "This is an equation, not a definition.", "Use =="),
        ("Sin(x) = 1", "This is an equation, not a definition.", "Use =="),
        ("f(2) = 3", "This is an equation, not a definition.", "Use =="),
        ("x + 1 = 3", "This is an equation, not a definition.", "Use =="),
        ("At(y, x=2)", "At binding x does not occur in the expression.", "spelling"),
        (
            "At(x^2, x=2, z=5)",
            "At binding z does not occur in the expression.",
            "spelling",
        ),
    ],
)
def test_traps_are_located_errors(source: str, message: str, suggestion: str) -> None:
    actual, hint, column = error(source)
    assert actual == message
    assert suggestion in hint
    assert column >= 1


def test_e_and_i_capitals_stay_ordinary_names() -> None:
    session = Session()
    for line in ("E = 2", "I = 5"):
        assert isinstance(session.evaluate(line), ValueResult)
    result = session.evaluate("I + E")
    assert isinstance(result, ValueResult) and result.presentation.text == "7"


def test_strict_at_accepts_variables_in_requirements_and_cases() -> None:
    session = Session()
    for line, expected in (
        ("At(Assuming(1, positive(x)), x=2)", "1"),
        ("At(Integrate(x^k, x), k=2)", "x^3/3"),
        ("At(x + y, x=y, y=1)", "y + 1"),
    ):
        result = session.evaluate(line)
        assert isinstance(result, ValueResult), (line, result)
        assert result.presentation.text == expected
