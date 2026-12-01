"""Session-owned mathematical bindings and transport-independent evaluation APIs."""

from .ast import (
    Derivative,
    Empty,
    Evaluate,
    FunctionDefinition,
    Integral,
    Limit,
    Position,
    Statement,
    Summation,
    Transform,
    ValueDefinition,
)
from .errors import InputError, fail
from .evaluator import Evaluator, builtin, validate_variable
from .forms import FORMS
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
from .templates import make_template, uses_structures
from .values import (
    BindingValue,
    FunctionValue,
    Value,
)
from .vocabulary import STRUCTURED_NAMES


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
        Legacy document_id and revision arguments are accepted but ignored.
        """
        try:
            return self._evaluate(parse_line(source, line), source)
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
    ) -> EvaluationResult:
        evaluator = Evaluator(self._environment)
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
        name = statement.target.name
        if builtin(name) is not None or name in STRUCTURED_NAMES | FORMS | {
            "At",
            "Assuming",
            "Piecewise",
            "Solve",
            "DSolve",
        }:
            fail(
                "This is an equation, not a definition.",
                statement.target.position,
                f"{name} is a built-in and cannot be redefined. Use == to compare, such as {name}(...) == 0, or Solve to solve the equation.",
            )
        validate_variable(statement.target)
        parameters = tuple(parameter.name for parameter in statement.parameters)
        for parameter in statement.parameters:
            validate_variable(parameter)
        if uses_structures(statement.body, self._environment, parameters):
            body = make_template(
                parameters,
                statement.body,
                self._environment,
                source.split("#", 1)[0].split("=", 1)[1].strip(),
                frozenset(
                    {
                        "Sin",
                        "Cos",
                        "Tan",
                        "Asin",
                        "Acos",
                        "Atan",
                        "Exp",
                        "Ln",
                        "Log",
                        "Sqrt",
                        "Abs",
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


def _result(value: Value, position: Position, name: str | None = None) -> ValueResult:
    return ValueResult(value, render_value(value, position, name))
