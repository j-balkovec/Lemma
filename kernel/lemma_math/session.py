"""Session-owned mathematical bindings and transport-independent evaluation APIs."""

import sympy as sp

from .ast import (
    Derivative,
    Empty,
    Evaluate,
    FunctionDefinition,
    Integral,
    Limit,
    Name,
    PlotExpr,
    Position,
    Solve,
    Statement,
    Summation,
    Transform,
    ValueDefinition,
)
from .errors import InputError, fail
from .evaluator import Evaluator, validate_variable
from .operations import evaluate_operation
from .parser import parse_line
from .rendering import render_value
from .results import (
    ErrorResult,
    EvaluationResult,
    MathError,
    Result,
    TextResult,
    ValueResult,
)
from .templates import free_names, make_template, syntax_nodes, uses_structures
from .values import (
    BindingValue,
    FunctionValue,
    PlotValue,
    ScalarValue,
    SolutionValue,
    Value,
)


class Session:
    """Own document-local definitions; use a fresh session when recomputing edits."""

    def __init__(self) -> None:
        self._environment: dict[str, BindingValue] = {}

    def evaluate(
        self,
        source: str,
        line: int = 1,
        *,
        document_id: str | None = None,
        revision: str | None = None,
    ) -> EvaluationResult:
        """Evaluate one line into an immutable mathematical value or diagnostic.

        Definitions capture current values and commit after successful rendering.
        Positions use one-based original code points; tabs count as one character.
        User input and backend failures return error values, never exceptions.
        """
        try:
            return self._evaluate(
                parse_line(source, line), source, document_id, revision
            )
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

    def eval_line(self, source: str, line: int = 1) -> Result:
        """Return the compatible text/math/error view of one evaluation."""
        result = self.evaluate(source, line)
        return result.presentation if isinstance(result, ValueResult) else result

    def run(self, source: str) -> tuple[Result, ...]:
        """Evaluate LF/CRLF lines in order, including blanks, continuing after errors."""
        return tuple(
            self.eval_line(text.removesuffix("\r"), line)
            for line, text in enumerate(source.split("\n"), 1)
        )

    def _evaluate(
        self,
        statement: Statement,
        source: str,
        document_id: str | None,
        revision: str | None,
    ) -> EvaluationResult:
        evaluator = Evaluator(
            self._environment,
            source=source,
            document_id=document_id,
            revision=revision,
        )
        match statement:
            case Empty():
                return TextResult("")
            case Evaluate(expression):
                return _result(evaluator.value(expression), expression.position)
            case ValueDefinition():
                return self._define_value(statement, evaluator)
            case FunctionDefinition():
                return self._define_function(statement, evaluator, source)
            case Integral() | Derivative() | Limit() | Transform() | Summation():
                return _result(
                    evaluate_operation(statement, evaluator),
                    statement.expression.position,
                )
            case Solve():
                return self._solve(statement, evaluator)
        raise AssertionError(f"Unhandled statement: {statement!r}")

    def _define_value(
        self, statement: ValueDefinition, evaluator: Evaluator
    ) -> ValueResult:
        target = statement.target
        validate_variable(target)
        value = evaluator.value(statement.expression)
        result = _result(value, statement.expression.position, target.name)
        self._environment[target.name] = value
        return result

    def _define_function(
        self, statement: FunctionDefinition, evaluator: Evaluator, source: str
    ) -> ValueResult:
        validate_variable(statement.target)
        parameters = tuple(parameter.name for parameter in statement.parameters)
        for parameter in statement.parameters:
            validate_variable(parameter)
        names = free_names(statement.body, frozenset(parameters))
        for node in syntax_nodes(statement.body):
            if isinstance(node, PlotExpr) or (
                isinstance(node, Name)
                and node.name in names
                and isinstance(self._environment.get(node.name), PlotValue)
            ):
                fail(
                    "Functions cannot return plots in v0.4.",
                    node.position,
                    "Define a mathematical function, then plot(f(x),x,lower,upper) at top level.",
                    span=node.span,
                )
        if uses_structures(statement.body, self._environment, parameters):
            body = make_template(
                parameters,
                statement.body,
                self._environment,
                source.split("#", 1)[0].split("=", 1)[1].strip(),
                frozenset(
                    {
                        "sin",
                        "cos",
                        "tan",
                        "asin",
                        "acos",
                        "atan",
                        "exp",
                        "ln",
                        "log",
                        "sqrt",
                        "abs",
                        "N",
                    }
                ),
            )
        else:
            body = evaluator.with_variables(statement.parameters).expression(
                statement.body
            )
        value = FunctionValue(parameters, body)
        result = _result(value, statement.body.position, statement.target.name)
        self._environment[statement.target.name] = value
        return result

    def _solve(self, statement: Solve, evaluator: Evaluator) -> ValueResult:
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
        solutions = tuple(
            ScalarValue(solution)
            for solution in sorted(sp.solve(equation, symbol), key=sp.default_sort_key)
        )
        return _result(SolutionValue(str(symbol), solutions), statement.position)


def _result(value: Value, position: Position, name: str | None = None) -> ValueResult:
    return ValueResult(value, render_value(value, position, name))
