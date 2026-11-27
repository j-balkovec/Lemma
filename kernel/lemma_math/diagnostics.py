"""Shared constructors for the exact structured-math diagnostic contract."""

from typing import NoReturn

from .ast import Binary, Call, Expr, Span


def operator_span(node: Binary) -> Span:
    """Range covering the exact binary operator spelling."""
    raise NotImplementedError


def call_span(node: Call) -> Span:
    """Range covering the callee name at the current call site."""
    raise NotImplementedError


def shape_error(
    operation: str, left: tuple[int, ...], right: tuple[int, ...], node: Binary | Call
) -> NoReturn:
    """Fail with the canonical contraction, arithmetic, or broadcast message."""
    raise NotImplementedError


def index_type_error(value: str, span: Span) -> NoReturn:
    """Fail for an approximate, symbolic, or otherwise noninteger index."""
    raise NotImplementedError


def index_range_error(index: int, axis: int, length: int, span: Span) -> NoReturn:
    """Fail with exact origin/range guidance, including empty axes."""
    raise NotImplementedError


def index_arity_error(shape: tuple[int, ...], count: int, span: Span) -> NoReturn:
    """Fail when explicit coordinates do not match collection rank."""
    raise NotImplementedError


def ragged_matrix_error(row: int, actual: int, expected: int, span: Span) -> NoReturn:
    """Fail at the first unequal row of a requested dense matrix."""
    raise NotImplementedError


def invalid_arguments(name: str, signature: str, node: Expr) -> NoReturn:
    """Fail with a supported signature for invalid kinds or arities."""
    raise NotImplementedError


def allocation_error(count: int, node: Expr) -> NoReturn:
    """Fail before allocating an oversized structured result."""
    raise NotImplementedError


def list_arithmetic_error(operation: str, node: Expr) -> NoReturn:
    """Fail rather than silently treating a generic list as a numeric array."""
    raise NotImplementedError


def linsolve_error(uncertain: bool, node: Expr) -> NoReturn:
    """Fail for singular or conditionally invertible coefficient matrices."""
    raise NotImplementedError
