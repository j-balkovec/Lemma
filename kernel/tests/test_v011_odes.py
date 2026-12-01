"""v0.11 phase 3: closed-form ODEs and the erased-denominator rule."""

import pickle

import pytest

from lemma_math import ErrorResult, Session, ValueResult
from lemma_math.values import FunctionValue
from lemma_tooling.execution import execute


def evaluate(session: Session, source: str) -> ValueResult:
    result = session.evaluate(source)
    assert isinstance(result, ValueResult), result
    return result


def text(session: Session, source: str) -> str:
    return evaluate(session, source).presentation.text


def test_forced_oscillator_with_initial_conditions() -> None:
    session = Session()
    result = evaluate(
        session, "y = DSolve(y'' + 4*y == Sin(t), y(0) == 0, y'(0) == 1, y(t))"
    )
    assert isinstance(result.value, FunctionValue)
    assert result.presentation.text == "y(t) = Sin(t)/3 + Sin(2*t)/3"
    assert result.presentation.latex == (
        r"y^{\prime\prime}\left(t\right) + 4 y\left(t\right) = \sin{\left(t \right)},"
        r"\quad y\left(0\right) = 0,\quad y^{\prime}\left(0\right) = 1"
        r" \;\Longrightarrow\; y{\left(t \right)} = \frac{\sin{\left(t \right)}}{3}"
        r" + \frac{\sin{\left(2 t \right)}}{3}"
    )
    assert text(session, "y(0)") == "0"
    assert text(session, "y'(0)") == "1"
    assert text(session, "y''(t) + 4*y(t)") == "Sin(t)"


def test_explicit_prime_notation_matches_bare_notation() -> None:
    session = Session()
    assert text(session, "DSolve y'(t) = -y(t), y(1) = 2 for y(t)") == (
        "y(t) = 2*e*Exp(-t)"
    )


def test_symbolic_growth_rate_evaluated_at_half_life_needs_k_nonzero() -> None:
    session = Session()
    assert text(session, "y = DSolve(y' == k*y, y(t))") == "y(t) = C₁*Exp(k*t)"
    assert text(session, "y(Ln(2)/k)") == "2*C₁ where k != 0"
    assert text(session, "At(y(t), t=Ln(2)/k, C1=5)") == "10 where k != 0"
    error = session.evaluate("At(y(Ln(2)/k), k=0)")
    assert isinstance(error, ErrorResult)
    assert error.error.message == "Assumption violated: k != 0."


def test_parameter_denominators_become_retained_requirements() -> None:
    session = Session()
    result = evaluate(
        session, "y = DSolve(y'' + w^2*y == Sin(t), y(0) == 0, y'(0) == 0, y(t))"
    )
    assert result.presentation.text.endswith("where w != 1, w != 0, w != -1")
    assert text(session, "y(0)") == "0 where w != 1, w != 0, w != -1"
    assert text(session, "At(y'(0), w=2)") == "0"
    resonant = session.evaluate("At(y(t), w=1)")
    assert isinstance(resonant, ErrorResult)
    assert resonant.error.message == "Assumption violated: w != 1."


def test_dsolve_binds_only_through_definition() -> None:
    session = Session()
    evaluate(session, "y = 3")
    evaluate(session, "t = 4")
    assert text(session, "DSolve y' = 2, y(0) = 1 for y(t)") == "y(t) = 2*t + 1"
    assert text(session, "y") == "3"
    evaluate(session, "g = DSolve(y' == 2, y(0) == 1, y(t))")
    assert text(session, "g(s)") == "2*s + 1"
    assert text(session, "g(t)") == "9"
    assert text(session, "t") == "4"


@pytest.mark.parametrize(
    ("source", "message"),
    [
        ("DSolve Sin(y') = 1 for y(t)", "Only linear ODEs"),
        ("DSolve y' = y^2 for y(t)", "Only linear ODEs"),
        ("DSolve y'' = t*y for y(t)", "special functions (airyai, airybi)"),
        ("DSolve y = 3 for y(t)", "no derivative"),
        ("DSolve y' = y(2*t) for y(t)", "applies only to t"),
        ("DSolve y' = y, y' = 2 for y(t)", "exactly one differential equation"),
        ("DSolve y' = y, y(0) = y for y(t)", "cannot mention the unknown"),
        ("DSolve y' = y, y(t + 1) = 1 for y(t)", "free of t"),
        ("DSolve y'' + y = 0, y(0) = 1, y(0) = 2 for y(t)", "Repeated initial"),
        ("DSolve y' = y for y", "Expected '('"),
        ("DSolve y' = y for t(t)", "different names"),
        ("DSolve y' = y for Sin(t)", "reserved"),
        ("DSolve y' = Exp(t^2)*y + 1 for y(t)", "No closed-form"),
    ],
)
def test_unsolvable_odes_are_located_errors(source: str, message: str) -> None:
    result = Session().evaluate(source)
    assert isinstance(result, ErrorResult), result
    assert message in result.error.message
    assert result.error.line == 1


def test_erased_denominators_survive_at_and_calls() -> None:
    session = Session()
    assert text(session, "At(Exp(k*t), t=Ln(2)/k)") == "2 where k != 0"
    assert text(session, "At(x^2, x=1/a)") == "a^(-2)"
    evaluate(session, "f(x) = x*a")
    assert text(session, "f(1/a)") == "1 where a != 0"
    assert text(session, "f(1/2)") == "a/2"


def test_infoview_binds_and_labels_dsolve() -> None:
    lines = execute("y = DSolve(y' == y, y(0) == 1, y(t))\ny(1)")["lines"]
    assert lines[0]["label"] == "DSOLVE → y"
    assert lines[0]["binding"]["name"] == "y"
    assert lines[0]["binding"]["kind"] == "function"
    assert lines[0]["binding"]["text"] == "y(t) = Exp(t)"
    assert r"y^{\prime}\left(t\right)" in lines[0]["latex"]
    assert lines[1]["text"] == "e"


def test_solution_values_survive_snapshot_serialization() -> None:
    session = Session()
    result = evaluate(session, "y = DSolve(y' == k*y, y(0) == 1, y(t))")
    restored = pickle.loads(pickle.dumps(result))
    assert restored == result
    function = session._environment["y"]
    assert isinstance(function, FunctionValue)
    assert pickle.loads(pickle.dumps(function)) == function
