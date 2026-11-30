"""Explicit symbolic predicates and guarded conditional backend operations."""

from collections.abc import Mapping
from typing import NoReturn

import sympy as sp

from .ast import Comparison, Expr, Position, Span
from .errors import fail
from .values import BooleanValue


def compare(node: Comparison, left: sp.Expr, right: sp.Expr) -> BooleanValue:
    """Construct mathematical equality or extended-real order without truth coercion."""
    span = Span(
        node.position,
        Position(node.position.line, node.position.column + len(node.operator)),
    )
    if node.operator not in {"==", "!="} and any(
        value.is_extended_real is False for value in (left, right)
    ):
        order_error(node.position, span)
    constructors = {
        "==": sp.Eq,
        "!=": sp.Ne,
        "<": sp.Lt,
        "<=": sp.Le,
        ">": sp.Gt,
        ">=": sp.Ge,
    }
    try:
        return BooleanValue(constructors[node.operator](left, right))
    except (TypeError, ValueError):
        order_error(node.position, span)


def replace_predicate(
    value: BooleanValue,
    replacements: Mapping[sp.Symbol, sp.Expr],
    node: Expr,
    *,
    simultaneous: bool = False,
) -> BooleanValue:
    """Replace scalar names while converting invalid nonreal order into a diagnostic."""
    try:
        expression = (
            value._expression.subs(replacements, simultaneous=True)
            if simultaneous
            else value._expression.xreplace(replacements)
        )
        return BooleanValue(expression)
    except (TypeError, ValueError):
        order_error(node.position, node.span)


def replace_scalar(
    expression: sp.Expr,
    replacements: Mapping[sp.Symbol, sp.Expr],
    node: Expr,
    *,
    simultaneous: bool = False,
) -> sp.Expr:
    """Preserve ordinary substitution behavior and locate invalid conditional order."""
    try:
        return (
            expression.subs(replacements, simultaneous=True)
            if simultaneous
            else expression.xreplace(replacements)
        )
    except (TypeError, ValueError):
        if expression.has(sp.Piecewise):
            order_error(node.position, node.span)
        raise


def require_unconditional(expression: sp.Expr, position: Position) -> None:
    """Defer piecewise calculus rather than assert classical boundary derivatives."""
    if expression.has(sp.Piecewise):
        fail(
            "Calculus of piecewise expressions is not supported yet.",
            position,
            "Evaluate a branch at a concrete input, or work with a smooth branch; boundary-aware calculus needs a separate specification.",
        )


def order_error(position: Position, span: Span | None) -> NoReturn:
    """Report an ordered predicate whose operands cannot belong to the real order."""
    fail(
        "Ordered comparisons require real operands.",
        position,
        "Use real-valued operands, or == and != for complex equality.",
        span=span,
    )
