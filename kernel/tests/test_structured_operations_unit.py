"""Structured operation contracts through the public backend-independent facade."""

from collections.abc import Callable

import pytest
import sympy as sp

from lemma_math.ast import (
    Binary,
    BinaryOperator,
    Call,
    Index,
    ListLiteral,
    Name,
    Position,
    Span,
)
from lemma_math.errors import InputError
from lemma_math.structured import (
    MAX_ENTRIES,
    binary_value,
    index_value,
    map_scalars,
    structured_call,
)
from lemma_math.values import (
    ListValue,
    MathValue,
    MatrixValue,
    ScalarValue,
    VectorValue,
)


def scalar(value: int | str) -> ScalarValue:
    return ScalarValue(sp.sympify(value))


def vector(*values: int | str) -> VectorValue:
    return VectorValue(tuple(scalar(value) for value in values))


def matrix(*rows: tuple[int | str, ...]) -> MatrixValue:
    return MatrixValue(tuple(tuple(scalar(value) for value in row) for row in rows))


def source_name(name: str, column: int) -> Name:
    return Name(
        name,
        Position(1, column),
        Span(Position(1, column), Position(1, column + len(name))),
    )


def binary(operator: BinaryOperator, left: MathValue, right: MathValue) -> MathValue:
    node = Binary(
        operator, source_name("left", 1), source_name("right", 8), Position(1, 6)
    )
    return binary_value(operator, left, right, node)


def call(name: str, *values: MathValue) -> MathValue:
    node = Call(
        name,
        tuple(source_name("arg", 10 + 5 * i) for i in range(len(values))),
        0,
        "",
        Position(1, 1),
    )
    return structured_call(name, values, node)


def select(value: MathValue, *indices: MathValue) -> MathValue:
    node = Index(
        source_name("value", 1),
        tuple(source_name("i", 7 + 3 * i) for i in range(len(indices))),
        Position(1, 6),
        Span(Position(1, 1), Position(1, 12)),
    )
    return index_value(value, indices, node)


@pytest.mark.parametrize(
    ("name", "value"),
    [("vector", vector()), ("vector", vector(1, 2)), ("matrix", matrix((1, 2)))],
)
def test_constructors_are_idempotent(name: str, value: MathValue) -> None:
    assert call(name, value) is value


def test_explicit_constructors_accept_only_scalar_lists_and_scalar_rows() -> None:
    assert call("vector", ListValue((scalar(1), scalar("x")))) == vector(1, "x")
    assert call("matrix", ListValue((ListValue((scalar(1), scalar(2))),))) == matrix(
        (1, 2)
    )
    invalid: tuple[tuple[str, MathValue], ...] = (
        ("vector", ListValue((ListValue(()),))),
        ("matrix", vector(1)),
        ("matrix", ListValue((vector(1),))),
    )
    for name, value in invalid:
        with pytest.raises(InputError, match=f"Invalid arguments for {name}."):
            call(name, value)


@pytest.mark.parametrize("value", [ListValue(()), ListValue((ListValue(()),))])
def test_empty_matrices_have_an_actionable_error(value: MathValue) -> None:
    with pytest.raises(
        InputError, match="A matrix must have at least one row and one column."
    ):
        call("matrix", value)


def test_ragged_literal_errors_anchor_the_first_unequal_row() -> None:
    row1 = ListLiteral(
        (source_name("a", 10),), Position(1, 9), Span(Position(1, 9), Position(1, 12))
    )
    row2 = ListLiteral(
        (source_name("b", 15), source_name("c", 17)),
        Position(1, 14),
        Span(Position(1, 14), Position(1, 19)),
    )
    argument = ListLiteral(
        (row1, row2), Position(1, 8), Span(Position(1, 8), Position(1, 20))
    )
    node = Call("matrix", (argument,), 0, "", Position(1, 1))
    with pytest.raises(InputError) as failure:
        structured_call(
            "matrix",
            (ListValue((ListValue((scalar(1),)), ListValue((scalar(2), scalar(3))))),),
            node,
        )
    assert failure.value.error.message == "Matrix row 2 has length 2; expected 1."
    assert (failure.value.error.column, failure.value.error.end_column) == (14, 19)


