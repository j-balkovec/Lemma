from __future__ import annotations


class LemmaError(Exception):
    """A user-facing error with a source position. Never carries a stack trace to the user."""

    def __init__(self, message: str, line: int, column: int) -> None:
        super().__init__(message)
        self.message = message
        self.line = line
        self.column = column

    def __str__(self) -> str:
        return f"line {self.line}, column {self.column}: {self.message}"
