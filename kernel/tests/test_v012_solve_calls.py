"""v0.12 phase 3: composable Solve and DSolve, solution sets and fresh constants."""

import pickle

import pytest

from lemma_math import (
    ErrorResult,
    FunctionValue,
    Session,
    SolutionPoint,
    SolutionSetValue,
    ValueResult,
)
from lemma_tooling.execution import execute


def run(session: Session, source: str) -> ValueResult:
    result = session.evaluate(source)
    assert isinstance(result, ValueResult), (source, result)
    return result


def text(session: Session, source: str) -> str:
    return run(session, source).presentation.text


def error(session: Session, source: str) -> str:
    result = session.evaluate(source)
    assert isinstance(result, ErrorResult), (source, result)
    return result.error.message


CRITICAL = [
    "f(x, y) = x^3 - 3*x*y + y^3",
    "points = Solve(Diff(f(x, y), x) == 0, Diff(f(x, y), y) == 0, [real(x), real(y)])",
    "H = Hessian(f(x, y), [x, y])",
]


def critical_session() -> Session:
    session = Session()
    for line in CRITICAL:
        run(session, line)
    return session


def test_solution_sets_bind_index_and_substitute_with_at() -> None:
    session = critical_session()
    result = run(session, "points")
    assert isinstance(result.value, SolutionSetValue)
    assert result.presentation.text == "{x = 0, y = 0}, {x = 1, y = 1}"
    point = run(session, "points[2]")
    assert isinstance(point.value, SolutionPoint)
    assert point.presentation.text == "{x = 1, y = 1}"
    assert point.presentation.latex == r"\left\{x = 1, y = 1\right\}"
    assert text(session, "At(H, points[2])") == "Matrix([[6, -3], [-3, 6]])"
    assert text(session, "At(H, points[1])") == "Matrix([[0, -3], [-3, 0]])"
    assert text(session, "points[2][1]") == "1"
    assert text(session, "At(x*y + z, points[2], z=5)") == "6"
    assert text(session, "At(x, points[2])") == "1"


def test_named_solution_sets_use_a_colon_label() -> None:
    session = Session()
    result = run(session, "roots = Solve(x^2 == 4, x)")
    assert result.presentation.text == "roots: x = -2, x = 2"
    assert result.presentation.latex == r"roots\colon\ x = -2, \quad x = 2"
    assert text(session, "roots[1]") == "-2"
    assert text(session, "At(x^2 + 1, x=roots[2])") == "5"


def test_statement_sugar_desugars_to_the_same_call() -> None:
    sugar = run(Session(), "Solve 3*x^2 = 3*y, 3*y^2 = 3*x for [real(x), real(y)]")
    call = run(Session(), "Solve(3*x^2 == 3*y, 3*y^2 == 3*x, [real(x), real(y)])")
    assert sugar.value == call.value
    assert sugar.presentation == call.presentation
    assert text(Session(), "Solve(x^2 == 4)") == "x = -2, x = 2"


def test_requirements_carry_through_solution_sets() -> None:
    session = Session()
    result = run(session, "r = Solve(y == Integrate(Exp(-a*t), t, 0, infinity), y)")
    assert result.presentation.text == "r: y = 1/a where a > 0 (diverges for a <= 0)"
    assert text(session, "r[1]") == "1/a where a > 0 (diverges for a <= 0)"
    assert text(session, "At(r[1], a=2)") == "1/2"


@pytest.mark.parametrize(
    ("source", "message"),
    [
        ("Solve(x^2 = 4, x)", "Inside a call, an equation is written with ==."),
        ("Solve(x^2, x)", "An equation argument is written lhs == rhs."),
        ("Solve(x > 1, x)", "An equation argument is written lhs == rhs."),
        (
            "Solve x + y = 1, x - y = 0 for x, y",
            "Several variables are written as a list.",
        ),
        ("Solve(x == 1, [x, 2])", "Expected a variable, a declaration or a list."),
        (
            "Solve(x*Exp(x) == 1, x)",
            "The solution needs functions Lemma cannot write (LambertW).",
        ),
        ("DSolve(y' == y, y)", "DSolve needs the unknown as its last argument."),
        (
            "Solve(Integrate(x^k, x) == 1, k)",
            "This operation does not accept a case split.",
        ),
        ("Solve(x^2 == 1, x) + 1", "A solution set is not a mathematical value."),
        ("At(x, Solve(x == 1, x))", "At expects name=value bindings or one solution."),
    ],
)
def test_malformed_solve_calls_are_located_errors(source: str, message: str) -> None:
    assert error(Session(), source) == message


def test_requirement_on_a_solve_variable_is_rejected() -> None:
    session = Session()
    run(session, "a = Assuming(x^2, positive(x))")
    assert error(session, "Solve a = 4 for x") == (
        "An equation carries a requirement on a solve variable."
    )


def test_dsolve_returns_a_function_and_never_binds_implicitly() -> None:
    session = Session()
    result = run(session, "DSolve y' = y, y(0) = 1 for y(t)")
    assert isinstance(result.value, FunctionValue)
    assert result.presentation.text == "y(t) = Exp(t)"
    assert error(session, "y(0)") == "'y' is not a defined function."
    run(session, "y = DSolve(y' == y, y(0) == 1, y(t))")
    assert text(session, "y(0)") == "1"
    run(session, "z = DSolve(w' == 2*w, w(t))")
    assert text(session, "z(0)") == "C₁"


def test_generated_constants_are_fresh_and_referenceable() -> None:
    session = Session()
    run(session, "C1 = 5")
    assert text(session, "h = DSolve(h' == h, h(t))") == "h(t) = C₂*Exp(t)"
    assert text(session, "At(h(t), C2=1)") == "Exp(t)"
    assert text(session, "At(h(t), C₂=1)") == "Exp(t)"
    assert text(session, "C₁") == "5"


def test_diff_accepts_a_variable_list() -> None:
    session = Session()
    assert text(session, "Diff(x^2*y^3, [x, y])") == text(
        session, "Diff(x^2*y^3, x, y)"
    )


def test_solution_values_survive_snapshots_and_label_in_the_infoview() -> None:
    session = critical_session()
    points = run(session, "points").value
    assert pickle.loads(pickle.dumps(points)) == points
    lines = execute("\n".join([*CRITICAL, "At(H, points[2])"]))["lines"]
    assert lines[1]["label"] == "SOLVE → points"
    assert lines[1]["binding"]["text"] == "{x = 0, y = 0}, {x = 1, y = 1}"
    assert lines[3]["label"] == "SUBSTITUTE"
