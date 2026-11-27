"""SymPy operations on parsed commands; no session mutation or input/output."""

from __future__ import annotations

from typing import TYPE_CHECKING

import sympy as sp

from .ast import Derivative, Integral, Limit, Operation, Summation, Transform
from .errors import fail

if TYPE_CHECKING:
    from .evaluator import Evaluator


def evaluate_operation(statement: Operation, evaluator: Evaluator) -> sp.Expr:
    """Evaluate a v0 command with lexical scope for its bound variable."""
    if isinstance(statement, Transform):
        return _transform(statement, evaluator)
    local = evaluator.with_variables((statement.variable,))
    expression = local.expression(statement.expression)
    variable = sp.Symbol(statement.variable.name)
    match statement:
        case Derivative():
            return sp.diff(expression, variable)
        case Integral(_, _, None):
            return sp.integrate(expression, variable)
        case Integral(_, _, bounds) | Summation(_, _, bounds):
            assert bounds is not None
            lower, upper = (
                evaluator.expression(bounds.lower),
                evaluator.expression(bounds.upper),
            )
            if isinstance(statement, Summation):
                for value, node in ((lower, bounds.lower), (upper, bounds.upper)):
                    if value not in (sp.oo, -sp.oo) and value.is_integer is False:
                        fail(
                            "Invalid summation bound.",
                            node.position,
                            "Use an integer, a symbolic integer bound, or inf.",
                        )
                if sp.simplify(lower - upper).is_positive is True:
                    fail(
                        "Reversed summation bounds are not specified.",
                        bounds.lower.position,
                        "Use increasing bounds; reversed-sum conventions need a spec decision.",
                    )
                return sp.summation(expression, (variable, lower, upper))
            return sp.integrate(expression, (variable, lower, upper))
        case Limit():
            point = evaluator.expression(statement.point)
            if variable in point.free_symbols:
                fail(
                    "The limit point depends on the approach variable.",
                    statement.point.position,
                    "Use a bound independent of the approach variable, such as 0 or a.",
                )
            return _limit(expression, variable, point, statement)
    raise AssertionError(f"Unhandled operation: {statement!r}")


def _transform(statement: Transform, evaluator: Evaluator) -> sp.Expr:
    expression = evaluator.expression(statement.expression)
    match statement.operation:
        case "simplify":
            return sp.simplify(expression)
        case "expand":
            return sp.expand(expression)
        case "factor":
            return sp.factor(expression)
        case "approx":
            return expression.evalf()
    raise AssertionError(f"Unhandled transform: {statement.operation}")


def _limit(
    expression: sp.Expr, variable: sp.Symbol, point: sp.Expr, statement: Limit
) -> sp.Expr:
    right = sp.limit(expression, variable, point, dir="+")
    if right.has(sp.AccumBounds, sp.nan, sp.zoo):
        fail(
            "The limit does not converge.",
            statement.expression.position,
            "This expression does not converge; check the function or choose another approach point.",
        )
    if point in (sp.oo, -sp.oo):
        return right
    left = sp.limit(expression, variable, point, dir="-")
    if right != left and sp.simplify(right - left) != 0:
        fail(
            "A two-sided limit could not be established.",
            statement.expression.position,
            "The left and right limits disagree or cannot be matched; one-sided syntax needs a spec decision.",
        )
    return right
