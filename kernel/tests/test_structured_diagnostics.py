"""Exact structured-math messages and original-source diagnostic ranges."""

from collections.abc import Callable
from typing import NoReturn

import pytest

from lemma_math.ast import Binary, BinaryOperator, Call, Expr, Name, Position, Span
from lemma_math.diagnostics import (
    allocation_error,
    call_span,
    index_arity_error,
    index_range_error,
    index_type_error,
    invalid_arguments,
    linsolve_error,
    list_arithmetic_error,
    operand_spans,
    operator_span,
    ragged_matrix_error,
    shape_error,
)
from lemma_math.errors import InputError, fail
from lemma_math.results import MathError, RelatedSpan


def _span(start: int, end: int, line: int = 1) -> Span:
    return Span(Position(line, start), Position(line, end))


def _binary(operator: BinaryOperator = "@") -> Binary:
    left = Name("A", Position(1, 2), _span(1, 4))
    right = Name("B", Position(1, 8), _span(8, 9))
    return Binary(operator, left, right, Position(1, 5), _span(1, 9))


def _call() -> Call:
    binary = _binary()
    return Call(
        "matmul", (binary.left, binary.right), 0, "A,B", Position(2, 3), _span(3, 20, 2)
    )


def _error(action: Callable[[], NoReturn]) -> MathError:
    with pytest.raises(InputError) as caught:
        action()
    return caught.value.error


def _assert_span(error: MathError, span: Span) -> None:
    assert (error.line, error.column) == (span.start.line, span.start.column)
    assert (error.end_line, error.end_column) == (span.end.line, span.end.column)


def test_existing_math_error_and_fail_arguments_remain_compatible() -> None:
    expected = MathError("Old message.", 7, 4, "Old suggestion.")
    assert _error(lambda: fail("Old message.", Position(7, 4), "Old suggestion.")) == (
        expected
    )
    assert expected.end_line is None
    assert expected.end_column is None
    assert expected.related == ()


def test_fail_preserves_multiline_ranges_and_related_spans() -> None:
    span = Span(Position(2, 3), Position(4, 7))
    related = (RelatedSpan("Function body", _span(1, 5, 12)),)
    error = _error(
        lambda: fail("Message.", span.start, "Suggestion.", span=span, related=related)
    )
    _assert_span(error, span)
    assert error.related == related


@pytest.mark.parametrize("operator", ["@", ".*", ".^"])
def test_operator_span_covers_only_exact_operator(operator: BinaryOperator) -> None:
    assert operator_span(_binary(operator)) == _span(5, 5 + len(operator))


def test_call_span_covers_only_callee_name() -> None:
    assert call_span(_call()) == _span(3, 9, 2)


@pytest.mark.parametrize("node", [_binary(), _call()])
def test_operand_spans_are_public_full_source_ranges(node: Binary | Call) -> None:
    assert operand_spans(node) == (
        RelatedSpan("Left operand", _span(1, 4)),
        RelatedSpan("Right operand", _span(8, 9)),
    )


def test_operand_spans_preserve_labels_when_a_source_span_is_missing() -> None:
    node = Binary(
        "+",
        Name("A", Position(1, 1)),
        Name("B", Position(1, 5), _span(5, 6)),
        Position(1, 3),
    )
    assert operand_spans(node) == (RelatedSpan("Right operand", _span(5, 6)),)


@pytest.mark.parametrize("node", [_binary(), _call()])
@pytest.mark.parametrize(
    "action",
    [
        lambda node: invalid_arguments("matmul", "matmul(a,b)", node),
        lambda node: allocation_error(100001, node),
        lambda node: list_arithmetic_error("+", node),
    ],
)
def test_nonshape_errors_label_operands(
    action: Callable[[Expr], NoReturn], node: Binary | Call
) -> None:
    error = _error(lambda: action(node))
    assert error.related == operand_spans(node)


