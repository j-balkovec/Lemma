"""Document-local definitions and a total, transport-independent evaluation API."""

import sympy as sp

from .ast import (
    Derivative,
    Empty,
    Evaluate,
    FunctionDefinition,
    Integral,
    Limit,
    Solve,
    Statement,
    Summation,
    Transform,
    ValueDefinition,
)
from .errors import InputError, fail
from .evaluator import Evaluator, Function, validate_variable
from .operations import evaluate_operation
from .parser import parse_line
from .results import ErrorResult, MathError, MathResult, Result, TextResult


class Session:
    """Own one document's definitions; reevaluate a document top-down after edits."""

    def __init__(self) -> None:
        self._environment: dict[str, sp.Expr | Function] = {}

    def eval_line(self, source: str, line: int = 1) -> Result:
        """Evaluate one line, returning text, typeset math, or a structured error."""
        try:
            return self._evaluate(parse_line(source, line))
        except InputError as error:
            return ErrorResult(error.error)
        except Exception:
            return ErrorResult(
                MathError(
                    "This expression could not be evaluated.",
                    line,
                    1,
                    "Check the expression and function arguments, or try a simpler expression.",
                )
            )

    def run(self, source: str) -> tuple[Result, ...]:
        """Evaluate a document in order, preserving errors as individual results."""
        return tuple(
            self.eval_line(text, line)
            for line, text in enumerate(source.split("\n"), 1)
        )

    def _evaluate(self, statement: Statement) -> Result:
        evaluator = Evaluator(self._environment)
        match statement:
            case Empty():
                return TextResult("")
            case Evaluate(expression):
                return _math(evaluator.expression(expression))
            case ValueDefinition(target, expression):
                validate_variable(target)
                value = evaluator.expression(expression)
                result = MathResult(
                    f"{target.name} = {sp.sstr(value)}",
                    f"{sp.latex(sp.Symbol(target.name))} = {sp.latex(value)}",
                )
                self._environment[target.name] = value
                return result
            case FunctionDefinition(target, parameters, body):
                validate_variable(target)
                value = evaluator.with_variables(parameters).expression(body)
                symbols = tuple(sp.Symbol(parameter.name) for parameter in parameters)
                text_head = f"{target.name}({', '.join(parameter.name for parameter in parameters)})"
                latex_head = (
                    f"{sp.latex(sp.Symbol(target.name))}"
                    rf"{{\left({', '.join(sp.latex(symbol) for symbol in symbols)} \right)}}"
                )
                result = MathResult(
                    f"{text_head} = {sp.sstr(value)}",
                    f"{latex_head} = {sp.latex(value)}",
                )
                self._environment[target.name] = Function(symbols, value)
                return result
            case Integral() | Derivative() | Limit() | Transform() | Summation():
                return _math(evaluate_operation(statement, evaluator))
            case Solve():
                return self._solve(statement, evaluator)
        raise AssertionError(f"Unhandled statement: {statement!r}")

    def _solve(self, statement: Solve, evaluator: Evaluator) -> MathResult:
        if statement.variable is not None:
            evaluator = evaluator.with_variables((statement.variable,))
        equation = evaluator.expression(statement.left) - evaluator.expression(
            statement.right
        )
        if equation == 0:
            fail(
                "The equation is an identity.",
                statement.position,
                "An identity holds for every value; write an equation that constrains the variable.",
            )
        if statement.variable is None:
            symbols = sorted(equation.free_symbols, key=sp.default_sort_key)
            if len(symbols) != 1:
                fail(
                    "The solve variable is ambiguous.",
                    statement.position,
                    "Add for x to choose a variable: solve lhs = rhs for x.",
                )
            symbol = symbols[0]
        else:
            symbol = sp.Symbol(statement.variable.name)
        solutions = sorted(sp.solve(equation, symbol), key=sp.default_sort_key)
        if not solutions:
            return MathResult("no solution", r"\text{no solution}")
        return MathResult(
            ", ".join(f"{symbol} = {sp.sstr(value)}" for value in solutions),
            r", \quad ".join(
                f"{sp.latex(symbol)} = {sp.latex(value)}" for value in solutions
            ),
        )


def _math(value: sp.Expr) -> MathResult:
    return MathResult(sp.sstr(value), sp.latex(value))
