"""Exact one-based coordinate validation and rank-preserving selection."""

import sympy as sp

from . import diagnostics
from .ast import Call, Expr, Index, Position, Span
from .errors import fail
from .values import ListValue, MathValue, MatrixValue, ScalarValue, VectorValue


def expression_span(node: Expr) -> Span:
    """Use a full expression range, with a conservative programmatic fallback."""
    return node.span or Span(
        node.position, Position(node.position.line, node.position.column + 1)
    )


def exact_index(value: MathValue, length: int, axis: int, span: Span) -> int:
    """Validate a concrete exact coordinate and return its zero-based offset."""
    if not isinstance(value, ScalarValue) or not isinstance(
        value._expression, sp.Integer
    ):
        if isinstance(value, ScalarValue):
            expression = value._expression
            public_symbols = {
                symbol: sp.Symbol(symbol.name) for symbol in expression.atoms(sp.Dummy)
            }
            rendered = sp.sstr(expression.xreplace(public_symbols))
        else:
            rendered = value.kind
        diagnostics.index_type_error(rendered, span)
    index = int(value._expression)
    if not 1 <= index <= length:
        diagnostics.index_range_error(index, axis, length, span)
    return index - 1


def select_index(
    value: MathValue, indices: tuple[MathValue, ...], node: Index
) -> MathValue:
    """Select the requested mathematical value with no flattening or slicing."""
    brackets = Span(
        node.position,
        node.span.end
        if node.span is not None
        else Position(node.position.line, node.position.column + 1),
    )
    if isinstance(value, ScalarValue):
        fail(
            "Cannot index a scalar.",
            node.position,
            "Index a list, vector, or matrix.",
            span=brackets,
        )
    shape = (len(value.items),) if isinstance(value, ListValue) else value.shape
    if isinstance(value, MatrixValue) and len(indices) == 1:
        # M[i] is row i, so M[i][j] agrees with M[i, j] (v0.12).
        row = exact_index(indices[0], shape[0], 1, expression_span(node.indices[0]))
        return VectorValue(value.rows[row])
    if len(indices) != len(shape):
        diagnostics.index_arity_error(shape, len(indices), brackets)
    coordinates = tuple(
        exact_index(index, length, axis + 1, expression_span(node.indices[axis]))
        for axis, (index, length) in enumerate(zip(indices, shape, strict=True))
    )
    if isinstance(value, ListValue):
        return value.items[coordinates[0]]
    if isinstance(value, VectorValue):
        return value.entries[coordinates[0]]
    return value.rows[coordinates[0]][coordinates[1]]


def select_axis(name: str, arguments: tuple[MathValue, ...], node: Call) -> VectorValue:
    """Select one complete matrix row or column, retaining vector rank."""
    if len(arguments) != 2 or not isinstance(arguments[0], MatrixValue):
        diagnostics.invalid_arguments(
            name, f"{node.name}(A, i) with a matrix and a concrete exact integer", node
        )
    value, index = arguments
    assert isinstance(value, MatrixValue)
    axis = 1 if name == "row" else 2
    offset = exact_index(
        index, value.shape[axis - 1], axis, expression_span(node.arguments[1])
    )
    if name == "row":
        return VectorValue(value.rows[offset])
    return VectorValue(tuple(row[offset] for row in value.rows))
