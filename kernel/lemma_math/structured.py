"""Shared interfaces for shape-checked structured mathematical operations."""

from collections.abc import Callable
from typing import NoReturn

import sympy as sp

from . import diagnostics
from .ast import Binary, Call, Group, Index, ListLiteral, Span
from .errors import fail
from .structured_arithmetic import MAX_ENTRIES as MAX_ENTRIES
from .structured_arithmetic import (
    check_size,
    checked_scalar,
    entrywise_binary,
    mapped_scalars,
)
from .structured_indexing import expression_span, select_axis, select_index
from .structured_linalg import (
    adjugate,
    column_space,
    contraction,
    determinant,
    eigenvalues,
    eigenvectors,
    inverse,
    linear_solve,
    matrix_power,
    null_space,
    orient,
    rank,
    trace,
)
from .values import (
    CaseSplitValue,
    ListValue,
    MathValue,
    MatrixValue,
    OperandValue,
    ScalarValue,
    VectorValue,
)
from .vocabulary import STRUCTURED_NAMES as STRUCTURED_NAMES


def binary_value(
    operator: str, left: MathValue, right: MathValue, node: Binary
) -> OperandValue:
    """Apply scalar/algebraic/dotted arithmetic after validating operand shapes."""
    if isinstance(left, ListValue) or isinstance(right, ListValue):
        diagnostics.list_arithmetic_error(operator, node)
    if operator == "*" and not (
        isinstance(left, ScalarValue) or isinstance(right, ScalarValue)
    ):
        vectors = isinstance(left, VectorValue) and isinstance(right, VectorValue)
        fail(
            "* multiplies by a scalar only.",
            node.position,
            "Use Dot(u, v) or u .* v for two vectors."
            if vectors
            else "Use @ for the matrix product, or .* for entrywise multiplication.",
            span=diagnostics.operator_span(node),
            related=diagnostics.operand_spans(node),
        )
    if operator == "@":
        return contraction(left, right, node)
    if operator == "^" and isinstance(left, MatrixValue):
        return matrix_power(left, right, node)
    return entrywise_binary(operator, left, right, node)


def structured_call(
    name: str, arguments: tuple[MathValue, ...], node: Call
) -> OperandValue | CaseSplitValue:
    """Apply a named constructor, reduction, selection, or linear-algebra operation."""
    if name in {"vector", "matrix"}:
        return _construct(name, arguments, node)
    if name == "dot":
        if len(arguments) != 2:
            diagnostics.invalid_arguments(
                name, f"{node.name}(a, b) with two numeric structures", node
            )
        if any(isinstance(argument, ListValue) for argument in arguments):
            diagnostics.list_arithmetic_error(name, node)
        return contraction(arguments[0], arguments[1], node, dot=name == "dot")
    if name in {"transpose", "asrow", "ascolumn"}:
        return orient(name, arguments, node)
    if name == "det":
        return determinant(arguments, node)
    if name == "trace":
        return trace(arguments, node)
    if name == "inverse":
        return inverse(arguments, node)
    if name == "rank":
        return rank(arguments, node)
    if name == "nullspace":
        return null_space(arguments, node)
    if name == "columnspace":
        return column_space(arguments, node)
    if name == "eigenvalues":
        return eigenvalues(arguments, node)
    if name == "eigenvectors":
        return eigenvectors(arguments, node)
    if name == "adjugate":
        return adjugate(arguments, node)
    if name in {"row", "column"}:
        return select_axis(name, arguments, node)
    if name == "linsolve":
        return linear_solve(arguments, node)
    if name == "trapz":
        return _trapz(arguments, node)
    if name in {"total", "mean", "length", "shape"}:
        return _reduce(name, arguments, node)
    if name == "conjugate":
        if len(arguments) != 1 or isinstance(arguments[0], ListValue):
            diagnostics.invalid_arguments(
                name, "Conjugate(value) with a scalar, vector, or matrix", node
            )
        value = arguments[0]
        count = (
            1
            if isinstance(value, ScalarValue)
            else len(value.entries)
            if isinstance(value, VectorValue)
            else value.shape[0] * value.shape[1]
        )
        check_size(count, node)
        return map_scalars(
            value, lambda entry: checked_scalar(sp.conjugate(entry._expression), node)
        )
    diagnostics.invalid_arguments(
        name, "a supported structured mathematical function", node
    )


def index_value(
    value: MathValue, indices: tuple[MathValue, ...], node: Index
) -> MathValue:
    """Select exact one-based coordinates, retaining the selected mathematical kind."""
    return select_index(value, indices, node)


def map_scalars(
    value: MathValue, transform: Callable[[ScalarValue], ScalarValue]
) -> MathValue:
    """Map scalar leaves without flattening or changing container kinds/shapes."""
    return mapped_scalars(value, transform)


