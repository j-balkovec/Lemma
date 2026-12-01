"""Explicit contraction, orientation, and conservative exact linear solves."""

import sympy as sp
from sympy.matrices.exceptions import NonInvertibleMatrixError

from . import diagnostics
from .ast import Binary, Call
from .errors import fail
from .structured_arithmetic import check_size, checked_scalar
from .values import MathValue, MatrixValue, ScalarValue, VectorValue

ArrayValue = VectorValue | MatrixValue


def contraction(
    left: MathValue, right: MathValue, node: Binary | Call, *, dot: bool = False
) -> MathValue:
    """Contract explicit numeric axes, checking shape and output size first."""
    name = "dot" if dot else "matmul"
    if not isinstance(left, (VectorValue, MatrixValue)) or not isinstance(
        right, (VectorValue, MatrixValue)
    ):
        diagnostics.invalid_arguments(
            name,
            f"{node.name if isinstance(node, Call) else 'Matmul'}(a, b) with {'two vectors' if dot else 'vectors or matrices'}",
            node,
        )
    if dot and not (isinstance(left, VectorValue) and isinstance(right, VectorValue)):
        diagnostics.invalid_arguments("dot", "Dot(u, v) with two vectors", node)
    if (
        isinstance(node, Binary)
        and node.operator == "*"
        and isinstance(left, VectorValue)
        and isinstance(right, VectorValue)
    ):
        diagnostics.shape_error("*", left.shape, right.shape, node)
    if left.shape[-1] != right.shape[0]:
        diagnostics.shape_error("dot" if dot else "@", left.shape, right.shape, node)
    if isinstance(left, VectorValue) and isinstance(right, VectorValue):
        return checked_scalar(
            sp.Add(
                *(
                    a._expression * b._expression
                    for a, b in zip(left.entries, right.entries, strict=True)
                )
            ),
            node,
        )
    rows = left.shape[0] if isinstance(left, MatrixValue) else 1
    columns = right.shape[1] if isinstance(right, MatrixValue) else 1
    check_size(rows * columns, node)
    result = _backend(left, as_row=isinstance(left, VectorValue)) * _backend(right)
    if isinstance(left, VectorValue):
        return VectorValue(
            tuple(checked_scalar(result[0, j], node) for j in range(columns))
        )
    if isinstance(right, VectorValue):
        return VectorValue(
            tuple(checked_scalar(result[i, 0], node) for i in range(rows))
        )
    return _matrix_result(result, rows, columns, node)


def orient(name: str, arguments: tuple[MathValue, ...], node: Call) -> MathValue:
    """Transpose without conjugation, or explicitly orient a nonempty vector."""
    if len(arguments) != 1:
        diagnostics.invalid_arguments(
            name, f"{node.name}(value) with one numeric structure", node
        )
    value = arguments[0]
    if name == "transpose":
        if isinstance(value, VectorValue):
            check_size(len(value.entries), node)
            return value
        if isinstance(value, MatrixValue):
            rows, columns = value.shape
            check_size(rows * columns, node)
            return MatrixValue(
                tuple(
                    tuple(value.rows[i][j] for i in range(rows)) for j in range(columns)
                )
            )
        diagnostics.invalid_arguments(
            name, "Transpose(v) or Transpose(A) with a vector or matrix", node
        )
    if not isinstance(value, VectorValue) or not value.entries:
        diagnostics.invalid_arguments(
            name, f"{node.name}(v) with a nonempty vector", node
        )
    check_size(len(value.entries), node)
    if name == "asrow":
        return MatrixValue((value.entries,))
    return MatrixValue(tuple((entry,) for entry in value.entries))


def determinant(arguments: tuple[MathValue, ...], node: Call) -> ScalarValue:
    """Return the exact determinant of a nonempty square matrix."""
    if len(arguments) != 1 or not isinstance(arguments[0], MatrixValue):
        diagnostics.invalid_arguments(
            "Det", "Det(A) with a nonempty square matrix", node
        )
    matrix = arguments[0]
    rows, columns = matrix.shape
    if rows != columns:
        diagnostics.invalid_arguments(
            "Det", "Det(A) with a nonempty square matrix", node
        )
    check_size(rows * columns, node)
    return checked_scalar(_backend(matrix).det(), node)