@pytest.mark.parametrize("operation", ["@", "*", "matmul"])
def test_contraction_mismatch_has_exact_text_and_operator_range(operation: str) -> None:
    node = _binary()
    error = _error(lambda: shape_error(operation, (3, 2), (3, 4), node))
    assert error.message == (
        "Cannot multiply shapes (3, 2) and (3, 4): inner dimensions 2 and 3 differ."
    )
    assert error.suggestion == (
        "Matrix multiplication requires left columns to equal right rows. "
        "Use .* for an elementwise product if intended."
    )
    _assert_span(error, _span(5, 6))
    assert error.related == (
        RelatedSpan("Left operand", _span(1, 4)),
        RelatedSpan("Right operand", _span(8, 9)),
    )


def test_call_shape_failure_labels_full_argument_spans() -> None:
    error = _error(lambda: shape_error("matmul", (2, 3), (4,), _call()))
    _assert_span(error, _span(3, 9, 2))
    assert error.related == (
        RelatedSpan("Left operand", _span(1, 4)),
        RelatedSpan("Right operand", _span(8, 9)),
    )


def test_legacy_ast_without_full_spans_still_has_operator_location() -> None:
    node = Binary(
        "+", Name("A", Position(1, 1)), Name("B", Position(1, 5)), Position(1, 3)
    )
    error = _error(lambda: shape_error("+", (2,), (3,), node))
    _assert_span(error, _span(3, 4))
    assert error.related == ()


def test_dot_mismatch_reports_vector_lengths() -> None:
    error = _error(lambda: shape_error("dot", (2,), (3,), _call()))
    assert error.message == "Cannot take dot product of vectors of lengths 2 and 3."
    assert error.suggestion == (
        "Use vectors with equal lengths; dot does not flatten matrices."
    )


@pytest.mark.parametrize("operator", ["+", "-"])
def test_ordinary_addition_requires_equal_shapes_or_scalar(
    operator: BinaryOperator,
) -> None:
    error = _error(lambda: shape_error(operator, (2, 3), (3,), _binary(operator)))
    assert error.message == (
        f"Operator {operator} requires equal shapes or a scalar; got (2, 3) and (3,)."
    )
    assert error.suggestion == (
        f"Use .{operator} for singleton expansion, or Asrow/Ascolumn to choose an orientation."
    )


def test_vector_multiplication_is_ambiguous_even_when_lengths_differ() -> None:
    error = _error(lambda: shape_error("*", (2,), (3,), _binary("*")))
    assert error.message == "Operator * is ambiguous for two vectors."
    assert error.suggestion == (
        "Use Dot(u,v) for a scalar product or u .* v for elementwise multiplication."
    )


@pytest.mark.parametrize("operator", [".+", ".-", ".*", "./", ".^"])
def test_broadcast_rank_mismatch_requires_explicit_orientation(
    operator: BinaryOperator,
) -> None:
    error = _error(lambda: shape_error(operator, (2, 3), (3,), _binary(operator)))
    assert error.message == (
        "Cannot broadcast shapes (2, 3) and (3,): ranks 2 and 1 differ."
    )
    assert error.suggestion == (
        "Use Asrow or Ascolumn explicitly; broadcasting never inserts an axis."
    )
    _assert_span(error, _span(5, 7))


@pytest.mark.parametrize(
    ("left", "right", "axis", "left_length", "right_length"),
    [((2, 3), (4, 5), 1, 2, 4), ((1, 3), (2, 4), 2, 3, 4)],
)
def test_broadcast_axis_mismatch_uses_first_incompatible_axis(
    left: tuple[int, ...],
    right: tuple[int, ...],
    axis: int,
    left_length: int,
    right_length: int,
) -> None:
    error = _error(lambda: shape_error(".*", left, right, _binary(".*")))
    assert error.message == (
        f"Cannot broadcast shapes {left} and {right}: axis {axis} has lengths "
        f"{left_length} and {right_length}."
    )
    assert error.suggestion == "At each axis, lengths must be equal or one must be 1."