@pytest.mark.parametrize(
    ("operator", "left", "right", "expected"),
    [
        ("+", vector(1, 2), scalar(3), vector(4, 5)),
        ("-", scalar(3), vector(1, 2), vector(2, 1)),
        ("*", matrix((1, 2)), scalar(3), matrix((3, 6))),
        ("/", vector(1, 2), scalar(2), vector("1/2", 1)),
        ("^", scalar(2), scalar(3), scalar(8)),
        (
            ".+",
            matrix((1,), (2,)),
            matrix((10, 20, 30)),
            matrix((11, 21, 31), (12, 22, 32)),
        ),
        (".-", vector(3), vector(1, 2), vector(2, 1)),
        (".*", vector(1, 2), vector(3, 4), vector(3, 8)),
        ("./", matrix((1, 2)), scalar(2), matrix(("1/2", 1))),
        (".^", vector(2, 3), scalar(2), vector(4, 9)),
    ],
)
def test_arithmetic_preserves_exact_values_and_structure(
    operator: BinaryOperator, left: MathValue, right: MathValue, expected: MathValue
) -> None:
    assert binary(operator, left, right) == expected


def test_empty_vector_singleton_broadcast_has_zero_entries() -> None:
    assert binary(".+", vector(), vector(1)) == vector()
    assert binary(".+", vector(1), vector()) == vector()
    assert binary("./", vector(), vector(0)) == vector()


@pytest.mark.parametrize(
    ("operator", "left", "right", "message"),
    [
        (
            "+",
            vector(1),
            vector(1, 2),
            "Operator + requires equal shapes or a scalar; got (1,) and (2,).",
        ),
        (
            ".*",
            matrix((1, 2)),
            vector(1, 2),
            "Cannot broadcast shapes (1, 2) and (2,): ranks 2 and 1 differ.",
        ),
        (
            ".+",
            matrix((1, 2), (3, 4)),
            matrix((1, 2, 3), (4, 5, 6)),
            "Cannot broadcast shapes (2, 2) and (2, 3): axis 2 has lengths 2 and 3.",
        ),
        ("*", vector(1), vector(2), "Operator * is ambiguous for two vectors."),
    ],
)
def test_shape_errors_precede_leaf_arithmetic(
    operator: BinaryOperator, left: MathValue, right: MathValue, message: str
) -> None:
    with pytest.raises(InputError) as failure:
        binary(operator, left, right)
    assert failure.value.error.message == message
    assert failure.value.error.column == 6
    assert [related.label for related in failure.value.error.related] == [
        "Left operand",
        "Right operand",
    ]


@pytest.mark.parametrize("operator", ["+", "-", "*", "/", "^", "@", ".+"])
def test_lists_never_participate_in_arithmetic(operator: BinaryOperator) -> None:
    with pytest.raises(InputError) as failure:
        binary(operator, ListValue((scalar(1),)), scalar(2))
    assert (
        failure.value.error.message == f"Operation {operator} does not accept a list."
    )


@pytest.mark.parametrize(
    ("operator", "left", "right"),
    [
        ("/", scalar(1), vector(2)),
        ("^", vector(1), scalar(2)),
        ("@", scalar(1), vector(1)),
    ],
)
def test_unsupported_numeric_kinds_fail_with_signatures(
    operator: BinaryOperator, left: MathValue, right: MathValue
) -> None:
    with pytest.raises(InputError, match="Invalid arguments"):
        binary(operator, left, right)


@pytest.mark.parametrize("operator", ["*", "@"])
@pytest.mark.parametrize(
    ("left", "right", "expected"),
    [
        (matrix((1, 2), (3, 4)), matrix((2, 0), (0, 3)), matrix((2, 6), (6, 12))),
        (matrix((1, 2), (3, 4)), vector(2, 3), vector(8, 18)),
        (vector(2, 3), matrix((1, 2), (3, 4)), vector(11, 16)),
    ],
)
def test_algebraic_product_rank_table(
    operator: BinaryOperator, left: MathValue, right: MathValue, expected: MathValue
) -> None:
    assert binary(operator, left, right) == expected
    assert call("matmul", left, right) == expected


