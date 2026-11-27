"""Immutable language values with private CAS representations."""

from dataclasses import dataclass, field
from typing import Literal, TypeAlias

import sympy as sp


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
class FunctionValue:
    """A captured scalar function with ordered, locally bound parameters."""

    parameters: tuple[str, ...]
    _body: sp.Expr
    kind: Literal["function"] = field(default="function", init=False)

    @property
    def free_symbols(self) -> frozenset[str]:
        """Names free in the body after excluding local parameters."""
        return frozenset(str(symbol) for symbol in self._body.free_symbols).difference(
            self.parameters
        )


@dataclass(frozen=True, slots=True)
class SolutionValue:
    """Ordered scalar solutions for one explicitly identified variable."""

    variable: str
    solutions: tuple[ScalarValue, ...]
    kind: Literal["solutions"] = field(default="solutions", init=False)


Value: TypeAlias = ScalarValue | FunctionValue | SolutionValue
