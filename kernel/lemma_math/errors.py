"""Internal control flow for diagnostics, converted to values by Session."""

from typing import NoReturn

from .ast import Position, Span
from .results import MathError, RelatedSpan


class InputError(Exception):
    """Carry a typed diagnostic through parsing and evaluation internals."""

    def __init__(self, error: MathError) -> None:
        super().__init__(error.message)
        self.error = error


def fail(
    message: str,
    position: Position,
    suggestion: str,
    *,
    span: Span | None = None,
    related: tuple[RelatedSpan, ...] = (),
) -> NoReturn:
    """Stop evaluation at a known source position with an actionable diagnostic."""
    start = span.start if span is not None else position
    raise InputError(
        MathError(
            message,
            start.line,
            start.column,
            suggestion,
            span.end.line if span else None,
            span.end.column if span else None,
            related,
        )
    )
