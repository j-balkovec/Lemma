"""v0.10 symbolic rank and null-space case splits."""

import pytest

from lemma_math import ErrorResult, Session, ValueResult
from lemma_math.values import (
    CaseSplitValue,
    ConditionalValue,
    ListValue,
    ScalarValue,
)
from lemma_tooling.execution import execute

MATRIX = "A=Matrix([[2,1,0],[1,3,1],[0,1,a]])"
# Simplify keeps the inverse's requirement a != 0 on the matrix diag(1, a-1).
CONDITIONAL = "M=Simplify(Inverse(Matrix([[a,0],[0,1]])) @ Matrix([[a,0],[0,a-1]]))"
LIMITATION = "supports a symbolic matrix only when it is square"


@pytest.fixture
def session() -> Session:
    result = Session()
    for source in (MATRIX, "R=Rank(A)", "N=NullSpace(A)"):
        assert isinstance(result.evaluate(source), ValueResult), source
    return result


def value(session: Session, source: str) -> ValueResult:
    result = session.evaluate(source)
    assert isinstance(result, ValueResult), (source, result)
    return result


def text(session: Session, source: str) -> str:
    return value(session, source).presentation.text


def error(session: Session, source: str) -> str:
    result = session.evaluate(source)
    assert isinstance(result, ErrorResult), (source, result)
    assert result.error.suggestion
    return result.error.message


def test_rank_is_a_case_split_at_the_determinant_root(session: Session) -> None:
    result = value(session, "Rank(A)")
    assert isinstance(result.value, CaseSplitValue)
    assert [type(branch.value) for branch in result.value.branches] == [
        ScalarValue,
        ScalarValue,
    ]
    assert result.presentation.text == "3 where a != 2/5; 2 where a == 2/5"
    assert result.presentation.latex == (
        r"\begin{cases} 3 & \text{if } a \neq \frac{2}{5}"
        r" \\ 2 & \text{if } a = \frac{2}{5} \end{cases}"
    )


def test_null_space_is_a_case_split_of_bases(session: Session) -> None:
    result = value(session, "NullSpace(A)")
    assert isinstance(result.value, CaseSplitValue)
    assert all(isinstance(branch.value, ListValue) for branch in result.value.branches)
    assert result.presentation.text == (
        "[] where a != 2/5; [Vector([1/5, -2/5, 1])] where a == 2/5"
    )
    assert r"\begin{cases} \left[\right] & \text{if }" in result.presentation.latex


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("At(R,a=2/5)", "2"),
        ("At(R,a=2)", "3"),
        ("At(N,a=2)", "[]"),
        ("At(N,a=2/5)", "[Vector([1/5, -2/5, 1])]"),
        ("At(R,a=b)", "3 where b != 2/5; 2 where b == 2/5"),
    ],
)
def test_at_selects_a_proven_branch(
    session: Session, source: str, expected: str
) -> None:
    assert text(session, source) == expected


def test_exceptional_basis_is_a_null_vector(session: Session) -> None:
    assert (
        text(session, "Simplify(At(A,a=2/5) @ At(N,a=2/5)[1])") == "Vector([0, 0, 0])"
    )


@pytest.mark.parametrize(
    "consumer",
    [
        "R+1",
        "R*0",
        "-R",
        "N[1]",
        "Simplify(R)",
        "Sin(R)",
        "[R]",
        "Vector([R])",
        "Det(N)",
        "Rank(R)",
        "Length(N)",
        "R == 3",
        "Assuming(R, positive(a))",
    ],
)
def test_every_consumer_except_at_rejects_the_split(
    session: Session, consumer: str
) -> None:
    assert error(session, consumer) == "This operation does not accept a case split."


def test_functions_reject_a_split_argument(session: Session) -> None:
    value(session, "g(t) = t + 1")
    assert error(session, "g(R)") == "This operation does not accept a case split."


def test_conditional_input_requirements_guard_every_branch() -> None:
    session = Session()
    value(session, CONDITIONAL)
    rank = value(session, "S=Rank(M)")
    assert isinstance(rank.value, CaseSplitValue)
    assert rank.presentation.text == (
        "S = 2 where a != 0, a != 1; 1 where a != 0, a == 1"
    )
    assert r"\text{if } a \neq 0, a \neq 1" in rank.presentation.latex
    assert text(session, "NullSpace(M)") == (
        "[] where a != 0, a != 1; [Vector([0, 1])] where a != 0, a == 1"
    )
    assert text(session, "At(S,a=1)") == "1"
    assert text(session, "At(S,a=3)") == "2"
    assert error(session, "At(S,a=0)") == "Assumption violated: a != 0."


def test_unresolved_substitution_retains_every_branch() -> None:
    session = Session()
    value(session, "S=Rank(Matrix([[a,0],[0,1]]))")
    result = value(session, "At(S,a=b)")
    assert isinstance(result.value, CaseSplitValue)
    assert result.presentation.text == "2 where b != 0; 1 where b == 0"


def test_split_does_not_become_conditional_without_a_branch(session: Session) -> None:
    assert not isinstance(value(session, "R").value, ConditionalValue)


def test_scoped_parameter_may_decide_the_split() -> None:
    session = Session()
    assert text(session, "Assuming(Rank(Matrix([[a+1]])), positive(a))") == (
        "1 where positive(a)"
    )


@pytest.mark.parametrize(
    "source",
    [
        "Rank(Matrix([[a,1,0],[0,1,0]]))",  # rectangular
        "Rank(Matrix([[a,b],[0,1]]))",  # multivariate
        "Rank(Matrix([[Sin(a),0],[0,1]]))",  # nonpolynomial
        "Rank(Matrix([[Sqrt(a),0],[0,1]]))",  # nonpolynomial
        "Rank(Matrix([[a,0],[0,a]]))",  # quadratic determinant
        "Rank(Matrix([[1,a],[0,1]]))",  # constant determinant
        "Rank(Matrix([[a,a],[a,a]]))",  # identically zero determinant
        "NullSpace(Matrix([[a,1,0],[0,1,0]]))",
        "NullSpace(Matrix([[a,0],[0,a]]))",
    ],
)
def test_outside_the_certified_subset_is_a_located_limitation(source: str) -> None:
    result = Session().evaluate(source)
    assert isinstance(result, ErrorResult), result
    assert LIMITATION in result.error.message
    assert result.error.column == 1
    assert result.error.suggestion


@pytest.mark.parametrize(
    "source", ["Eigenvalues(A)", "Eigenvectors(A)", "ColumnSpace(A)"]
)
def test_other_symbolic_linear_algebra_still_rejects(
    session: Session, source: str
) -> None:
    assert "without free symbols" in error(session, source)


def test_numeric_rank_and_null_space_are_unchanged() -> None:
    session = Session()
    assert text(session, "Rank(Matrix([[1,2],[2,4]]))") == "1"
    assert text(session, "NullSpace(Matrix([[1,2],[2,4]]))") == "[Vector([-2, 1])]"


def test_editor_execution_renders_the_split() -> None:
    lines = execute(f"{MATRIX}\nN=NullSpace(A)\nAt(N,a=2/5)")["lines"]
    assert lines[1]["text"] == (
        "N = [] where a != 2/5; [Vector([1/5, -2/5, 1])] where a == 2/5"
    )
    assert lines[2]["text"] == "[Vector([1/5, -2/5, 1])]"
