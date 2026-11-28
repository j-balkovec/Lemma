"""Capture exact plotting values without numerical sampling or renderer I/O."""

from __future__ import annotations

from typing import TYPE_CHECKING, NoReturn

import sympy as sp

from .assumptions import fact_truth, split
from .ast import Expr, Group, ListLiteral, PlotExpr, Position, Span
from .errors import fail
from .values import (
    ConditionalValue,
    DomainAssumption,
    ListValue,
    PlotValue,
    ScalarValue,
)

if TYPE_CHECKING:
    from .evaluator import Evaluator


def capture_plot(
    node: PlotExpr,
    evaluator: Evaluator,
    *,
    source: str,
    document_id: str | None,
    revision: str | None,
) -> PlotValue:
    """Freeze curves, local variable, exact bounds and original source identity."""
    from .evaluator import validate_variable

    local = evaluator
    if node.variable is not None:
        validate_variable(node.variable)
        local = evaluator.with_variables((node.variable,))
    members = _members(node.expression)
    if len(members) > 16:
        _too_many(node)
    value = local.value(node.expression)
    facts: tuple[DomainAssumption, ...] = ()
    if isinstance(value, ConditionalValue):
        value, facts = split(value)
    values = value.items if isinstance(value, ListValue) else (value,)
    if not values or any(not isinstance(item, ScalarValue) for item in values):
        _bad_curves(node)
    if len(values) > 16:
        _too_many(node)
    curves = tuple(item for item in values if isinstance(item, ScalarValue))
    symbols = set().union(*(curve._expression.free_symbols for curve in curves))
    symbols.update(symbol for fact in facts for symbol in fact._expression.free_symbols)
    if node.variable is None:
        if not symbols:
            _plot_fail(
                node,
                "No free plotting variable remains.",
                "Use an explicit variable and range, such as plot(expr,x,-10,10).",
            )
        if len(symbols) != 1:
            _plot_fail(
                node,
                "The plotting variable is ambiguous.",
                "Use plot(expr, variable, lower, upper) and bind all other parameters.",
            )
        variable = str(next(iter(symbols)))
    else:
        variable = node.variable.name
        unresolved = symbols.difference({sp.Symbol(variable)})
        if unresolved:
            names = ", ".join(sorted(str(symbol) for symbol in unresolved))
            _plot_fail(
                node,
                f"Unresolved plot parameters: {names}.",
                "Bind every parameter to a numeric scalar, or substitute values with at(...).",
            )
    for fact in facts:
        if (
            fact.property == "integer"
            and sp.Symbol(variable) in fact._expression.free_symbols
        ):
            _plot_fail(
                node,
                "Integer-constrained curves require discrete plotting.",
                "Use an unconstrained real curve; discrete plot semantics are not implemented yet.",
            )
        if not fact._expression.free_symbols and fact_truth(fact) is not True:
            _plot_fail(
                node,
                "Plot assumptions cannot be established.",
                "Substitute exact values that prove every retained requirement first.",
            )
    lower, upper = ScalarValue(sp.Integer(-10)), ScalarValue(sp.Integer(10))
    if node.bounds is not None:
        lower = _bound(node.bounds.lower, evaluator)
        upper = _bound(node.bounds.upper, evaluator)
        if (upper._expression - lower._expression).is_positive is not True:
            fail(
                "Plot bounds must be increasing.",
                node.bounds.lower.position,
                "Choose a lower bound strictly smaller than the upper bound.",
                span=node.bounds.lower.span,
            )
    span = node.span or _callee(node)
    curve_spans = tuple(_expression_span(member) for member in members)
    if len(curve_spans) != len(curves):
        curve_spans = (_expression_span(node.expression),) * len(curves)
    return PlotValue(
        variable,
        curves,
        lower,
        upper,
        span,
        curve_spans,
        source,
        document_id,
        revision,
        facts,
    )


def _bound(node: Expr, evaluator: Evaluator) -> ScalarValue:
    value = evaluator.value(node)
    if not isinstance(value, ScalarValue) or not (
        value._expression.is_number is True
        and value._expression.is_real is True
        and value._expression.is_finite is True
    ):
        fail(
            "Plot bounds must be finite real numeric scalars.",
            node.position,
            "Use finite real bounds, such as plot(x^2,x,-5,5).",
            span=node.span,
        )
    return value


def _members(node: Expr) -> tuple[Expr, ...]:
    while isinstance(node, Group):
        node = node.operand
    return node.elements if isinstance(node, ListLiteral) else (node,)


def _expression_span(node: Expr) -> Span:
    return node.span or Span(
        node.position, Position(node.position.line, node.position.column + 1)
    )


def _callee(node: PlotExpr) -> Span:
    return Span(node.position, Position(node.position.line, node.position.column + 4))


def _plot_fail(node: PlotExpr, message: str, suggestion: str) -> NoReturn:
    fail(message, node.position, suggestion, span=_callee(node))


def _bad_curves(node: PlotExpr) -> NoReturn:
    _plot_fail(
        node,
        "A plot requires a scalar or a nonempty list of scalars.",
        "Use plot(x^2) or plot([sin(x),cos(x)],x,-pi,pi).",
    )


def _too_many(node: PlotExpr) -> NoReturn:
    _plot_fail(
        node,
        "A plot has too many curves; the limit is 16.",
        "Use at most 16 scalar curves in one plot.",
    )
