"""Conditional structured values retain invertibility requirements."""

from pathlib import Path

import pytest

from lemma_math import ConditionalValue, ErrorResult, Session, ValueResult
from lemma_tooling.execution import execute
from lemma_tooling.snapshot_cache import SnapshotCache


@pytest.fixture
def session() -> Session:
    result = Session()
    for source in (
        "A=Matrix([[2,1,0],[1,3,1],[0,1,a]])",
        "b=Vector([1,2,3])",
    ):
        assert isinstance(result.evaluate(source), ValueResult)
    return result


def test_inverse_and_solve_keep_guard_through_composition(session: Session) -> None:
    for source in ("p=Inverse(A)", "x=LinSolve(A,b)"):
        result = session.evaluate(source)
        assert isinstance(result, ValueResult), result
        assert isinstance(result.value, ConditionalValue)
        assert "a != 2/5" in result.presentation.text
        assert r"\text{where }" in result.presentation.latex
    for source in (
        "Simplify(A @ p)",
        "p+p",
        "2*p",
        "Simplify(x)",
        "Transpose(p)",
        "LinSolve(A,b)+x",
    ):
        result = session.evaluate(source)
        assert isinstance(result, ValueResult), (source, result)
        assert isinstance(result.value, ConditionalValue), source
        assert "a != 2/5" in result.presentation.text
        violation = session.evaluate(f"At({source},a=2/5)")
        assert isinstance(violation, ErrorResult), (source, violation)
        assert "a != 2/5" in violation.error.message
    valid = session.evaluate("At(p,a=2)")
    assert isinstance(valid, ValueResult), valid
    assert not isinstance(valid.value, ConditionalValue)
    direct = session.evaluate("At(Inverse(A),a=2/5)")
    assert isinstance(direct, ErrorResult), direct
    assert "a != 2/5" in direct.error.message
    solved = session.evaluate("At(x,a=2)")
    assert isinstance(solved, ValueResult)
    assert solved.presentation.text == "Vector([1/2, 0, 3/2])"
    identity = session.evaluate("Simplify(A @ p)")
    assert isinstance(identity, ValueResult)
    assert "Matrix([[1, 0, 0], [0, 1, 0], [0, 0, 1]])" in identity.presentation.text


def test_singular_inverse_and_solve_are_errors(session: Session) -> None:
    for source in ("Inverse(At(A,a=2/5))", "LinSolve(At(A,a=2/5),b)"):
        result = session.evaluate(source)
        assert isinstance(result, ErrorResult), (source, result)
        assert (
            "singular" in result.error.message.lower()
            or "no unique" in result.error.message.lower()
        )


def test_inverse_does_not_depend_on_symbolic_pivot() -> None:
    result = Session().evaluate("At(Inverse(Matrix([[a,1],[1,0]])),a=0)")
    assert isinstance(result, ValueResult), result
    assert result.presentation.text == "Matrix([[0, 1], [1, 0]])"


@pytest.mark.parametrize(
    ("source", "condition"),
    [
        ("At(Inverse(Matrix([[1/a]])),a=0)", "a != 0"),
        ("At(Inverse(Matrix([[a/(a-1)]])),a=1)", "a != 1"),
        ("At(LinSolve(Matrix([[1/a]]),Vector([1])),a=0)", "a != 0"),
    ],
)
def test_original_entry_poles_are_not_lost(source: str, condition: str) -> None:
    result = Session().evaluate(source)
    assert isinstance(result, ErrorResult), result
    assert condition in result.error.message


def test_editor_execution_retains_condition_in_cached_results() -> None:
    source = "A=Matrix([[a]])\np=Inverse(A)\nSimplify(A@p)"
    expected = execute(source)
    cache = SnapshotCache()
    assert cache.run("example", source) == expected
    assert cache.run("example", source) == expected
    assert r"\text{where }" in expected["lines"][-1]["latex"]
    assert "a != 0" in expected["lines"][-1]["text"]


def test_indexing_conditional_basis_preserves_the_requirement() -> None:
    session = Session()
    source = (
        "NullSpace(Simplify(Inverse(Matrix([[a,0],[0,1]])) @ Matrix([[a,0],[0,0]])))[1]"
    )
    result = session.evaluate(source)
    assert isinstance(result, ValueResult), result
    assert "Vector([0, 1]) where a != 0" == result.presentation.text
    failure = session.evaluate(f"At({source},a=0)")
    assert isinstance(failure, ErrorResult), failure
    assert "a != 0" in failure.error.message


def test_documented_symbolic_linear_algebra_program_end_to_end() -> None:
    example = (
        Path(__file__).resolve().parents[2]
        / "docs/examples/linear-algebra-symbolic.lemma"
    )
    session = Session()
    values = []
    for line_number, line in enumerate(example.read_text().splitlines(), 1):
        result = session.evaluate(line, line_number)
        assert not isinstance(result, ErrorResult), (line_number, result)
        if isinstance(result, ValueResult):
            values.append(result.presentation.text)
    assert values[2:5] == ["5*a - 2", "a + 5", "a = 2/5"]
    assert values[6] == "Matrix([[1, 0, 0], [0, 1, 0], [0, 0, 1]]) where a != 2/5"
    assert values[7] == "Vector([1/2, 0, 3/2])"
    assert values[9] == "Vector([1, 2, 3]) where a != 2/5"
    assert values[-3:] == ["Vector([0, 0, 0])", "12/5", "true"]
    violation = session.evaluate("At(Ainv,a=2/5)")
    assert isinstance(violation, ErrorResult)
    assert "a != 2/5" in violation.error.message