def trace(arguments: tuple[MathValue, ...], node: Call) -> ScalarValue:
    """Return the exact trace of a nonempty square matrix."""
    if len(arguments) != 1 or not isinstance(arguments[0], MatrixValue):
        diagnostics.invalid_arguments(
            "Trace", "Trace(A) with a nonempty square matrix", node
        )
    matrix = arguments[0]
    rows, columns = matrix.shape
    if rows != columns:
        diagnostics.invalid_arguments(
            "Trace", "Trace(A) with a nonempty square matrix", node
        )
    check_size(rows * columns, node)
    return checked_scalar(
        sp.Add(*(matrix.rows[i][i]._expression for i in range(rows))), node
    )


def inverse(arguments: tuple[MathValue, ...], node: Call) -> MatrixValue:
    """Invert a square matrix only when invertibility is provable."""
    if len(arguments) != 1 or not isinstance(arguments[0], MatrixValue):
        diagnostics.invalid_arguments(
            "Inverse", "Inverse(A) with a nonempty square matrix", node
        )
    matrix = arguments[0]
    rows, columns = matrix.shape
    if rows != columns:
        diagnostics.invalid_arguments(
            "Inverse", "Inverse(A) with a nonempty square matrix", node
        )
    check_size(rows * columns, node)
    backend = _backend(matrix)
    det = checked_scalar(sp.simplify(backend.det()), node)._expression
    if det.is_zero is not False:
        message = (
            "Cannot establish matrix invertibility: determinant depends on symbols."
            if det.is_zero is None
            else "Matrix is singular and cannot be inverted."
        )
        fail(
            message,
            node.position,
            "Use a matrix with a provably nonzero determinant.",
            span=diagnostics.call_span(node),
        )
    try:
        result = backend.LUsolve(sp.eye(rows))
    except (
        NonInvertibleMatrixError,
        ValueError,
        ZeroDivisionError,
        NotImplementedError,
    ):
        fail(
            "Matrix inversion failed.",
            node.position,
            "Use a matrix with a provably nonzero determinant.",
            span=diagnostics.call_span(node),
        )
    residual = backend * result - sp.eye(rows)
    if any(sp.simplify(value) != 0 for value in residual):
        fail(
            "Matrix inverse could not be verified.",
            node.position,
            "Use a matrix whose inverse can be established exactly.",
            span=diagnostics.call_span(node),
        )
    return _matrix_result(result, rows, columns, node)


def linear_solve(arguments: tuple[MathValue, ...], node: Call) -> MathValue:
    """Solve only square systems with provably nonzero exact determinants."""
    signature = "Linsolve(A, b) with an invertible square matrix and a vector or matrix RHS with matching rows"
    if len(arguments) != 2:
        diagnostics.invalid_arguments("linsolve", signature, node)
    coefficients, right = arguments
    if not isinstance(coefficients, MatrixValue) or not isinstance(
        right, (VectorValue, MatrixValue)
    ):
        diagnostics.invalid_arguments("linsolve", signature, node)
    rows, columns = coefficients.shape
    if rows != columns or right.shape[0] != rows:
        diagnostics.invalid_arguments("linsolve", signature, node)
    output_columns = right.shape[1] if isinstance(right, MatrixValue) else 1
    check_size(rows * output_columns, node)
    backend = _backend(coefficients)
    determinant = checked_scalar(sp.simplify(backend.det()), node)._expression
    if determinant.is_zero is not False:
        diagnostics.linsolve_error(determinant.is_zero is None, node)
    try:
        result = backend.LUsolve(_backend(right))
    except (
        NonInvertibleMatrixError,
        ValueError,
        ZeroDivisionError,
        NotImplementedError,
    ):
        diagnostics.linsolve_error(False, node)
    if isinstance(right, VectorValue):
        return VectorValue(
            tuple(checked_scalar(result[i, 0], node) for i in range(rows))
        )
    return _matrix_result(result, rows, output_columns, node)


def _backend(value: ArrayValue, *, as_row: bool = False) -> sp.ImmutableMatrix:
    if isinstance(value, MatrixValue):
        return sp.ImmutableMatrix(
            [[entry._expression for entry in row] for row in value.rows]
        )
    expressions = [entry._expression for entry in value.entries]
    return (
        sp.ImmutableMatrix(1, len(expressions), expressions)
        if as_row
        else sp.ImmutableMatrix(len(expressions), 1, expressions)
    )


def _matrix_result(
    result: sp.ImmutableMatrix, rows: int, columns: int, node: Binary | Call
) -> MatrixValue:
    return MatrixValue(
        tuple(
            tuple(checked_scalar(result[i, j], node) for j in range(columns))
            for i in range(rows)
        )
    )
