"""Immutable language values with private CAS representations."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal, TypeAlias

import sympy as sp

from .ast import Expr


@dataclass(frozen=True, slots=True)
class ScalarValue:
    """A symbolic or numeric scalar; obtain values through Session.evaluate."""

    _expression: sp.Expr
    kind: Literal["scalar"] = field(default="scalar", init=False)

    @property
    def free_symbols(self) -> frozenset[str]:
        """Names remaining free in the evaluated expression."""
        return frozenset(str(symbol) for symbol in self._expression.free_symbols)

    @property
    def is_numeric(self) -> bool:
        """Whether the scalar is a number, including symbolic numeric constants."""
        return self._expression.is_number is True


@dataclass(frozen=True, slots=True)
class ListValue:
    """An ordered generic collection of mathematical values, without numeric shape."""

    items: tuple[MathValue, ...]
    kind: Literal["list"] = field(default="list", init=False)

    @property
    def free_symbols(self) -> frozenset[str]:
        """Free names in all contained values."""
        return frozenset().union(*(item.free_symbols for item in self.items))


@dataclass(frozen=True, slots=True)
class VectorValue:
    """An orientation-free rank-one sequence of scalar entries."""

    entries: tuple[ScalarValue, ...]
    kind: Literal["vector"] = field(default="vector", init=False)

    @property
    def shape(self) -> tuple[int]:
        """The sole vector extent, including zero."""
        return (len(self.entries),)

    @property
    def free_symbols(self) -> frozenset[str]:
        """Free names in the entries."""
        return frozenset().union(*(entry.free_symbols for entry in self.entries))


@dataclass(frozen=True, slots=True)
class MatrixValue:
    """A nonempty rectangular rank-two sequence of scalar rows."""

    rows: tuple[tuple[ScalarValue, ...], ...]
    kind: Literal["matrix"] = field(default="matrix", init=False)

    @property
    def shape(self) -> tuple[int, int]:
        """Row and column extents, in that order."""
        return (len(self.rows), len(self.rows[0]))

    @property
    def free_symbols(self) -> frozenset[str]:
        """Free names in the matrix entries."""
        return frozenset().union(
            *(entry.free_symbols for row in self.rows for entry in row)
        )


MathValue: TypeAlias = ScalarValue | ListValue | VectorValue | MatrixValue


@dataclass(frozen=True, slots=True)
class FunctionTemplate:
    """A structured body and immutable definition-time lexical bindings."""

    expression: Expr
    captures: tuple[tuple[str, MathValue | FunctionValue], ...]
    source: str
    free_symbols: frozenset[str]
    derivatives: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class FunctionValue:
    """A captured scalar function with ordered, locally bound parameters."""

    parameters: tuple[str, ...]
    _body: sp.Expr | FunctionTemplate
    kind: Literal["function"] = field(default="function", init=False)

    @property
    def free_symbols(self) -> frozenset[str]:
        """Names free in the body after excluding local parameters."""
        if isinstance(self._body, FunctionTemplate):
            return self._body.free_symbols
        return frozenset(str(symbol) for symbol in self._body.free_symbols).difference(
            self.parameters
        )


@dataclass(frozen=True, slots=True)
class SolutionValue:
    """Ordered scalar solutions for one explicitly identified variable."""

    variable: str
    solutions: tuple[ScalarValue, ...]
    kind: Literal["solutions"] = field(default="solutions", init=False)


Value: TypeAlias = MathValue | FunctionValue | SolutionValue
