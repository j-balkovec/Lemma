"""Translate syntax values to SymPy against an explicitly supplied environment."""

from collections.abc import Callable, Mapping
from typing import TypeAlias

import sympy as sp

from .ast import (
    Binary,
    Call,
    Expr,
    FunctionReference,
    Group,
    Name,
    Negative,
    Number,
    OperationExpr,
    Position,
    Substitute,
)
from .errors import fail
from .lexer import KEYWORDS
from .operations import evaluate_operation
from .values import FunctionValue, ScalarValue

Environment: TypeAlias = Mapping[str, ScalarValue | FunctionValue]


def validate_variable(name: Name) -> None:
    """Reject reserved syntax and constants until constant shadowing is specified."""
    if constant(name.name) is not None or name.name in KEYWORDS or name.name == "N":
        fail(
            f"{name.name!r} is reserved.",
            name.position,
            "Choose a different name; constant redefinition is not specified yet.",
        )


def constant(name: str) -> sp.Expr | None:
    """Resolve an immutable built-in constant by its ASCII name."""
    match name:
        case "pi":
            return sp.pi
        case "e":
            return sp.E
        case "i":
            return sp.I
        case "inf":
            return sp.oo
    return None


def builtin(name: str) -> Callable[[sp.Expr], sp.Expr] | None:
    """Resolve supported unary functions without evaluating arbitrary source."""
    functions: dict[str, Callable[[sp.Expr], sp.Expr]] = {
        "sin": sp.sin,
        "cos": sp.cos,
        "tan": sp.tan,
        "asin": sp.asin,
        "acos": sp.acos,
        "atan": sp.atan,
        "exp": sp.exp,
        "ln": sp.log,
        "log": sp.log,
        "sqrt": sp.sqrt,
        "abs": sp.Abs,
    }
    return functions.get(name)


