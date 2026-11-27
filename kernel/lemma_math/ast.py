"""Immutable syntax values, independent of the computer algebra backend."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, TypeAlias


@dataclass(frozen=True, slots=True)
class Position:
    """One-based source line and Python code-point column."""

    line: int
    column: int


@dataclass(frozen=True, slots=True)
class Number:
    """An exact number in its original ASCII spelling."""

    text: str
    position: Position


@dataclass(frozen=True, slots=True)
class Name:
    """A whole identifier, never implicitly split into letters."""

    name: str
    position: Position


@dataclass(frozen=True, slots=True)
class Group:
    """Explicit parentheses retained to distinguish intentional grouping."""

    operand: Expr
    position: Position


@dataclass(frozen=True, slots=True)
class Negative:
    """Unary minus, with lower precedence than exponentiation."""

    operand: Expr
    position: Position


BinaryOperator: TypeAlias = Literal["+", "-", "*", "/", "^"]


@dataclass(frozen=True, slots=True)
class Binary:
    """An arithmetic operation, including implicit multiplication."""

    operator: BinaryOperator
    left: Expr
    right: Expr
    position: Position


@dataclass(frozen=True, slots=True)
class Call:
    """A named function call, optionally differentiated using primes."""

    name: str
    arguments: tuple[Expr, ...]
    primes: int
    argument_source: str
    position: Position


Expr: TypeAlias = Number | Name | Group | Negative | Binary | Call


@dataclass(frozen=True, slots=True)
class Empty:
    """A blank or comment-only line."""


@dataclass(frozen=True, slots=True)
class Evaluate:
    """An expression requested for display."""

    expression: Expr


@dataclass(frozen=True, slots=True)
class ValueDefinition:
    """A name bound to the current value of an expression."""

    target: Name
    expression: Expr


@dataclass(frozen=True, slots=True)
class FunctionDefinition:
    """A function with distinct local parameters."""

    target: Name
    parameters: tuple[Name, ...]
    body: Expr


@dataclass(frozen=True, slots=True)
class Integral:
    """An indefinite integral with an explicit integration variable."""

    expression: Expr
    variable: Name


@dataclass(frozen=True, slots=True)
class Solve:
    """A single equation and optional target variable."""

    left: Expr
    right: Expr
    variable: Name | None
    position: Position


Statement: TypeAlias = (
    Empty | Evaluate | ValueDefinition | FunctionDefinition | Integral | Solve
)
