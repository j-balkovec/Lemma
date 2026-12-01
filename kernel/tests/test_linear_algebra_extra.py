"""Public acceptance tests for additional exact linear algebra operations."""

import pytest

from lemma_math import ErrorResult, MathResult, Session, ValueResult


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("Rank(Matrix([[1,2],[2,4]]))", "1"),
        ("Rank(Matrix([[1,0,0],[0,1,0]]))", "2"),
        ("Rank(Matrix([[0,0]]))", "0"),
    ],
)
def test_rank_is_exact(source: str, expected: str) -> None:
    result = Session().eval_line(source)
    assert isinstance(result, MathResult), result
    assert result.text == expected


@pytest.mark.parametrize("source", ["Rank(1)", "Rank()", "Rank(Matrix([[a,0],[0,a]]))"])
def test_rank_rejects_bad_or_parameter_dependent_inputs(source: str) -> None:
    result = Session().evaluate(source)
    assert isinstance(result, ErrorResult), result
    assert result.error.suggestion


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("NullSpace(Matrix([[1,2],[2,4]]))", "[Vector([-2, 1])]"),
        ("NullSpace(Matrix([[1,0],[0,1]]))", "[]"),
        ("NullSpace(Matrix([[1,0,0],[0,1,0]]))", "[Vector([0, 0, 1])]"),
    ],
)
def test_null_space_is_an_exact_basis(source: str, expected: str) -> None:
    result = Session().eval_line(source)
    assert isinstance(result, MathResult), result
    assert result.text == expected


@pytest.mark.parametrize("source", ["NullSpace(1)", "NullSpace(Matrix([[a,0],[0,a]]))"])
def test_null_space_rejects_bad_or_parameter_dependent_inputs(source: str) -> None:
    result = Session().evaluate(source)
    assert isinstance(result, ErrorResult), result
    assert result.error.suggestion


def test_null_space_retains_an_input_requirement() -> None:
    session = Session()
    result = session.evaluate(
        "NullSpace(Simplify(Matrix([[a]]) @ Inverse(Matrix([[a]]))))"
    )
    assert isinstance(result, ValueResult), result
    assert "a != 0" in result.presentation.text
    violation = session.evaluate(
        "At(NullSpace(Simplify(Matrix([[a]]) @ Inverse(Matrix([[a]])))),a=0)"
    )
    assert isinstance(violation, ErrorResult), violation
    assert "a != 0" in violation.error.message


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("ColumnSpace(Matrix([[1,2],[2,4]]))", "[Vector([1, 2])]"),
        ("ColumnSpace(Matrix([[0,1],[0,2]]))", "[Vector([1, 2])]"),
        ("ColumnSpace(Matrix([[0,0]]))", "[]"),
    ],
)
def test_column_space_uses_independent_original_columns(
    source: str, expected: str
) -> None:
    result = Session().eval_line(source)
    assert isinstance(result, MathResult), result
    assert result.text == expected


@pytest.mark.parametrize("source", ["ColumnSpace(1)", "ColumnSpace(Matrix([[a]]))"])
def test_column_space_rejects_bad_or_parameter_dependent_inputs(source: str) -> None:
    result = Session().evaluate(source)
    assert isinstance(result, ErrorResult), result
    assert result.error.suggestion


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("Eigenvalues(Matrix([[2,0],[0,2]]))", "λ₁ = 2 (multiplicity 2)"),
        (
            "Eigenvalues(Matrix([[1,0],[0,2]]))",
            "λ₁ = 1, λ₂ = 2",
        ),
        (
            "Eigenvalues(Matrix([[0,-1],[1,0]]))",
            "λ₁ = -i, λ₂ = i",
        ),
    ],
)
def test_eigenvalues_include_exact_multiplicities(source: str, expected: str) -> None:
    result = Session().eval_line(source)
    assert isinstance(result, MathResult), result
    assert result.text == expected


@pytest.mark.parametrize(
    "source",
    ["Eigenvalues(1)", "Eigenvalues(Matrix([[a]]))", "Eigenvalues(Matrix([[1,2]]))"],
)
def test_eigenvalues_reject_invalid_or_symbolic_inputs(source: str) -> None:
    result = Session().evaluate(source)
    assert isinstance(result, ErrorResult), result
    assert result.error.suggestion


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (
            "Eigenvectors(Matrix([[1,0],[0,2]]))",
            "[[1, 1, [Vector([1, 0])]], [2, 1, [Vector([0, 1])]]]",
        ),
        ("Eigenvectors(Matrix([[2,1],[0,2]]))", "[[2, 2, [Vector([1, 0])]]]"),
        ("Eigenvectors(Matrix([[3]]))", "[[3, 1, [Vector([1])]]]"),
    ],
)
def test_eigenvectors_include_multiplicity_and_basis(
    source: str, expected: str
) -> None:
    result = Session().eval_line(source)
    assert isinstance(result, MathResult), result
    assert result.text == expected


@pytest.mark.parametrize(
    "source",
    ["Eigenvectors(1)", "Eigenvectors(Matrix([[a]]))", "Eigenvectors(Matrix([[1,2]]))"],
)
def test_eigenvectors_reject_invalid_or_symbolic_inputs(source: str) -> None:
    result = Session().evaluate(source)
    assert isinstance(result, ErrorResult), result
    assert result.error.suggestion


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("Adjugate(Matrix([[1,2],[3,4]]))", "Matrix([[4, -2], [-3, 1]])"),
        ("Adjugate(Matrix([[a,1],[0,2]]))", "Matrix([[2, -1], [0, a]])"),
        ("Adjugate(Matrix([[0]]))", "Matrix([[1]])"),
    ],
)
def test_adjugate_is_exact_even_for_symbolic_or_singular_matrices(
    source: str, expected: str
) -> None:
    result = Session().eval_line(source)
    assert isinstance(result, MathResult), result
    assert result.text == expected


@pytest.mark.parametrize(
    "source", ["Adjugate(1)", "Adjugate(Matrix([[1,2]]))", "Adjugate()"]
)
def test_adjugate_rejects_non_square_or_invalid_inputs(source: str) -> None:
    result = Session().evaluate(source)
    assert isinstance(result, ErrorResult), result
    assert result.error.suggestion


def test_eigenvalues_labels_preserve_indexing_and_latex() -> None:
    session = Session()
    result = session.evaluate("ev=Eigenvalues(Matrix([[2,1],[1,2]]))")
    assert isinstance(result, ValueResult), result
    assert result.presentation.text == "ev = λ₁ = 1, λ₂ = 3"
    assert result.presentation.latex == r"ev = \lambda_{1} = 1,\quad \lambda_{2} = 3"
    repeated = session.evaluate("Eigenvalues(Matrix([[2,0],[0,2]]))")
    assert isinstance(repeated, ValueResult)
    assert repeated.presentation.latex == (r"\lambda_{1} = 2\ (\text{multiplicity } 2)")
    first = session.eval_line("ev[1][1]")
    assert isinstance(first, MathResult)
    assert first.text == "1"
    count = session.eval_line("ev[2][2]")
    assert isinstance(count, MathResult)
    assert count.text == "1"
    ordinary = session.eval_line("[[1,1],[3,1]]")
    assert isinstance(ordinary, MathResult)
    assert ordinary.text == "[[1, 1], [3, 1]]"
