"""End-to-end check of the documented v0.11 calculus program."""

from pathlib import Path

from lemma_math import ErrorResult, Session, ValueResult
from lemma_tooling.execution import execute

EXAMPLE = Path(__file__).resolve().parents[2] / "docs/examples/calculus.lemma"

EXPECTED = {
    4: "f(x, y) = x^3 - 3*x*y + y^3",
    5: "fx = 3*x^2 - 3*y",
    6: "fy = -3*x + 3*y^2",
    8: (
        "{x = 0, y = 0}, {x = 1, y = 1}, "
        "{x = -1/2 - Sqrt(3)*i/2, y = -1/2 + Sqrt(3)*i/2}, "
        "{x = -1/2 + Sqrt(3)*i/2, y = -1/2 - Sqrt(3)*i/2}"
    ),
    9: "{x = 0, y = 0}, {x = 1, y = 1}",
    10: "H = Matrix([[6*x, -3], [-3, 6*y]])",
    11: "H00 = Matrix([[0, -3], [-3, 0]])",
    12: "H11 = Matrix([[6, -3], [-3, 6]])",
    14: "true",
    15: "true",
    17: "λ₁ = -3, λ₂ = 3",
    18: "λ₁ = 3, λ₂ = 9",
    21: "Vector([3*x^2 - 3*y, -3*x + 3*y^2])",
    22: "F(x, y) = Vector([x^2*y, Sin(x*y)])",
    23: "Matrix([[2*x*y, x^2], [y*Cos(x*y), x*Cos(x*y)]])",
    26: "y(t) = Sin(t)/3 + Sin(2*t)/3",
    27: "Sin(t)",
    28: "1",
    31: "g(t) = C₁*Exp(k*t)",
    32: "2*C₁ where k != 0",
    35: "I = 1/a where a > 0 (diverges for a <= 0)",
    36: "1/2",
    37: "1/a where positive(a)",
}


def test_calculus_program_solves_all_five_problems() -> None:
    session = Session()
    actual = {}
    for number, line in enumerate(EXAMPLE.read_text().splitlines(), 1):
        result = session.evaluate(line, number)
        assert not isinstance(result, ErrorResult), (number, result)
        if isinstance(result, ValueResult):
            actual[number] = result.presentation.text
    assert actual == EXPECTED
    divergent = session.evaluate("At(I, a=-1)")
    assert isinstance(divergent, ErrorResult)
    assert divergent.error.message == (
        "Assumption violated: a > 0 (diverges for a <= 0)."
    )


def test_calculus_program_renders_in_the_infoview() -> None:
    lines = {line["line"]: line for line in execute(EXAMPLE.read_text())["lines"]}
    assert all(line["kind"] != "error" for line in lines.values())
    assert lines[26]["label"] == "DSOLVE → y"
    assert lines[26]["latex"].startswith(
        r"y^{\prime\prime}\left(t\right) + 4 y\left(t\right) = \sin{\left(t \right)}"
    )
    assert lines[31]["binding"]["name"] == "g"
    assert lines[10]["label"] == "HESSIAN → H"
    assert lines[8]["label"] == "SOLVE"
    assert lines[17]["label"] == "EIGENVALUES"
    assert r"\text{diverges for}" in lines[35]["latex"]
