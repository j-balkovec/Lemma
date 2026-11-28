"""Immutable language values with private CAS representations."""

from __future__ import annotations

import builtins
from dataclasses import dataclass, field
from typing import Literal, TypeAlias

import sympy as sp
from sympy.core.relational import Relational
from sympy.logic.boolalg import BooleanFunction

from .ast import AssumptionProperty, Expr, Span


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

    def __post_init__(self) -> None:
        if not isinstance(self.items, tuple) or any(
            not isinstance(item, (ScalarValue, ListValue, VectorValue, MatrixValue))
            for item in self.items
        ):
            raise ValueError("List contents must be an immutable tuple of math values.")

    @property
    def free_symbols(self) -> frozenset[str]:
        """Free names in all contained values."""
        return frozenset().union(*(item.free_symbols for item in self.items))


@dataclass(frozen=True, slots=True)
class VectorValue:
    """An orientation-free rank-one sequence of scalar entries."""

    entries: tuple[ScalarValue, ...]
    kind: Literal["vector"] = field(default="vector", init=False)

    def __post_init__(self) -> None:
        if not isinstance(self.entries, tuple) or any(
            not isinstance(entry, ScalarValue) for entry in self.entries
        ):
            raise ValueError("Vector entries must be an immutable tuple of scalars.")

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

    def __post_init__(self) -> None:
        if (
            not isinstance(self.rows, tuple)
            or not self.rows
            or not isinstance(self.rows[0], tuple)
            or not self.rows[0]
            or any(
                not isinstance(row, tuple)
                or len(row) != len(self.rows[0])
                or any(not isinstance(entry, ScalarValue) for entry in row)
                for row in self.rows
            )
        ):
            raise ValueError(
                "Matrix rows must be nonempty immutable scalar tuples of equal length."
            )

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
class BooleanValue:
    """A truth value or unresolved predicate, with a private CAS representation."""

    _expression: sp.Basic
    kind: Literal["boolean"] = field(default="boolean", init=False)

    def __post_init__(self) -> None:
        if (
            self._expression is not sp.true
            and self._expression is not sp.false
            and not isinstance(self._expression, (Relational, BooleanFunction))
        ):
            raise ValueError(
                "A Boolean value requires a truth literal or symbolic predicate."
            )

    @property
    def truth(self) -> bool | None:
        """Known truth, or None when the stored predicate remains unresolved."""
        if self._expression is sp.true:
            return True
        if self._expression is sp.false:
            return False
        return None

    @property
    def free_symbols(self) -> frozenset[str]:
        """Names remaining in the unresolved predicate."""
        return frozenset(str(symbol) for symbol in self._expression.free_symbols)


ArgumentValue: TypeAlias = MathValue | BooleanValue


@dataclass(frozen=True, slots=True)
class DomainAssumption:
    """An explicit immutable domain requirement with a private scalar subject."""

    property: AssumptionProperty
    _expression: sp.Expr

    @builtins.property
    def text(self) -> str:
        """Stable display spelling for the retained requirement."""
        return f"{self.property}({sp.sstr(self._expression)})"

    @builtins.property
    def free_symbols(self) -> frozenset[str]:
        """Free names needed to establish the requirement."""
        return frozenset(str(symbol) for symbol in self._expression.free_symbols)


@dataclass(frozen=True, slots=True)
class ConditionalValue:
    """A scalar or predicate whose explicit requirements remain unresolved."""

    value: ScalarValue | BooleanValue
    assumptions: tuple[DomainAssumption, ...]
    kind: Literal["conditional"] = field(default="conditional", init=False)

    def __post_init__(self) -> None:
        if (
            not isinstance(self.value, (ScalarValue, BooleanValue))
            or not isinstance(self.assumptions, tuple)
            or not self.assumptions
            or any(not isinstance(fact, DomainAssumption) for fact in self.assumptions)
        ):
            raise ValueError(
                "Conditional values require a scalar or predicate and immutable nonempty domain facts."
            )

    @property
    def free_symbols(self) -> frozenset[str]:
        """Free names in the payload and all retained requirements."""
        return self.value.free_symbols.union(
            *(fact.free_symbols for fact in self.assumptions)
        )


OperandValue: TypeAlias = ArgumentValue | ConditionalValue


@dataclass(frozen=True, slots=True)
class FunctionTemplate:
    """A structured body and immutable definition-time lexical bindings."""

    expression: Expr
    captures: tuple[tuple[str, BindingValue], ...]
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
        """Free scalar names, or conservative possible names for structured bodies."""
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


@dataclass(frozen=True, slots=True)
class PlotValue:
    """Captured scalar curves and exact bounds, independent of any renderer."""

    variable: str
    _curves: tuple[ScalarValue, ...]
    _lower: ScalarValue
    _upper: ScalarValue
    span: Span
    curve_spans: tuple[Span, ...]
    source: str
    document_id: str | None = None
    revision: str | None = None
    assumptions: tuple[DomainAssumption, ...] = ()
    kind: Literal["plot"] = field(default="plot", init=False)

    def __post_init__(self) -> None:
        if (
            not isinstance(self._curves, tuple)
            or not self._curves
            or any(not isinstance(curve, ScalarValue) for curve in self._curves)
            or not isinstance(self.curve_spans, tuple)
            or any(not isinstance(span, Span) for span in self.curve_spans)
            or not isinstance(self.assumptions, tuple)
            or any(not isinstance(fact, DomainAssumption) for fact in self.assumptions)
        ):
            raise ValueError("Plot curves and source spans must be immutable tuples.")

    @property
    def curve_count(self) -> int:
        """Number of captured scalar curves."""
        return len(self._curves)

    @property
    def domain(self) -> tuple[str, str]:
        """Exact display spellings of the finite real domain endpoints."""
        return sp.sstr(self._lower._expression), sp.sstr(self._upper._expression)

    @property
    def free_symbols(self) -> frozenset[str]:
        """Captured plots have no free parameters; the plot variable is local."""
        return frozenset()


Value: TypeAlias = (
    MathValue
    | BooleanValue
    | ConditionalValue
    | FunctionValue
    | SolutionValue
    | PlotValue
)
BindingValue: TypeAlias = (
    MathValue | BooleanValue | ConditionalValue | FunctionValue | PlotValue
)
