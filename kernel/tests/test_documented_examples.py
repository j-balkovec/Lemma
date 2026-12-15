"""End-to-end checks of the maintained example programs in docs/examples."""

from pathlib import Path

import pytest

from lemma_math import ErrorResult, Session, ValueResult
from lemma_tooling.execution import execute

EXAMPLES = Path(__file__).resolve().parents[2] / "docs/examples"
INVERSE = (
    "Matrix([[(3*a - 1)/(5*a - 2), -a/(5*a - 2), 1/(5*a - 2)], "
    "[-a/(5*a - 2), 2*a/(5*a - 2), -2/(5*a - 2)], "
    "[1/(5*a - 2), -2/(5*a - 2), 5/(5*a - 2)]]) where a != 2/5"
)


def results(name: str) -> tuple[Session, dict[int, str]]:
    session = Session()
    values = {}
    for number, line in enumerate((EXAMPLES / name).read_text().splitlines(), 1):
        result = session.evaluate(line, number)
        assert not isinstance(result, ErrorResult), (name, number, result)
        if isinstance(result, ValueResult):
            values[number] = result.presentation.text
    return session, values


def test_linear_algebra_program_reuses_the_solved_singular_value() -> None:
    session, values = results("linear-algebra-symbolic.lemma")
    assert values == {
        2: "A = Matrix([[2, 1, 0], [1, 3, 1], [0, 1, a]])",
        3: "b = Vector([1, 2, 3])",
        6: "5*a - 2",
        7: "a + 5",
        10: "critical: a = 2/5",
        13: f"Ainv = {INVERSE}",
        14: "Matrix([[1, 0, 0], [0, 1, 0], [0, 0, 1]]) where a != 2/5",
        17: "Vector([1/2, 0, 3/2])",
        18: (
            "x = Vector([(a + 2)/(5*a - 2), (3*a - 6)/(5*a - 2), 12/(5*a - 2)])"
            " where a != 2/5"
        ),
        19: "Vector([1, 2, 3]) where a != 2/5",
        23: "Acritical = Matrix([[2, 1, 0], [1, 3, 1], [0, 1, 2/5]])",
        24: "n = Vector([1/5, -2/5, 1])",
        25: "Vector([0, 0, 0])",
        26: "12/5",
        29: "true",
    }
    code = [
        line
        for line in (EXAMPLES / "linear-algebra-symbolic.lemma")
        .read_text()
        .splitlines()
        if line and not line.startswith("#")
    ]
    assert not any("2/5" in line for line in code)
    violation = session.evaluate("At(Ainv, a=critical[1])")
    assert isinstance(violation, ErrorResult)
    assert violation.error.message == "Assumption violated: a != 2/5."


def test_calculus_program_classifies_solved_points_without_retyping() -> None:
    session, values = results("calculus.lemma")
    assert values == {
        12: "f(x, y) = x^3 - 3*x*y + y^3",
        13: "fx = 3*x^2 - 3*y",
        14: "fy = -3*x + 3*y^2",
        15: (
            "points: {x = 0, y = 0}, {x = 1, y = 1}, "
            "{x = -1/2 - Sqrt(3)*i/2, y = -1/2 + Sqrt(3)*i/2}, "
            "{x = -1/2 + Sqrt(3)*i/2, y = -1/2 - Sqrt(3)*i/2}"
        ),
        16: "real_points: {x = 0, y = 0}, {x = 1, y = 1}",
        17: "H = Matrix([[6*x, -3], [-3, 6*y]])",
        18: "saddle = Matrix([[0, -3], [-3, 0]])",
        19: "minimum = Matrix([[6, -3], [-3, 6]])",
        20: "true",
        21: "true",
        22: "λ₁ = -3, λ₂ = 3",
        23: "λ₁ = 3, λ₂ = 9",
        26: "Vector([3*x^2 - 3*y, -3*x + 3*y^2])",
        27: "F(x, y) = Vector([x^2*y, Sin(x*y)])",
        28: "Matrix([[2*x*y, x^2], [y*Cos(x*y), x*Cos(x*y)]])",
        31: "y(t) = Sin(t)/3 + Sin(2*t)/3",
        32: "1",
        35: "g(t) = C₁*Exp(k*t)",
        36: "2*C₁ where k != 0",
        39: "I = 1/a where a > 0 (diverges for a <= 0)",
        40: "1/2",
    }
    code = [
        line
        for line in (EXAMPLES / "calculus.lemma").read_text().splitlines()
        if line and not line.startswith("#")
    ]
    assert not any("x=0" in line or "x=1" in line for line in code)
    divergent = session.evaluate("At(I, a=-1)")
    assert isinstance(divergent, ErrorResult)


def test_owner_programs_run_in_the_infoview() -> None:
    for name in ("linear-algebra-symbolic.lemma", "calculus.lemma"):
        lines = execute((EXAMPLES / name).read_text())["lines"]
        assert all(line["kind"] != "error" for line in lines), name
    calc = {
        line["line"]: line
        for line in execute((EXAMPLES / "calculus.lemma").read_text())["lines"]
    }
    assert calc[15]["label"] == "SOLVE → points"
    assert calc[18]["label"] == "SUBSTITUTE → saddle"
    assert calc[31]["label"] == "DSOLVE → y"
    assert calc[31]["binding"]["kind"] == "function"
    assert calc[17]["label"] == "HESSIAN → H"
    assert calc[22]["label"] == "EIGENVALUES"
    assert calc[31]["latex"].startswith(
        r"y^{\prime\prime}\left(t\right) + 4 y\left(t\right) = \sin{\left(t \right)}"
    )
    assert r"\text{diverges for}" in calc[39]["latex"]


@pytest.mark.parametrize(
    "path", sorted(EXAMPLES.glob("*.lemma")), ids=lambda path: path.name
)
def test_every_documented_example_runs_without_errors(path: Path) -> None:
    session = Session()
    for number, line in enumerate(path.read_text().splitlines(), 1):
        result = session.evaluate(line, number)
        assert not isinstance(result, ErrorResult), (path.name, number, result)
