"""Immutable language values with private CAS representations."""

from __future__ import annotations

import builtins
from dataclasses import dataclass, field
from typing import Literal, TypeAlias

import sympy as sp
from sympy.core.relational import Relational
from sympy.logic.boolalg import BooleanFunction

from .ast import AssumptionProperty, Expr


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
class QuantityValue:
    """An exact SI magnitude and nonzero length, mass and time dimensions."""

    magnitude: sp.Rational
    dimensions: tuple[int, int, int]
    kind: Literal["quantity"] = field(default="quantity", init=False)

    def __post_init__(self) -> None:
        if (
            not isinstance(self.magnitude, sp.Rational)
            or int(self.magnitude.p).bit_length() + int(self.magnitude.q).bit_length()
            > 4096
            or not isinstance(self.dimensions, tuple)
            or len(self.dimensions) != 3
            or any(
                type(value) is not int or abs(value) > 16 for value in self.dimensions
            )
            or not any(self.dimensions)
        ):
            raise ValueError("Invalid exact mechanical quantity.")

    @property
    def free_symbols(self) -> frozenset[str]:
        """Exact mechanical quantities contain no free symbols."""
        return frozenset()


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
class EigenvaluesValue(ListValue):
    """An indexable list of eigenvalue and multiplicity pairs."""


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
class Otherwise:
    """What an operation yields outside a requirement, e.g. divergence for a <= 0."""

    statement: str
    region: sp.Basic | None = None


@dataclass(frozen=True, slots=True)
class DomainAssumption:
    """An explicit immutable domain requirement with a private scalar subject.

    A ``predicate`` requirement stores a comparison, or and/or of comparisons,
    instead of a scalar subject.
    """

    property: AssumptionProperty | Literal["nonzero", "predicate"]
    _expression: sp.Basic
    otherwise: Otherwise | None = field(default=None, compare=False)

    @builtins.property
    def text(self) -> str:
        """Stable display spelling for the retained requirement."""
        if self.property == "nonzero":
            from .rendering import condition_text

            left, right = self._nonzero_sides()
            return f"{condition_text(left)} != {condition_text(right)}"
        if self.property == "predicate":
            from .rendering import condition_text

            text = condition_text(self._expression)
            if self.otherwise is not None:
                region = (
                    ""
                    if self.otherwise.region is None
                    else " " + condition_text(self.otherwise.region)
                )
                text += f" ({self.otherwise.statement}{region})"
            return text
        from .rendering import condition_text

        subject = condition_text(self._expression)
        if self.property == "positive":
            return f"{subject} > 0"
        if self.property == "negative":
            return f"{subject} < 0"
        # real and integer have no relational spelling; keep the declaration.
        return f"{self.property}({subject})"

    def _nonzero_sides(self) -> tuple[sp.Expr, sp.Expr]:
        symbols = self._expression.free_symbols
        if len(symbols) == 1:
            symbol = next(iter(symbols))
            try:
                poly = sp.Poly(self._expression, symbol)
                if poly.degree() == 1 and poly.LC().is_zero is False:
                    return symbol, -poly.TC() / poly.LC()
            except sp.PolynomialError:
                pass
        return self._expression, sp.Integer(0)

    @builtins.property
    def free_symbols(self) -> frozenset[str]:
        """Free names needed to establish the requirement."""
        return frozenset(str(symbol) for symbol in self._expression.free_symbols)


@dataclass(frozen=True, slots=True)
class ConditionalValue:
    """A scalar or predicate whose explicit requirements remain unresolved."""

    value: ScalarValue | BooleanValue | ListValue | VectorValue | MatrixValue
    assumptions: tuple[DomainAssumption, ...]
    kind: Literal["conditional"] = field(default="conditional", init=False)

    def __post_init__(self) -> None:
        if (
            not isinstance(
                self.value,
                (ScalarValue, BooleanValue, ListValue, VectorValue, MatrixValue),
            )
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
    requirements: tuple[DomainAssumption, ...] = ()
    origin: ODEOrigin | None = field(default=None, compare=False)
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
class ODEOrigin:
    """The ODE problem a function solves, kept only for display."""

    function: str
    _problem: tuple[sp.Basic, ...]


@dataclass(frozen=True, slots=True)
class SolutionPoint:
    """One solution: simultaneous bindings of the solved variables."""

    variables: tuple[str, ...]
    values: tuple[ScalarValue, ...]
    requirements: tuple[DomainAssumption, ...] = ()
    kind: Literal["solution"] = field(default="solution", init=False)

    @property
    def free_symbols(self) -> frozenset[str]:
        """Free names in the bound values and requirements."""
        return frozenset().union(
            *(value.free_symbols for value in self.values),
            *(fact.free_symbols for fact in self.requirements),
        )


@dataclass(frozen=True, slots=True)
class SolutionSetValue:
    """An ordered, certified solution set for listed variables (v0.12)."""

    variables: tuple[str, ...]
    points: tuple[tuple[ScalarValue, ...], ...]
    requirements: tuple[DomainAssumption, ...] = ()
    kind: Literal["solutions"] = field(default="solutions", init=False)

    @property
    def free_symbols(self) -> frozenset[str]:
        """Free names in the solution values and requirements."""
        return frozenset().union(
            *(value.free_symbols for point in self.points for value in point),
            *(fact.free_symbols for fact in self.requirements),
        )


@dataclass(frozen=True, slots=True)
class CaseBranch:
    """One scalar, rank or basis answer and the explicit predicate selecting it."""

    value: ScalarValue | ListValue
    condition: sp.Basic


@dataclass(frozen=True, slots=True)
class CaseSplitValue:
    """Ordered, mutually exclusive and exhaustive branches (v0.10/v0.11).

    ``assumptions`` are inherited requirements shared by every branch; the
    branches are exhaustive wherever those requirements hold.
    """

    branches: tuple[CaseBranch, ...]
    assumptions: tuple[DomainAssumption, ...] = ()
    kind: Literal["cases"] = field(default="cases", init=False)

    def __post_init__(self) -> None:
        if (
            not isinstance(self.branches, tuple)
            or len(self.branches) < 2
            or any(not isinstance(branch, CaseBranch) for branch in self.branches)
            or not isinstance(self.assumptions, tuple)
            or any(not isinstance(fact, DomainAssumption) for fact in self.assumptions)
        ):
            raise ValueError("A case split requires at least two immutable branches.")

    @property
    def free_symbols(self) -> frozenset[str]:
        """Free names in every branch value, condition and shared requirement."""
        return frozenset().union(
            *(
                branch.value.free_symbols
                | {str(symbol) for symbol in branch.condition.free_symbols}
                for branch in self.branches
            ),
            *(fact.free_symbols for fact in self.assumptions),
        )


Value: TypeAlias = (
    MathValue
    | QuantityValue
    | BooleanValue
    | ConditionalValue
    | CaseSplitValue
    | FunctionValue
    | SolutionSetValue
    | SolutionPoint
)
BindingValue: TypeAlias = (
    MathValue
    | QuantityValue
    | BooleanValue
    | ConditionalValue
    | CaseSplitValue
    | FunctionValue
    | SolutionSetValue
    | SolutionPoint
)