class Evaluator:
    """A pure expression translator; it never mutates the supplied environment."""

    def __init__(self, environment: Environment) -> None:
        self._environment = environment

    def with_variables(self, names: tuple[Name, ...]) -> "Evaluator":
        """Give bound variables local symbolic values, shadowing session values."""
        environment = dict(self._environment)
        for name in names:
            validate_variable(name)
            environment[name.name] = ScalarValue(sp.Symbol(name.name))
        return Evaluator(environment)

    def value(self, node: Expr) -> ScalarValue | FunctionValue:
        """Evaluate a scalar expression or capture a reusable function value."""
        match node:
            case Name():
                return self._name(node)
            case FunctionReference(name, primes, position):
                function = self._name(Name(name, position))
                if not isinstance(function, FunctionValue):
                    fail(
                        "A derivative function requires a defined function.",
                        position,
                        f"Define {name}(x) first, then use {name}' or {name}'(x).",
                    )
                return self._differentiate(function, primes, position)
            case Group(operand, _):
                return self.value(operand)
        return ScalarValue(self.expression(node))

    def expression(self, node: Expr) -> sp.Expr:
        """Lower one expression using exact arithmetic and captured definitions."""
        value = self._expression(node)
        if value.has(sp.nan, sp.zoo):
            fail(
                "The expression is undefined.",
                node.position,
                "Check the function domain and remove undefined arithmetic.",
            )
        return value

    def _expression(self, node: Expr) -> sp.Expr:
        match node:
            case Number(text, _):
                return sp.Rational(text)
            case Group(operand, _) | Negative(operand, _):
                value = self.expression(operand)
                return -value if isinstance(node, Negative) else value
            case Name() | FunctionReference():
                value = self.value(node)
                if isinstance(value, FunctionValue):
                    fail(
                        "A function cannot be used as a scalar.",
                        node.position,
                        f"Call {node.name}(x), or store the function with g = {node.name}.",
                    )
                return value._expression
            case Call():
                return self._call(node)
            case OperationExpr(operation, _):
                return evaluate_operation(operation, self)
            case Substitute():
                return self._substitute(node)
            case Binary(operator, left, right, _):
                a, b = self.expression(left), self.expression(right)
                match operator:
                    case "+":
                        return a + b
                    case "-":
                        return a - b
                    case "*":
                        return a * b
                    case "/":
                        if b == 0:
                            fail(
                                "Division by zero.",
                                node.position,
                                "Use a nonzero denominator; division by zero is undefined.",
                            )
                        return a / b
                    case "^":
                        return a**b
        raise AssertionError(f"Unhandled expression: {node!r}")

    def _name(self, node: Name) -> ScalarValue | FunctionValue:
        if node.name == "N":
            fail(
                "Numeric approximation needs an argument.",
                node.position,
                "Use N(expr), such as N(pi).",
            )
        if node.name in self._environment:
            return self._environment[node.name]
        operation = builtin(node.name)
        if operation is not None:
            return FunctionValue(("x",), operation(sp.Symbol("x")))
        value = constant(node.name)
        if value is not None:
            return ScalarValue(value)
        self._check_joined_name(node)
        return ScalarValue(sp.Symbol(node.name))

    def _check_joined_name(self, node: Name) -> None:
        for index in range(1, len(node.name)):
            left, right = node.name[:index], node.name[index:]
            if left in self._environment and right in self._environment:
                fail(
                    "A joined name is ambiguous with existing definitions.",
                    node.position,
                    f"Write {left} {right} for multiplication, or define {node.name} explicitly.",
                )

    def _call(self, node: Call) -> sp.Expr:
        if node.name == "N":
            if node.primes:
                fail(
                    "Numeric approximation cannot be differentiated with primes.",
                    node.position,
                    "Use N(expr) for approximation, or differentiate the exact expression first.",
                )
            if len(node.arguments) != 1:
                fail(
                    "Incorrect number of approximation arguments.",
                    node.position,
                    "Call N with 1 argument, such as N(pi).",
                )
            return self.expression(node.arguments[0]).evalf()
        function = self._name(Name(node.name, node.position))
        if not isinstance(function, FunctionValue):
            fail(
                f"{node.name!r} is not a defined function.",
                node.position,
                f"For multiplication write {node.name} {node.argument_source} or "
                f"{node.name}*{node.argument_source}; otherwise define the function first.",
            )
        if len(node.arguments) != len(function.parameters):
            fail(
                "Incorrect number of function arguments.",
                node.position,
                f"Call {node.name} with {len(function.parameters)} argument(s).",
            )
        if node.primes:
            function = self._differentiate(function, node.primes, node.position)
        arguments = tuple(self.expression(argument) for argument in node.arguments)
        parameters = tuple(sp.Symbol(parameter) for parameter in function.parameters)
        return _rename_bound_variables(function._body).xreplace(
            dict(zip(parameters, arguments, strict=True))
        )

    def _substitute(self, node: Substitute) -> sp.Expr:
        local = self.with_variables(tuple(binding.target for binding in node.bindings))
        expression = local.expression(node.expression)
        replacements = {
            sp.Symbol(binding.target.name): self.expression(binding.expression)
            for binding in node.bindings
        }
        return _rename_bound_variables(expression).subs(replacements, simultaneous=True)

    @staticmethod
    def _differentiate(
        function: FunctionValue, primes: int, position: Position
    ) -> FunctionValue:
        if len(function.parameters) != 1:
            fail(
                "Primes on a multi-variable function are ambiguous.",
                position,
                "Use d/dx f(x,y) for a partial derivative.",
            )
        body = sp.diff(function._body, sp.Symbol(function.parameters[0]), primes)
        return FunctionValue(function.parameters, body)


def _rename_bound_variables(expression: sp.Expr) -> sp.Expr:
    # Symbol.as_dummy() renames the free symbol itself; only compound expressions
    # use Basic.as_dummy() to rename their internally bound variables.
    return expression if isinstance(expression, sp.Symbol) else expression.as_dummy()