def test_dot_is_bilinear_and_empty_dot_is_zero() -> None:
    assert call("dot", vector("I"), vector("I")) == scalar(-1)
    assert binary("@", vector("I"), vector("I")) == scalar(-1)
    assert call("dot", vector(), vector()) == scalar(0)
    assert call("dot", call("conjugate", vector("I")), vector("I")) == scalar(1)


def test_contraction_and_dot_mismatches_have_distinct_messages() -> None:
    with pytest.raises(InputError, match="Cannot multiply shapes"):
        binary("@", matrix((1, 2)), vector(1))
    with pytest.raises(
        InputError, match="Cannot take dot product of vectors of lengths 1 and 2."
    ):
        call("dot", vector(1), vector(1, 2))


def test_orientation_and_conjugation_are_explicit() -> None:
    value = vector(1, "I")
    assert call("transpose", value) is value
    assert call("asrow", value) == matrix((1, "I"))
    assert call("ascolumn", value) == matrix((1,), ("I",))
    assert call("transpose", matrix((1, "I"))) == matrix((1,), ("I",))
    assert call("conjugate", matrix((1, "I"))) == matrix((1, "-I"))
    assert call("conjugate", scalar("I")) == scalar("-I")
    for name in ("asrow", "ascolumn"):
        with pytest.raises(InputError, match="Invalid arguments"):
            call(name, vector())


def test_reductions_and_shape_inspection_retain_exact_kinds() -> None:
    assert call("total", vector()) == scalar(0)
    assert call("total", matrix((1, 2), (3, 4))) == scalar(10)
    assert call("mean", vector(1, 2)) == scalar("3/2")
    assert call("length", ListValue((vector(), scalar(1)))) == scalar(2)
    assert call("length", vector()) == scalar(0)
    assert call("shape", scalar(1)) == ListValue(())
    assert call("shape", matrix((1, 2))) == ListValue((scalar(1), scalar(2)))
    with pytest.raises(InputError, match="Cannot take the mean of an empty vector."):
        call("mean", vector())
    invalid: tuple[tuple[str, MathValue], ...] = (
        ("shape", ListValue(())),
        ("length", matrix((1,))),
        ("total", ListValue(())),
        ("mean", scalar(1)),
    )
    for name, value in invalid:
        with pytest.raises(InputError, match="Invalid arguments"):
            call(name, value)


def test_indexing_and_row_column_selection_are_one_based_and_exact() -> None:
    nested = ListValue((vector(7, 8), ListValue(())))
    assert select(nested, scalar(1)) == vector(7, 8)
    assert select(vector(7, 8), scalar("2/2")) == scalar(7)
    assert select(matrix((1, 2), (3, 4)), scalar(2), scalar(1)) == scalar(3)
    assert call("row", matrix((1, 2), (3, 4)), scalar(2)) == vector(3, 4)
    assert call("column", matrix((1, 2), (3, 4)), scalar(1)) == vector(1, 3)


@pytest.mark.parametrize("index", ["1.0", "1/2", "I", "x"])
def test_invalid_index_types_anchor_the_expression(index: str) -> None:
    with pytest.raises(InputError) as failure:
        select(vector(1, 2), scalar(index))
    assert failure.value.error.message.startswith(
        "Index must be a concrete exact integer; got"
    )
    assert (failure.value.error.column, failure.value.error.end_column) == (7, 8)


@pytest.mark.parametrize(
    ("index", "length", "suggestion"),
    [
        (0, 2, "Indices start at 1; use an integer from 1 to 2."),
        (-1, 2, "Indices start at 1; use an integer from 1 to 2."),
        (3, 2, "Use an integer from 1 to 2 for axis 1."),
        (1, 0, "This axis is empty and has no valid indices."),
    ],
)
def test_index_ranges_have_exact_origin_guidance(
    index: int, length: int, suggestion: str
) -> None:
    with pytest.raises(InputError) as failure:
        select(vector(*(1 for _ in range(length))), scalar(index))
    assert failure.value.error.suggestion == suggestion


