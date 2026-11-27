"""Exact scalar leaves and explicitly shaped entrywise arithmetic."""

from collections.abc import Callable
from math import prod

import sympy as sp

from . import diagnostics
from .ast import Binary, Call, Expr, Span
from .errors import fail
from .values import ListValue, MathValue, MatrixValue, ScalarValue, VectorValue

MAX_ENTRIES = 100000
NumericValue = ScalarValue | VectorValue | MatrixValue


def numeric_shape(value: NumericValue) -> tuple[int, ...]:
    """Return explicit numeric extents without adding vector orientation."""
    return () if isinstance(value, ScalarValue) else value.shape


def check_size(count: int, node: Expr) -> None:
    """Reject a result's allocation before constructing any of its entries."""
    if count > MAX_ENTRIES:
        diagnostics.allocation_error(count, node)


def operation_span(node: Expr) -> Span | None:
    """Choose the exact operator or callee for runtime arithmetic failures."""
    if isinstance(node, Binary):
        return diagnostics.operator_span(node)
    if isinstance(node, Call):
        return diagnostics.call_span(node)
    return node.span


def checked_scalar(expression: sp.Expr, node: Expr) -> ScalarValue:
    """Keep undefined backend expressions out of successful mathematical results."""
    if expression.has(sp.nan, sp.zoo):
        fail(
            "The expression is undefined.",
            node.position,
            "Check the function domain and remove undefined arithmetic.",
            span=operation_span(node),
            related=diagnostics.operand_spans(node)
            if isinstance(node, (Binary, Call))
            else (),
        )
    return ScalarValue(expression)


def scalar_binary(
    operator: str, left: ScalarValue, right: ScalarValue, node: Binary
) -> ScalarValue:
    """Evaluate one exact scalar operation and retain scalar-domain errors."""
    a, b = left._expression, right._expression
    if operator == "/" and b == 0:
        fail(
            "Division by zero.",
            node.position,
            "Use a nonzero denominator; division by zero is undefined.",
            span=diagnostics.operator_span(node),
            related=diagnostics.operand_spans(node),
        )
    match operator:
        case "+":
            result = a + b
        case "-":
            result = a - b
        case "*":
            result = a * b
        case "/":
            result = a / b
        case "^":
            result = a**b
        case _:
            raise AssertionError(f"Unsupported scalar operator: {operator}")
    return checked_scalar(result, node)


def mapped_scalars(
    value: MathValue, transform: Callable[[ScalarValue], ScalarValue]
) -> MathValue:
    """Apply a scalar transform recursively without changing any container kind."""
    if isinstance(value, ScalarValue):
        result = transform(value)
        if not isinstance(result, ScalarValue):
            raise ValueError("A scalar leaf transform must return a ScalarValue.")
        return result
    if isinstance(value, ListValue):
        return ListValue(tuple(mapped_scalars(item, transform) for item in value.items))
    if isinstance(value, VectorValue):
        return VectorValue(
            tuple(_map_entry(entry, transform) for entry in value.entries)
        )
    return MatrixValue(
        tuple(
            tuple(_map_entry(entry, transform) for entry in row) for row in value.rows
        )
    )


def _map_entry(
    entry: ScalarValue, transform: Callable[[ScalarValue], ScalarValue]
) -> ScalarValue:
    result = transform(entry)
    if not isinstance(result, ScalarValue):
        raise ValueError("A scalar leaf transform must return a ScalarValue.")
    return result


def entrywise_binary(
    operator: str, left: NumericValue, right: NumericValue, node: Binary
) -> MathValue:
    """Validate all axes and the size budget before evaluating scalar entries."""
    left_shape, right_shape = numeric_shape(left), numeric_shape(right)
    dotted = operator.startswith(".")
    scalar_op = operator[1:] if dotted else operator
    if not dotted:
        _check_ordinary_kinds(operator, left, right, node)
    shape = _entrywise_shape(operator, left_shape, right_shape, node)
    check_size(prod(shape), node)
    if not shape:
        assert isinstance(left, ScalarValue) and isinstance(right, ScalarValue)
        return scalar_binary(scalar_op, left, right, node)
    if operator == "/" and isinstance(right, ScalarValue) and right._expression == 0:
        scalar_binary("/", ScalarValue(sp.S.One), right, node)
    if len(shape) == 1:
        return VectorValue(
            tuple(
                scalar_binary(scalar_op, _entry(left, i), _entry(right, i), node)
                for i in range(shape[0])
            )
        )
    return MatrixValue(
        tuple(
            tuple(
                scalar_binary(scalar_op, _entry(left, i, j), _entry(right, i, j), node)
                for j in range(shape[1])
            )
            for i in range(shape[0])
        )
    )


def _check_ordinary_kinds(
    operator: str, left: NumericValue, right: NumericValue, node: Binary
) -> None:
    if operator == "/" and not isinstance(right, ScalarValue):
        diagnostics.invalid_arguments(
            "/", "value / scalar, or ./ for elementwise division", node
        )
    if operator == "^" and not (
        isinstance(left, ScalarValue) and isinstance(right, ScalarValue)
    ):
        diagnostics.invalid_arguments(
            "^", "scalar ^ scalar, or .^ for elementwise powers", node
        )


def _entrywise_shape(
    operator: str, left: tuple[int, ...], right: tuple[int, ...], node: Binary
) -> tuple[int, ...]:
    if not left:
        return right
    if not right:
        return left
    if not operator.startswith("."):
        if left != right:
            diagnostics.shape_error(operator, left, right, node)
        return left
    if len(left) != len(right):
        diagnostics.shape_error(operator, left, right, node)
    result = []
    for a, b in zip(left, right, strict=True):
        if a == b:
            result.append(a)
        elif a == 1:
            result.append(b)
        elif b == 1:
            result.append(a)
        else:
            diagnostics.shape_error(operator, left, right, node)
    return tuple(result)


def _entry(value: NumericValue, row: int, column: int = 0) -> ScalarValue:
    if isinstance(value, ScalarValue):
        return value
    if isinstance(value, VectorValue):
        return value.entries[0 if len(value.entries) == 1 else row]
    rows, columns = value.shape
    return value.rows[0 if rows == 1 else row][0 if columns == 1 else column]
