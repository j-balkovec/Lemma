"""Derive presentation snapshots from mathematical values."""

import sympy as sp

from .ast import Position
from .errors import fail
from .results import MathResult
from .values import FunctionValue, ScalarValue, SolutionValue, Value


def render_value(
    value: Value, position: Position, name: str | None = None
) -> MathResult:
    """Render and validate a value before its definition is committed."""
    match value:
        case ScalarValue(expression):
            _validate(expression, position)
            text, latex = sp.sstr(expression), sp.latex(expression)
            if name is not None:
                return MathResult(f"{name} = {text}", f"{_name(name)} = {latex}")
            return MathResult(text, latex)
        case FunctionValue(parameters, body):
            _validate(body, position)
            arguments = ", ".join(parameters)
            latex_arguments = ", ".join(_name(parameter) for parameter in parameters)
            if name is not None:
                return MathResult(
                    f"{name}({arguments}) = {sp.sstr(body)}",
                    rf"{_name(name)}{{\left({latex_arguments} \right)}} = {sp.latex(body)}",
                )
            return MathResult(
                f"({arguments}) -> {sp.sstr(body)}",
                rf"\left({latex_arguments}\right) \mapsto {sp.latex(body)}",
            )
        case SolutionValue(variable, solutions):
            if not solutions:
                return MathResult("no solution", r"\text{no solution}")
            rendered = tuple(render_value(solution, position) for solution in solutions)
            return MathResult(
                ", ".join(f"{variable} = {result.text}" for result in rendered),
                r", \quad ".join(
                    f"{_name(variable)} = {result.latex}" for result in rendered
                ),
            )
    raise AssertionError(f"Unhandled value: {value!r}")


def _name(name: str) -> str:
    return str(sp.latex(sp.Symbol(name)))


def _validate(expression: sp.Expr, position: Position) -> None:
    if expression.has(sp.nan, sp.zoo):
        fail(
            "The result is undefined.",
            position,
            "Check the function domain and remove undefined arithmetic.",
        )