def test_index_arity_anchors_brackets_and_scalars_cannot_be_indexed() -> None:
    with pytest.raises(InputError) as failure:
        select(matrix((1, 2)), scalar(1))
    assert failure.value.error.message == "Expected 2 indices for shape (1, 2); got 1."
    assert (failure.value.error.column, failure.value.error.end_column) == (6, 12)
    with pytest.raises(InputError, match="Cannot index a scalar."):
        select(scalar(1), scalar(1))


def test_linsolve_preserves_vector_or_matrix_rhs_rank() -> None:
    coefficients = matrix((2, 1), (1, 3))
    assert call("linsolve", coefficients, vector(1, 2)) == vector("1/5", "3/5")
    assert call("linsolve", coefficients, matrix((1, 0), (2, 1))) == matrix(
        ("1/5", "-1/5"), ("3/5", "2/5")
    )


@pytest.mark.parametrize(
    ("coefficients", "message"),
    [
        (matrix((1, 2), (2, 4)), "Linear system has no unique solution."),
        (
            matrix(("x", 0), (0, 1)),
            "Cannot establish a unique solution: matrix invertibility depends on symbols.",
        ),
    ],
)
def test_linsolve_rejects_singular_or_unknown_invertibility(
    coefficients: MatrixValue, message: str
) -> None:
    with pytest.raises(InputError) as failure:
        call("linsolve", coefficients, vector(1, 1))
    assert failure.value.error.message == message


def test_linsolve_rejects_nonsquare_and_mismatched_rhs() -> None:
    invalid: tuple[tuple[MatrixValue, MathValue], ...] = (
        (matrix((1, 2)), vector(1)),
        (matrix((1,)), vector(1, 2)),
        (matrix((1,)), scalar(1)),
    )
    for coefficients, rhs in invalid:
        with pytest.raises(InputError, match="Invalid arguments for linsolve."):
            call("linsolve", coefficients, rhs)


def test_leaf_mapping_preserves_ragged_lists_and_numeric_structure() -> None:
    value = ListValue((scalar("x"), vector("x", 1), matrix(("x",)), ListValue(())))
    result = map_scalars(
        value, lambda entry: ScalarValue(sp.diff(entry._expression, sp.Symbol("x")))
    )
    assert result == ListValue((scalar(1), vector(1, 0), matrix((1,)), ListValue(())))


@pytest.mark.parametrize(
    "operation",
    [
        lambda: binary("/", vector(1), scalar(0)),
        lambda: binary("./", vector(1, 2), vector(1, 0)),
        lambda: binary("^", scalar(0), scalar(-1)),
    ],
)
def test_undefined_arithmetic_is_a_user_facing_error(
    operation: Callable[[], MathValue],
) -> None:
    with pytest.raises(InputError) as failure:
        operation()
    assert failure.value.error.message in {
        "Division by zero.",
        "The expression is undefined.",
    }
    assert [related.label for related in failure.value.error.related] == [
        "Left operand",
        "Right operand",
    ]


def test_shape_validation_precedes_division_by_zero() -> None:
    with pytest.raises(InputError) as failure:
        binary("./", vector(1, 2), vector(0, 0, 0))
    assert failure.value.error.message.startswith("Cannot broadcast shapes")


def test_numeric_constructors_preflight_entry_limits() -> None:
    entry = scalar(1)
    with pytest.raises(InputError, match="Structured result has 100001 entries"):
        call("vector", ListValue((entry,) * (MAX_ENTRIES + 1)))
    row = ListValue((entry,) * 317)
    with pytest.raises(InputError, match="Structured result has 100489 entries"):
        call("matrix", ListValue((row,) * 317))
    limit_vector = VectorValue((entry,) * MAX_ENTRIES)
    assert call("vector", limit_vector) is limit_vector


def test_output_size_is_rejected_before_broadcast_or_product_allocation() -> None:
    column = matrix(*((1,) for _ in range(317)))
    row = matrix(tuple(1 for _ in range(317)))
    assert 317 * 317 > MAX_ENTRIES
    for operator in (".+", "@"):
        with pytest.raises(InputError) as failure:
            binary(operator, column, row)
        assert (
            failure.value.error.message
            == "Structured result has 100489 entries; the limit is 100000."
        )
