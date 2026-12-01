"""Explicit contraction, orientation, and conservative exact linear solves."""

from collections.abc import Callable
from typing import NoReturn, TypeVar

import sympy as sp
from sympy.matrices.exceptions import MatrixError, NonInvertibleMatrixError

from . import diagnostics
from .ast import Binary, Call
from .errors import fail
from .structured_arithmetic import check_size, checked_scalar
from .values import (
    CaseBranch,
    CaseSplitValue,
    DomainAssumption,
    EigenvaluesValue,
    ListValue,
    MathValue,
    MatrixValue,
    OperandValue,
    ScalarValue,
    VectorValue,
)

ArrayValue = VectorValue | MatrixValue
BranchValue = TypeVar("BranchValue", ScalarValue, ListValue)


def contraction(
    left: MathValue, right: MathValue, node: Binary | Call, *, dot: bool = False
) -> MathValue:
    """Contract explicit numeric axes, checking shape and output size first."""
    name = "dot" if dot else "@"
    if not isinstance(left, (VectorValue, MatrixValue)) or not isinstance(
        right, (VectorValue, MatrixValue)
    ):
        diagnostics.invalid_arguments(
            name,
            "Dot(u, v) with two vectors" if dot else "a @ b with vectors or matrices",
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


def rank(arguments: tuple[MathValue, ...], node: Call) -> ScalarValue | CaseSplitValue:
    """Compute an exact, certified rank, splitting on one affine parameter."""

    def exact(matrix: sp.ImmutableMatrix) -> ScalarValue:
        _, pivots = _certified_rref(matrix, node)
        return ScalarValue(sp.Integer(len(pivots)))

    return _parameter_split(
        arguments, node, lambda order: ScalarValue(sp.Integer(order)), exact
    )


def null_space(
    arguments: tuple[MathValue, ...], node: Call
) -> ListValue | CaseSplitValue:
    """Return a deterministic exact basis, splitting on one affine parameter."""
    return _parameter_split(
        arguments,
        node,
        lambda _: ListValue(()),
        lambda matrix: _null_basis(matrix, node),
    )


def _parameter_split(
    arguments: tuple[MathValue, ...],
    node: Call,
    generic: Callable[[int], BranchValue],
    exact: Callable[[sp.ImmutableMatrix], BranchValue],
) -> BranchValue | CaseSplitValue:
    """Split the certified single-parameter subset of v0.10 at its one root."""
    if len(arguments) != 1 or not isinstance(arguments[0], MatrixValue):
        diagnostics.invalid_arguments(node.name, f"{node.name}(A) with a matrix", node)
    backend = _backend(arguments[0])
    if not backend.free_symbols:
        return exact(_exact_matrix(arguments, node))
    check_size(backend.rows * backend.cols, node)
    symbols = backend.free_symbols
    if backend.rows != backend.cols or len(symbols) != 1:
        _symbolic_limitation(node)
    parameter = next(iter(symbols))
    assert isinstance(parameter, sp.Symbol)
    if not all(_exact_polynomial(entry, parameter) for entry in backend):
        _symbolic_limitation(node)
    try:
        determinant = sp.Poly(sp.expand(sp.cancel(backend.det())), parameter)
    except (sp.PolynomialError, NotImplementedError, ValueError):
        _symbolic_limitation(node)
    leading = sp.simplify(determinant.LC())
    if determinant.degree() != 1 or leading.is_zero is not False:
        _symbolic_limitation(node)
    root = sp.simplify(-determinant.TC() / leading)
    # Scoped parameters may already decide the split; never keep a dead branch.
    condition = sp.Ne(parameter, root)
    if condition is sp.true:
        return generic(backend.rows)
    special = exact(sp.ImmutableMatrix(backend.xreplace({parameter: root})))
    if condition is sp.false:
        return special
    return CaseSplitValue(
        (
            CaseBranch(generic(backend.rows), condition),
            CaseBranch(special, sp.Eq(parameter, root)),
        )
    )


def _exact_polynomial(entry: sp.Expr, parameter: sp.Symbol) -> bool:
    if not entry.is_polynomial(parameter) or entry.has(sp.Float):
        return False
    try:
        coefficients = sp.Poly(entry, parameter).all_coeffs()
    except sp.PolynomialError:
        return False
    return all(
        not coefficient.free_symbols and coefficient.is_algebraic is True
        for coefficient in coefficients
    )


def _symbolic_limitation(node: Call) -> NoReturn:
    fail(
        f"{node.name} supports a symbolic matrix only when it is square, polynomial "
        "in exactly one parameter, and has a determinant affine in that parameter.",
        node.position,
        "Substitute exact values for the parameters with At(...) first.",
        span=diagnostics.call_span(node),
    )


def _null_basis(matrix: sp.ImmutableMatrix, node: Call) -> ListValue:
    reduced, pivots = _certified_rref(matrix, node)
    free = [column for column in range(matrix.cols) if column not in pivots]
    check_size(matrix.cols * len(free), node)
    result = []
    for column in free:
        entries = [sp.Integer(0)] * matrix.cols
        entries[column] = sp.Integer(1)
        for row, pivot in enumerate(pivots):
            entries[pivot] = -reduced[row, column]
        result.append(
            VectorValue(tuple(checked_scalar(entry, node) for entry in entries))
        )
    return ListValue(tuple(result))


def column_space(arguments: tuple[MathValue, ...], node: Call) -> ListValue:
    """Return the original columns selected by certified pivots."""
    matrix = _exact_matrix(arguments, node)
    _, pivots = _certified_rref(matrix, node)
    check_size(matrix.rows * len(pivots), node)
    return ListValue(
        tuple(
            VectorValue(
                tuple(
                    checked_scalar(matrix[row, column], node)
                    for row in range(matrix.rows)
                )
            )
            for column in pivots
        )
    )


def _certified_rref(
    matrix: sp.ImmutableMatrix, node: Call
) -> tuple[sp.ImmutableMatrix, tuple[int, ...]]:
    undecidable = False

    def is_zero(expression: sp.Expr) -> bool | None:
        nonlocal undecidable
        result = sp.simplify(expression).is_zero
        undecidable |= result is None
        return True if result is True else False if result is False else None

    reduced, pivots = matrix.rref(iszerofunc=is_zero)
    if undecidable:
        fail(
            f"{node.name} could not establish the matrix pivots exactly.",
            node.position,
            "Use exact entries with decidable zero tests.",
            span=diagnostics.call_span(node),
        )
    return reduced, pivots


def _exact_matrix(arguments: tuple[MathValue, ...], node: Call) -> sp.ImmutableMatrix:
    if len(arguments) != 1 or not isinstance(arguments[0], MatrixValue):
        diagnostics.invalid_arguments(node.name, f"{node.name}(A) with a matrix", node)
    matrix = arguments[0]
    check_size(matrix.shape[0] * matrix.shape[1], node)
    if any(
        entry._expression.free_symbols
        or entry._expression.is_algebraic is not True
        or entry._expression.has(sp.Float)
        for row in matrix.rows
        for entry in row
    ):
        fail(
            f"{node.name} requires exact algebraic entries without free symbols.",
            node.position,
            "Substitute exact numeric values for all matrix entries.",
            span=diagnostics.call_span(node),
        )
    return _backend(matrix)


def eigenvalues(arguments: tuple[MathValue, ...], node: Call) -> ListValue:
    """Return complete exact eigenvalues with algebraic multiplicities."""
    matrix = _exact_matrix(arguments, node)
    roots = _exact_eigenvalues(matrix, node)
    check_size(2 * len(roots), node)
    return EigenvaluesValue(
        tuple(
            ListValue(
                (checked_scalar(value, node), ScalarValue(sp.Integer(multiplicity)))
            )
            for value, multiplicity in roots
        )
    )


def eigenvectors(arguments: tuple[MathValue, ...], node: Call) -> ListValue:
    """Return complete eigenvalues and certified exact eigenspace bases."""
    matrix = _exact_matrix(arguments, node)
    roots = _exact_eigenvalues(matrix, node)
    check_size(matrix.rows * matrix.rows + 3 * len(roots), node)
    result = []
    for value, multiplicity in roots:
        basis = _null_basis(matrix - value * sp.eye(matrix.rows), node)
        if not basis.items:
            fail(
                "Exact eigenspace could not be established.",
                node.position,
                "Use a matrix with computable exact eigenvectors.",
                span=diagnostics.call_span(node),
            )
        result.append(
            ListValue(
                (
                    checked_scalar(value, node),
                    ScalarValue(sp.Integer(multiplicity)),
                    basis,
                )
            )
        )
    return ListValue(tuple(result))


def _exact_eigenvalues(
    matrix: sp.ImmutableMatrix, node: Call
) -> list[tuple[sp.Expr, int]]:
    if matrix.rows != matrix.cols:
        diagnostics.invalid_arguments(
            node.name, f"{node.name}(A) with a square matrix", node
        )
    try:
        roots = matrix.eigenvals(error_when_incomplete=True)
    except (MatrixError, NotImplementedError, ValueError, sp.PolynomialError):
        fail(
            "Exact eigenvalues could not be established completely.",
            node.position,
            "Use a matrix with computable exact eigenvalues.",
            span=diagnostics.call_span(node),
        )
    if sum(roots.values()) != matrix.rows:
        fail(
            "Exact eigenvalues could not be established completely.",
            node.position,
            "Use a matrix with computable exact eigenvalues.",
            span=diagnostics.call_span(node),
        )
    return sorted(roots.items(), key=lambda item: sp.default_sort_key(item[0]))


def adjugate(arguments: tuple[MathValue, ...], node: Call) -> MatrixValue:
    """Return the classical adjugate without assuming invertibility."""
    if len(arguments) != 1 or not isinstance(arguments[0], MatrixValue):
        diagnostics.invalid_arguments(
            node.name, "Adjugate(A) with a nonempty square matrix", node
        )
    matrix = arguments[0]
    rows, columns = matrix.shape
    if rows != columns:
        diagnostics.invalid_arguments(
            node.name, "Adjugate(A) with a nonempty square matrix", node
        )
    check_size(rows * columns, node)
    return _matrix_result(_backend(matrix).adjugate(), rows, columns, node)


def inverse(arguments: tuple[MathValue, ...], node: Call) -> OperandValue:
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
    if det.is_zero is True:
        fail(
            "Matrix is singular and cannot be inverted.",
            node.position,
            "Use a matrix with a provably nonzero determinant.",
            span=diagnostics.call_span(node),
        )
    try:
        result = backend.adjugate() / det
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
    from .assumptions import guarded

    numerator, _ = sp.fraction(sp.together(det))
    return guarded(
        _matrix_result(result, rows, columns, node),
        (*_denominator_requirements(matrix), DomainAssumption("nonzero", numerator)),
        node,
    )


def linear_solve(arguments: tuple[MathValue, ...], node: Call) -> OperandValue:
    """Solve only square systems with provably nonzero exact determinants."""
    signature = "LinSolve(A, b) with an invertible square matrix and a vector or matrix RHS with matching rows"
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
    if determinant.is_zero is True:
        diagnostics.linsolve_error(False, node)
    try:
        result = (backend.adjugate() * _backend(right)) / determinant
    except (
        NonInvertibleMatrixError,
        ValueError,
        ZeroDivisionError,
        NotImplementedError,
    ):
        diagnostics.linsolve_error(False, node)
    from .assumptions import guarded

    numerator, _ = sp.fraction(sp.together(determinant))
    facts = (
        *_denominator_requirements(coefficients),
        *_denominator_requirements(right),
        DomainAssumption("nonzero", numerator),
    )
    if isinstance(right, VectorValue):
        return guarded(
            VectorValue(tuple(checked_scalar(result[i, 0], node) for i in range(rows))),
            facts,
            node,
        )
    return guarded(
        _matrix_result(result, rows, output_columns, node),
        facts,
        node,
    )


def _denominator_requirements(value: ArrayValue) -> tuple[DomainAssumption, ...]:
    entries = (
        value.entries
        if isinstance(value, VectorValue)
        else tuple(entry for row in value.rows for entry in row)
    )
    return tuple(
        DomainAssumption("nonzero", sp.fraction(sp.together(entry._expression))[1])
        for entry in entries
    )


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


MAX_MATRIX_POWER = 1000


def matrix_power(base: MatrixValue, exponent: MathValue, node: Binary) -> OperandValue:
    """M^n for square M and exact integer n; negative n inverts with its condition."""
    signature = (
        "M^n with a square matrix and an exact integer n, or .^ for entrywise powers"
    )
    rows, columns = base.shape
    if (
        rows != columns
        or not isinstance(exponent, ScalarValue)
        or not isinstance(exponent._expression, sp.Integer)
    ):
        diagnostics.invalid_arguments("^", signature, node)
    assert isinstance(exponent, ScalarValue)
    power = int(exponent._expression)
    if abs(power) > MAX_MATRIX_POWER:
        fail(
            f"Matrix powers are limited to |n| <= {MAX_MATRIX_POWER}.",
            node.position,
            "Use a smaller exponent.",
            span=diagnostics.operator_span(node),
        )
    check_size(rows * columns, node)
    if power == 0:
        return _matrix_result(sp.eye(rows), rows, columns, node)
    if power > 0:
        return _matrix_result(_backend(base) ** power, rows, columns, node)
    from .assumptions import guarded, split

    synthetic = Call("Inverse", (node.left,), 0, "", node.position, node.span)
    payload, facts = split(inverse((base,), synthetic))
    assert isinstance(payload, MatrixValue)
    return guarded(
        _matrix_result(_backend(payload) ** (-power), rows, columns, node),
        facts,
        node,
    )
