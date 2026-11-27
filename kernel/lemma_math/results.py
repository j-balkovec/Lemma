"""Backend-independent values returned to callers; no transport or serialization."""

from dataclasses import dataclass, field
from typing import Literal, TypeAlias

from .ast import Span
from .values import Value


@dataclass(frozen=True, slots=True)
class RelatedSpan:
    """A secondary source range with a short human-readable explanation."""

    label: str
    span: Span


@dataclass(frozen=True, slots=True)
class MathError:
    """An inline diagnostic with one-based coordinates and an ASCII remedy."""

    message: str
    line: int
    column: int
    suggestion: str
    end_line: int | None = None
    end_column: int | None = None
    related: tuple[RelatedSpan, ...] = ()


@dataclass(frozen=True, slots=True)
class TextResult:
    """Plain text, including an empty result for comments and blank lines."""

    text: str
    kind: Literal["text"] = field(default="text", init=False)


@dataclass(frozen=True, slots=True)
class MathResult:
    """Typeset math with a plain-text fallback, without exposing SymPy objects."""

    text: str
    latex: str
    kind: Literal["math"] = field(default="math", init=False)


@dataclass(frozen=True, slots=True)
class ErrorResult:
    """A failed input line; subsequent evaluation may continue in the session."""

    error: MathError
    kind: Literal["error"] = field(default="error", init=False)


Result: TypeAlias = TextResult | MathResult | ErrorResult


@dataclass(frozen=True, slots=True)
class ValueResult:
    """A semantic answer and its derived, immutable presentation snapshot."""

    value: Value
    presentation: MathResult
    kind: Literal["value"] = field(default="value", init=False)


EvaluationResult: TypeAlias = ValueResult | TextResult | ErrorResult
