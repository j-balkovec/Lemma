"""Derive presentation snapshots from mathematical values."""

import sympy as sp

from .ast import Position
from .errors import fail
from .results import MathResult
from .values import (
    BooleanValue,
    ConditionalValue,
    FunctionTemplate,
    FunctionValue,
    ListValue,
    MatrixValue,
    PlotValue,
    ScalarValue,
    SolutionValue,
    Value,
    VectorValue,
)


def render_value(
    value: Value, position: Position, name: str | None = None
) -> MathResult:
    """Render and validate a value before its definition is committed."""
    match value:
        case ConditionalValue(payload, facts):
            payload_presentation = render_value(payload, position)
            text = ", ".join(fact.text for fact in facts)
            latex = ", ".join(
                rf"\operatorname{{{fact.property}}}\left({sp.latex(fact._expression)}\right)"
                for fact in facts
            )
            return _container(
                f"{payload_presentation.text} where {text}",
                rf"{payload_presentation.latex}\quad\text{{where }} {latex}",
                name,
            )
        case BooleanValue(expression):
            truth = value.truth
            if truth is not None:
                text = "true" if truth else "false"
                return _container(text, rf"\mathrm{{{text}}}", name)
            return _container(str(sp.sstr(expression)), str(sp.latex(expression)), name)
        case PlotValue():
            lower, upper = value.domain
            count = value.curve_count
            noun = "curve" if count == 1 else "curves"
            summary = _container(
                f"plot({count} {noun}, {value.variable} in [{lower}, {upper}])",
                rf"\operatorname{{plot}}\left({_name(value.variable)} \in "
                rf"\left[{sp.latex(value._lower._expression)}, "
                rf"{sp.latex(value._upper._expression)}\right]\right)",
                name,
            )
            if value.assumptions:
                requirements = ", ".join(fact.text for fact in value.assumptions)
                return MathResult(
                    f"{summary.text} where {requirements}",
                    summary.latex + r"\quad\text{restricted domain}",
                )
            return summary
        case ListValue(items):
            rendered = tuple(render_value(item, position) for item in items)
            return _container(
                "[" + ", ".join(item.text for item in rendered) + "]",
                r"\left[" + ", ".join(item.latex for item in rendered) + r"\right]",
                name,
            )
        case VectorValue(entries):
            rendered = tuple(render_value(entry, position) for entry in entries)
            return _container(
                "vector([" + ", ".join(entry.text for entry in rendered) + "])",
                r"\left[" + ", ".join(entry.latex for entry in rendered) + r"\right]",
                name,
            )
        case MatrixValue(rows):
            rendered_rows = tuple(
                tuple(render_value(entry, position) for entry in row) for row in rows
            )
            text = (
                "matrix(["
                + ", ".join(
                    "[" + ", ".join(entry.text for entry in row) + "]"
                    for row in rendered_rows
                )
                + "])"
            )
            latex = str(
                sp.latex(
                    sp.ImmutableMatrix(
                        [[entry._expression for entry in row] for row in rows]
                    )
                )
            )
            return _container(text, latex, name)
        case ScalarValue(expression):
            _validate(expression, position)
            text, latex = sp.sstr(expression), sp.latex(expression)
            if name is not None:
                return MathResult(f"{name} = {text}", f"{_name(name)} = {latex}")
            return MathResult(text, latex)
        case FunctionValue(parameters, body):
            arguments = ", ".join(parameters)
            latex_arguments = ", ".join(_name(parameter) for parameter in parameters)
            if isinstance(body, FunctionTemplate):
                source = body.source
                for variable in body.derivatives:
                    source = f"diff({source},{variable})"
                text = f"({arguments}) -> {source}"
                latex = rf"\operatorname{{function}}\left({latex_arguments}\right)"
                if name is not None:
                    text = f"{name}({arguments}) = {source}"
                    latex = rf"{_name(name)}{{\left({latex_arguments} \right)}}\quad\text{{defined function}}"
                return MathResult(text, latex)
            _validate(body, position)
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


def _container(text: str, latex: str, name: str | None) -> MathResult:
    return (
        MathResult(text, latex)
        if name is None
        else MathResult(f"{name} = {text}", f"{_name(name)} = {latex}")
    )


def _name(name: str) -> str:
    return str(sp.latex(sp.Symbol(name)))


def _validate(expression: sp.Expr, position: Position) -> None:
    if expression.has(sp.nan, sp.zoo):
        fail(
            "The result is undefined.",
            position,
            "Check the function domain and remove undefined arithmetic.",
        )