def _construct(name: str, arguments: tuple[MathValue, ...], node: Call) -> MathValue:
    signature = (
        "Vector([scalar, ...])"
        if name == "vector"
        else "Matrix([[scalar, ...], ...]) with nonempty equal-length rows"
    )
    if len(arguments) != 1:
        diagnostics.invalid_arguments(name, signature, node)
    value = arguments[0]
    if name == "vector" and isinstance(value, VectorValue):
        check_size(len(value.entries), node)
        return value
    if name == "matrix" and isinstance(value, MatrixValue):
        check_size(value.shape[0] * value.shape[1], node)
        return value
    if not isinstance(value, ListValue):
        diagnostics.invalid_arguments(name, signature, node)
    check_size(len(value.items), node)
    if name == "vector":
        entries: list[ScalarValue] = []
        for item in value.items:
            if not isinstance(item, ScalarValue):
                diagnostics.invalid_arguments(name, signature, node)
            entries.append(checked_scalar(item._expression, node))
        return VectorValue(tuple(entries))
    if not value.items:
        _empty_matrix(node)
    rows: list[tuple[ScalarValue, ...]] = []
    width: int | None = None
    for index, item in enumerate(value.items):
        if not isinstance(item, ListValue):
            diagnostics.invalid_arguments(name, signature, node)
        if width is None:
            width = len(item.items)
            if width == 0:
                _empty_matrix(node)
        elif len(item.items) != width:
            diagnostics.ragged_matrix_error(
                index + 1, len(item.items), width, _row_span(node, index)
            )
        if any(not isinstance(entry, ScalarValue) for entry in item.items):
            diagnostics.invalid_arguments(name, signature, node)
    assert width is not None
    check_size(len(value.items) * width, node)
    for item in value.items:
        assert isinstance(item, ListValue)
        entries = []
        for entry in item.items:
            assert isinstance(entry, ScalarValue)
            entries.append(checked_scalar(entry._expression, node))
        rows.append(tuple(entries))
    return MatrixValue(tuple(rows))


def _row_span(node: Call, index: int) -> Span:
    argument = node.arguments[0]
    while isinstance(argument, Group):
        argument = argument.operand
    if isinstance(argument, ListLiteral):
        return expression_span(argument.elements[index])
    return expression_span(argument)


def _empty_matrix(node: Call) -> NoReturn:
    fail(
        "A matrix must have at least one row and one column.",
        node.position,
        "Use a nonempty rectangular list of scalar rows.",
        span=diagnostics.call_span(node),
    )


def _trapz(arguments: tuple[MathValue, ...], node: Call) -> ScalarValue:
    if len(arguments) != 2 or any(
        not isinstance(value, VectorValue) for value in arguments
    ):
        diagnostics.invalid_arguments(
            "trapz", "Trapz(x, y) with two vectors of equal length", node
        )
    x, y = arguments
    assert isinstance(x, VectorValue) and isinstance(y, VectorValue)
    if len(x.entries) != len(y.entries) or not 2 <= len(x.entries) <= 10000:
        fail(
            "Invalid sampled integration shape.",
            node.position,
            "Use two equal-length vectors with 2 to 10000 samples.",
            span=diagnostics.call_span(node),
        )
    points = tuple(entry._expression for entry in x.entries)
    samples = tuple(entry._expression for entry in y.entries)
    if any(not isinstance(value, sp.Rational) for value in (*points, *samples)):
        fail(
            "Sampled integration requires exact rational entries.",
            node.position,
            "Use finite real rational coordinates and values without approximate or symbolic entries.",
            span=diagnostics.call_span(node),
        )
    assert all(isinstance(value, sp.Rational) for value in (*points, *samples))
    size = sum(
        int(value.p).bit_length() + int(value.q).bit_length()
        for value in (*points, *samples)
    )
    if size > 4096:
        fail(
            "Sampled integration input exceeds the rational size limit.",
            node.position,
            "Use fewer samples or smaller exact rational values.",
            span=diagnostics.call_span(node),
        )
    if any(left >= right for left, right in zip(points[:-1], points[1:], strict=True)):
        fail(
            "Sample coordinates must be strictly increasing.",
            node.position,
            "Order the paired samples by distinct, increasing coordinates.",
            span=diagnostics.call_span(node),
        )
    area = sum(
        (right - left) * (first + second) / 2
        for left, right, first, second in zip(
            points[:-1], points[1:], samples[:-1], samples[1:], strict=True
        )
    )
    return checked_scalar(sp.sympify(area), node)


def _reduce(name: str, arguments: tuple[MathValue, ...], node: Call) -> MathValue:
    if len(arguments) != 1:
        diagnostics.invalid_arguments(
            name, f"{node.name}(value) with one argument", node
        )
    value = arguments[0]
    if name == "shape":
        if isinstance(value, ListValue):
            diagnostics.invalid_arguments(
                name, "Shape(value) with a scalar, vector, or matrix", node
            )
        shape = () if isinstance(value, ScalarValue) else value.shape
        return ListValue(tuple(ScalarValue(sp.Integer(axis)) for axis in shape))
    if name == "length":
        if not isinstance(value, (ListValue, VectorValue)):
            diagnostics.invalid_arguments(
                name, "Length(value) with a list or vector", node
            )
        return ScalarValue(
            sp.Integer(
                len(value.items) if isinstance(value, ListValue) else len(value.entries)
            )
        )
    if not isinstance(value, (VectorValue, MatrixValue)):
        diagnostics.invalid_arguments(
            name, f"{node.name}(value) with a vector or matrix", node
        )
    entries = (
        value.entries
        if isinstance(value, VectorValue)
        else tuple(entry for row in value.rows for entry in row)
    )
    if name == "mean" and not entries:
        fail(
            "Cannot take the mean of an empty vector.",
            node.position,
            "Provide at least one entry.",
            span=diagnostics.call_span(node),
        )
    total = sp.Add(*(entry._expression for entry in entries))
    return checked_scalar(total / len(entries) if name == "mean" else total, node)
