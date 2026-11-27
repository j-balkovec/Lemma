"""Internal control flow for diagnostics, converted to values by Session."""

from typing import NoReturn

from .ast import Position
from .results import MathError


class InputError(Exception):
    """Carry a typed diagnostic through parsing and evaluation internals."""

    def __init__(self, error: MathError) -> None:
        super().__init__(error.message)
        self.error = error


def fail(message: str, position: Position, suggestion: str) -> NoReturn:
    """Stop evaluation at a known source position with an actionable diagnostic."""
    raise InputError(MathError(message, position.line, position.column, suggestion))
