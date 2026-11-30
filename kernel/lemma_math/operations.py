"""Shape-preserving scalar calculus over immutable mathematical values."""

from __future__ import annotations

from typing import TYPE_CHECKING

import sympy as sp

from .assumptions import guarded
from .ast import Derivative, Integral, Limit, Operation, Summation, Transform
from .conditions import require_unconditional
from .errors import fail
from .structured import map_scalars
from .values import OperandValue, ScalarValue

if TYPE_CHECKING:
    from .evaluator import Evaluator


def evaluate_operation(statement: Operation, evaluator: Evaluator) -> OperandValue:
    """Map a scalar mathematical operation over leaves, retaining kind and shape."""
    if isinstance(statement, Transform):
        expression, facts = evaluator._math_operand(statement.expression)
        return guarded(
            map_scalars(
                expression,
                lambda scalar: ScalarValue(
                    _transform(statement.operation, scalar._expression)
                ),
            ),
            facts,
            statement.expression,
        )
    local = evaluator.with_variables((statement.variable,))
    expression = local.math_value(statement.expression)
    variable = local.symbol_for(statement.variable.name)
    lower = upper = None
    if isinstance(statement, (Integral, Summation)) and statement.bounds is not None:
        lower, upper = (
            evaluator.expression(statement.bounds.lower),
            evaluator.expression(statement.bounds.upper),
        )
        if isinstance(statement, Summation):
            for value, node in (
                (lower, statement.bounds.lower),
                (upper, statement.bounds.upper),
            ):
                if value not in (sp.oo, -sp.oo) and value.is_integer is False:
                    fail(
                        "Invalid summation bound.",
                        node.position,
                        "Use an integer, a symbolic integer bound, or inf.",
                    )
            if sp.simplify(lower - upper).is_positive is True:
                fail(
                    "Reversed summation bounds are not specified.",
                    statement.bounds.lower.position,
                    "Use increasing bounds; reversed-sum conventions need a spec decision.",
                )
    point = (
        evaluator.expression(statement.point) if isinstance(statement, Limit) else None
    )
    if isinstance(statement, Limit):
        assert point is not None
        if variable in point.free_symbols:
            fail(
                "The limit point depends on the approach variable.",
                statement.point.position,
                "Use a bound independent of the approach variable, such as 0 or a.",
            )

    def apply(scalar: ScalarValue) -> ScalarValue:
        value = scalar._expression
        require_unconditional(value, statement.expression.position)
        match statement:
            case Derivative():
                result = sp.diff(value, variable)
            case Integral(_, _, None):
                result = sp.integrate(value, variable)
            case Integral():
                result = sp.integrate(value, (variable, lower, upper))
            case Summation():
                result = sp.summation(value, (variable, lower, upper))
            case Limit():
                result = _limit(value, variable, point, statement)
            case _:
                raise AssertionError(statement)
        return ScalarValue(result)

    return map_scalars(expression, apply)


def _transform(operation: str, expression: sp.Expr) -> sp.Expr:
    match operation:
        case "simplify":
            return sp.simplify(expression)
        case "expand":
            return sp.expand(expression)
        case "factor":
            return sp.factor(expression)
        case "approx":
            return expression.evalf()
    raise AssertionError(operation)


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