@pytest.mark.parametrize("value", ["1.00000000000000", "1/2", "k", "I"])
def test_bad_index_reports_evaluated_value_and_exact_expression_range(
    value: str,
) -> None:
    span = Span(Position(3, 7), Position(4, 2))
    error = _error(lambda: index_type_error(value, span))
    assert error.message == f"Index must be a concrete exact integer; got {value}."
    assert error.suggestion == (
        "Use an integer index, such as 1; approximate and symbolic indices are not accepted."
    )
    _assert_span(error, span)


@pytest.mark.parametrize(
    ("index", "axis", "length", "suggestion"),
    [
        (0, 1, 3, "Indices start at 1; use an integer from 1 to 3."),
        (-2, 2, 4, "Indices start at 1; use an integer from 1 to 4."),
        (5, 2, 4, "Use an integer from 1 to 4 for axis 2."),
        (1, 1, 0, "This axis is empty and has no valid indices."),
        (0, 1, 0, "This axis is empty and has no valid indices."),
    ],
)
def test_index_bounds_have_origin_axis_and_empty_guidance(
    index: int, axis: int, length: int, suggestion: str
) -> None:
    error = _error(lambda: index_range_error(index, axis, length, _span(7, 9)))
    assert error.message == (
        f"Index {index} is out of bounds for axis {axis} of length {length}."
    )
    assert error.suggestion == suggestion
    _assert_span(error, _span(7, 9))


@pytest.mark.parametrize(
    ("shape", "count", "suggestion"),
    [
        ((3,), 2, "Use one index, such as value[1]."),
        (
            (2, 3),
            1,
            "Use A[row, column]; Row(A,i) and Column(A,j) select vectors.",
        ),
    ],
)
def test_index_arity_anchors_brackets(
    shape: tuple[int, ...], count: int, suggestion: str
) -> None:
    error = _error(lambda: index_arity_error(shape, count, _span(2, 9)))
    assert (
        error.message
        == f"Expected {len(shape)} indices for shape {shape}; got {count}."
    )
    assert error.suggestion == suggestion
    _assert_span(error, _span(2, 9))


def test_ragged_matrix_error_anchors_unequal_row() -> None:
    error = _error(lambda: ragged_matrix_error(2, 1, 2, _span(8, 11)))
    assert error.message == "Matrix row 2 has length 1; expected 2."
    assert error.suggestion == "Give every matrix row the same number of entries."
    _assert_span(error, _span(8, 11))


def test_invalid_arguments_show_required_signature_at_callee() -> None:
    error = _error(lambda: invalid_arguments("matmul", "matmul(a,b)", _call()))
    assert error.message == "Invalid arguments for matmul."
    assert error.suggestion == "Use matmul(a,b)."
    _assert_span(error, _span(3, 9, 2))


def test_allocation_limit_uses_canonical_count_and_remedy() -> None:
    error = _error(lambda: allocation_error(100001, _call()))
    assert error.message == "Structured result has 100001 entries; the limit is 100000."
    assert error.suggestion == (
        "Use smaller shapes; this exact-math engine bounds structured allocations."
    )
    _assert_span(error, _span(3, 9, 2))


def test_list_arithmetic_requires_explicit_numeric_construction() -> None:
    error = _error(lambda: list_arithmetic_error("+", _binary("+")))
    assert error.message == "Operation + does not accept a list."
    assert error.suggestion == (
        "Convert scalar lists with Vector(...) or rectangular rows with Matrix(...)."
    )
    _assert_span(error, _span(5, 6))


@pytest.mark.parametrize(
    ("uncertain", "message", "suggestion"),
    [
        (
            False,
            "Linear system has no unique solution.",
            "Use an invertible square matrix; least-squares and parametric solutions "
            "require separate operations.",
        ),
        (
            True,
            "Cannot establish a unique solution: matrix invertibility depends on symbols.",
            "Substitute values or provide a matrix with provably nonzero determinant.",
        ),
    ],
)
def test_linear_solve_distinguishes_singular_and_unknown_invertibility(
    uncertain: bool, message: str, suggestion: str
) -> None:
    error = _error(lambda: linsolve_error(uncertain, _call()))
    assert error.message == message
    assert error.suggestion == suggestion
    _assert_span(error, _span(3, 9, 2))
