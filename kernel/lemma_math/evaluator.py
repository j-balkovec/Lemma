"""Translate syntax values to SymPy against an explicitly supplied environment."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import TypeAlias

import sympy as sp

from .ast import Binary, Call, Expr, Group, Name, Negative, Number
from .errors import fail
from .lexer import KEYWORDS


@dataclass(frozen=True, slots=True)
class Function:
    """A captured function body with symbolic local parameters."""

    parameters: tuple[sp.Symbol, ...]
    body: sp.Expr


Environment: TypeAlias = Mapping[str, sp.Expr | Function]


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
            environment[name.name] = sp.Symbol(name.name)
        return Evaluator(environment)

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
            case Name():
                return self._name(node)
            case Call():
                return self._call(node)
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

    def _name(self, node: Name) -> sp.Expr:
        if node.name == "N":
            fail(
                "Numeric approximation needs an argument.",
                node.position,
                "Use N(expr), such as N(pi).",
            )
        if node.name in self._environment:
            value = self._environment[node.name]
            if isinstance(value, Function):
                fail(
                    "A function needs arguments.",
                    node.position,
                    f"Call {node.name}(x).",
                )
            return value
        if builtin(node.name) is not None:
            fail("A function needs arguments.", node.position, f"Call {node.name}(x).")
        value = constant(node.name)
        if value is not None:
            return value
        self._check_joined_name(node)
        return sp.Symbol(node.name)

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
        function = self._environment.get(node.name)
        if not isinstance(function, Function):
            operation = (
                builtin(node.name) if node.name not in self._environment else None
            )
            if operation is None:
                fail(
                    f"{node.name!r} is not a defined function.",
                    node.position,
                    f"For multiplication write {node.name} {node.argument_source} or "
                    f"{node.name}*{node.argument_source}; otherwise define the function first.",
                )
            parameter = sp.Dummy("argument")
            function = Function((parameter,), operation(parameter))
        if len(node.arguments) != len(function.parameters):
            fail(
                "Incorrect number of function arguments.",
                node.position,
                f"Call {node.name} with {len(function.parameters)} argument(s).",
            )
        body = function.body
        if node.primes:
            if len(function.parameters) != 1:
                fail(
                    "Primes on a multi-variable function are ambiguous.",
                    node.position,
                    "Use d/dx f(x,y) for a partial derivative.",
                )
            body = sp.diff(body, function.parameters[0], node.primes)
        arguments = tuple(self.expression(argument) for argument in node.arguments)
        return body.xreplace(dict(zip(function.parameters, arguments, strict=True)))
