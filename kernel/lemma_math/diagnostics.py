"""Shared constructors for the exact structured-math diagnostic contract."""

from typing import NoReturn

from .ast import Binary, Call, Expr, Position, Span
from .errors import fail
from .results import RelatedSpan


def operator_span(node: Binary) -> Span:
    """Range covering the exact binary operator spelling."""
    return Span(
        node.position,
        Position(node.position.line, node.position.column + len(node.operator)),
    )


def call_span(node: Call) -> Span:
    """Range covering the callee name at the current call site."""
    return Span(
        node.position,
        Position(node.position.line, node.position.column + len(node.name)),
    )


def _primary_span(node: Expr) -> Span | None:
    if isinstance(node, Binary):
        return operator_span(node)
    if isinstance(node, Call):
        return call_span(node)
    return node.span


def operand_spans(node: Binary | Call) -> tuple[RelatedSpan, ...]:
    """Label available full operand ranges for a binary expression or call."""
    operands = (
        (node.left, node.right) if isinstance(node, Binary) else node.arguments[:2]
    )
    return tuple(
        RelatedSpan(label, operand.span)
        for label, operand in zip(
            ("Left operand", "Right operand"), operands, strict=False
        )
        if operand.span is not None
    )


def _broadcast_message(
    left: tuple[int, ...], right: tuple[int, ...]
) -> tuple[str, str]:
    if len(left) != len(right):
        return (
            f"Cannot broadcast shapes {left} and {right}: "
            f"ranks {len(left)} and {len(right)} differ.",
            "Use Asrow or Ascolumn explicitly; broadcasting never inserts an axis.",
        )
    for axis, (left_length, right_length) in enumerate(
        zip(left, right, strict=True), start=1
    ):
        if left_length != right_length and left_length != 1 and right_length != 1:
            return (
                f"Cannot broadcast shapes {left} and {right}: axis {axis} "
                f"has lengths {left_length} and {right_length}.",
                "At each axis, lengths must be equal or one must be 1.",
            )
    raise ValueError("A broadcast diagnostic requires incompatible shapes.")


def _shape_message(
    operation: str, left: tuple[int, ...], right: tuple[int, ...]
) -> tuple[str, str]:
    if operation == "dot":
        return (
            f"Cannot take dot product of vectors of lengths {left[0]} and {right[0]}.",
            "Use vectors with equal lengths; dot does not flatten matrices.",
        )
    if operation in ("+", "-"):
        return (
            f"Operator {operation} requires equal shapes or a scalar; "
            f"got {left} and {right}.",
            f"Use .{operation} for singleton expansion, or Asrow/Ascolumn "
            "to choose an orientation.",
        )
    if operation == "*" and len(left) == len(right) == 1:
        return (
            "Operator * is ambiguous for two vectors.",
            "Use Dot(u,v) for a scalar product or u .* v for elementwise multiplication.",
        )
    if operation in (".+", ".-", ".*", "./", ".^"):
        return _broadcast_message(left, right)
    if operation in ("*", "@", "matmul"):
        return (
            f"Cannot multiply shapes {left} and {right}: "
            f"inner dimensions {left[-1]} and {right[0]} differ.",
            "Matrix multiplication requires left columns to equal right rows. "
            "Use .* for an elementwise product if intended.",
        )
    raise ValueError(f"Unsupported shape diagnostic operation: {operation}.")


def shape_error(
    operation: str, left: tuple[int, ...], right: tuple[int, ...], node: Binary | Call
) -> NoReturn:
    """Fail with the canonical contraction, arithmetic, or broadcast message."""
    message, suggestion = _shape_message(operation, left, right)
    fail(
        message,
        node.position,
        suggestion,
        span=_primary_span(node),
        related=operand_spans(node),
    )


def index_type_error(value: str, span: Span) -> NoReturn:
    """Fail for an approximate, symbolic, or otherwise noninteger index."""
    fail(
        f"Index must be a concrete exact integer; got {value}.",
        span.start,
        "Use an integer index, such as 1; approximate and symbolic indices are not accepted.",
        span=span,
    )


def index_range_error(index: int, axis: int, length: int, span: Span) -> NoReturn:
    """Fail with exact origin/range guidance, including empty axes."""
    if length == 0:
        suggestion = "This axis is empty and has no valid indices."
    elif index <= 0:
        suggestion = f"Indices start at 1; use an integer from 1 to {length}."
    else:
        suggestion = f"Use an integer from 1 to {length} for axis {axis}."
    fail(
        f"Index {index} is out of bounds for axis {axis} of length {length}.",
        span.start,
        suggestion,
        span=span,
    )


def index_arity_error(shape: tuple[int, ...], count: int, span: Span) -> NoReturn:
    """Fail when explicit coordinates do not match collection rank."""
    rank = len(shape)
    suggestion = (
        "Use A[row, column]; Row(A,i) and Column(A,j) select vectors."
        if rank == 2
        else "Use one index, such as value[1]."
    )
    fail(
        f"Expected {rank} indices for shape {shape}; got {count}.",
        span.start,
        suggestion,
        span=span,
    )


def ragged_matrix_error(row: int, actual: int, expected: int, span: Span) -> NoReturn:
    """Fail at the first unequal row of a requested dense matrix."""
    fail(
        f"Matrix row {row} has length {actual}; expected {expected}.",
        span.start,
        "Give every matrix row the same number of entries.",
        span=span,
    )


def invalid_arguments(name: str, signature: str, node: Expr) -> NoReturn:
    """Fail with a supported signature for invalid kinds or arities."""
    name = node.name if isinstance(node, Call) else name
    fail(
        f"Invalid arguments for {name}.",
        node.position,
        f"Use {signature}.",
        span=_primary_span(node),
        related=operand_spans(node) if isinstance(node, Binary | Call) else (),
    )


def allocation_error(count: int, node: Expr) -> NoReturn:
    """Fail before allocating an oversized structured result."""
    fail(
        f"Structured result has {count} entries; the limit is 100000.",
        node.position,
        "Use smaller shapes; this exact-math engine bounds structured allocations.",
        span=_primary_span(node),
        related=operand_spans(node) if isinstance(node, Binary | Call) else (),
    )


def list_arithmetic_error(operation: str, node: Expr) -> NoReturn:
    """Fail rather than silently treating a generic list as a numeric array."""
    fail(
        f"Operation {operation} does not accept a list.",
        node.position,
        "Convert scalar lists with Vector(...) or rectangular rows with Matrix(...).",
        span=_primary_span(node),
        related=operand_spans(node) if isinstance(node, Binary | Call) else (),
    )


def linsolve_error(uncertain: bool, node: Expr) -> NoReturn:
    """Fail for singular or conditionally invertible coefficient matrices."""
    if uncertain:
        message = "Cannot establish a unique solution: matrix invertibility depends on symbols."
        suggestion = (
            "Substitute values or provide a matrix with provably nonzero determinant."
        )
    else:
        message = "Linear system has no unique solution."
        suggestion = (
            "Use an invertible square matrix; least-squares and parametric solutions "
            "require separate operations."
        )
    fail(message, node.position, suggestion, span=_primary_span(node))
