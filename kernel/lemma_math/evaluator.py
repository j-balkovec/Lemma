"""Translate syntax values to SymPy against an explicitly supplied environment."""

from collections.abc import Callable, Mapping
from typing import TypeAlias

import sympy as sp

from .ast import (
    Binary,
    BooleanLiteral,
    Call,
    Comparison,
    Expr,
    FunctionReference,
    Group,
    Index,
    ListLiteral,
    Logical,
    LogicalNot,
    Name,
    Negative,
    Number,
    OperationExpr,
    PiecewiseExpr,
    PlotExpr,
    Position,
    Span,
    Substitute,
)
from .conditions import (
    compare,
    replace_predicate,
    replace_scalar,
    require_unconditional,
)
from .diagnostics import allocation_error, call_span, invalid_arguments
from .errors import InputError, fail
from .lexer import KEYWORDS
from .operations import evaluate_operation
from .results import RelatedSpan
from .structured import (
    MAX_ENTRIES,
    STRUCTURED_NAMES,
    binary_value,
    index_value,
    map_scalars,
    structured_call,
)
from .templates import calculus_parameters, protect_arguments
from .values import (
    ArgumentValue,
    BindingValue,
    BooleanValue,
    FunctionTemplate,
    FunctionValue,
    ListValue,
    MathValue,
    PlotValue,
    ScalarValue,
)

Environment: TypeAlias = Mapping[str, BindingValue]


def validate_variable(name: Name) -> None:
    """Reject reserved syntax and constants until constant shadowing is specified."""
    if (
        constant(name.name) is not None
        or name.name in KEYWORDS | STRUCTURED_NAMES
        or name.name in {"N", "plot"}
    ):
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
    """Evaluate immutable mathematical values against an explicit lexical environment."""

    def __init__(
        self,
        environment: Environment,
        symbols: Mapping[str, sp.Symbol] | None = None,
        *,
        source: str = "",
        document_id: str | None = None,
        revision: str | None = None,
    ) -> None:
        self._environment = environment
        self._symbols = dict(symbols or {})
        self._source = source
        self._document_id = document_id
        self._revision = revision

    def symbol_for(self, name: str) -> sp.Symbol:
        """Resolve a formal calculus variable, preserving hygienic function slots."""
        return self._symbols.get(name, sp.Symbol(name))

    def with_variables(self, names: tuple[Name, ...]) -> "Evaluator":
        """Bind scalar formal variables without mutating outer values."""
        environment = dict(self._environment)
        for name in names:
            validate_variable(name)
            environment[name.name] = ScalarValue(self.symbol_for(name.name))
        return Evaluator(
            environment,
            self._symbols,
            source=self._source,
            document_id=self._document_id,
            revision=self._revision,
        )

    def value(self, node: Expr) -> BindingValue:
        """Evaluate scalar, collection, or function syntax into an immutable value."""
        match node:
            case BooleanLiteral(value, _):
                return BooleanValue(sp.true if value else sp.false)
            case Comparison(_, left, right, _):
                return compare(node, self.expression(left), self.expression(right))
            case LogicalNot(operand, _):
                return BooleanValue(sp.Not(self.predicate(operand)._expression))
            case Logical(operator, left, right, _):
                first = self.predicate(left)
                if (operator == "and" and first.truth is False) or (
                    operator == "or" and first.truth is True
                ):
                    return first
                second = self.predicate(right)
                operation = sp.And if operator == "and" else sp.Or
                return BooleanValue(operation(first._expression, second._expression))
            case PiecewiseExpr():
                return self._piecewise(node)
            case Number(text, _):
                result: BindingValue = ScalarValue(sp.Rational(text))
            case Name():
                result = self._name(node)
            case FunctionReference(name, primes, position):
                function = self._name(Name(name, position))
                if not isinstance(function, FunctionValue):
                    fail(
                        "A derivative function requires a defined function.",
                        position,
                        f"Define {name}(x) first, then use {name}' or {name}'(x).",
                    )
                result = self._differentiate(function, primes, position)
            case Group(operand, _):
                result = self.value(operand)
            case Negative(operand, position):
                zero = Number("0", position)
                result = binary_value(
                    "-",
                    ScalarValue(sp.Integer(0)),
                    self.math_value(operand),
                    Binary("-", zero, operand, position),
                )
            case Binary(operator, left, right, _):
                result = binary_value(
                    operator, self.math_value(left), self.math_value(right), node
                )
            case ListLiteral(elements, _):
                if len(elements) > MAX_ENTRIES:
                    allocation_error(len(elements), node)
                result = ListValue(
                    tuple(self.math_value(element) for element in elements)
                )
            case Index(base, indices, _):
                result = index_value(
                    self.math_value(base),
                    tuple(self.math_value(index) for index in indices),
                    node,
                )
            case Call():
                result = self._call(node)
            case OperationExpr(operation, _):
                result = evaluate_operation(operation, self)
            case Substitute():
                result = self._substitute(node)
            case PlotExpr():
                from .plot_capture import capture_plot

                result = capture_plot(
                    node,
                    self,
                    source=self._source,
                    document_id=self._document_id,
                    revision=self._revision,
                )
            case _:
                raise AssertionError(f"Unhandled expression: {node!r}")
        if not isinstance(result, (FunctionValue, PlotValue, BooleanValue)):
            _validate_math(
                result,
                node.position,
                call_span(node) if isinstance(node, Call) else None,
            )
        return result

    def math_value(self, node: Expr) -> MathValue:
        """Require a mathematical value, excluding a function object."""
        value = self.value(node)
        if isinstance(value, BooleanValue):
            fail(
                "A Boolean value cannot be used as a mathematical operand.",
                node.position,
                "Use predicates as conditions; use scalar expressions for arithmetic, collections and plots.",
                span=node.span,
            )
        if isinstance(value, PlotValue):
            fail(
                "A plot cannot be used as a mathematical operand.",
                node.position,
                "Use the plot as a top-level result or alias; compute with its original expression instead.",
                span=node.span,
            )
        if isinstance(value, FunctionValue):
            name = node.name if isinstance(node, (Name, FunctionReference)) else "f"
            fail(
                "A function cannot be used as a scalar.",
                node.position,
                f"Call {name}(x), or store the function with g = {name}.",
            )
        return value

    def predicate(self, node: Expr) -> BooleanValue:
        """Require an explicit predicate without numeric or symbolic truth coercion."""
        value = self.value(node)
        if not isinstance(value, BooleanValue):
            fail(
                "A Boolean condition is required.",
                node.position,
                "Use true, false, or a comparison such as x>0.",
                span=node.span,
            )
        return value

    def argument(self, node: Expr) -> ArgumentValue:
        """Permit explicit predicates in template arguments while preserving math guards."""
        value = self.value(node)
        if isinstance(value, (FunctionValue, PlotValue)):
            return self.math_value(node)
        return value

    def _piecewise(self, node: PiecewiseExpr) -> ScalarValue:
        branches: list[tuple[sp.Expr, sp.Basic]] = []
        for expression, condition in node.branches:
            predicate = self.predicate(condition)
            if predicate.truth is False:
                continue
            value = self.expression(expression)
            if predicate.truth is True:
                if not branches:
                    return ScalarValue(value)
                branches.append((value, sp.true))
                break
            branches.append((value, predicate._expression))
        else:
            fallback = self.expression(node.fallback)
            if not branches:
                return ScalarValue(fallback)
            branches.append((fallback, sp.true))
        return ScalarValue(sp.Piecewise(*branches))

    def expression(self, node: Expr) -> sp.Expr:
        """Require a scalar backend expression for a scalar-only argument."""
        value = self.math_value(node)
        if not isinstance(value, ScalarValue):
            fail(
                "A scalar expression is required.",
                node.position,
                "Use a scalar value; this argument cannot be a collection.",
                span=node.span,
            )
        return value._expression

    def _name(self, node: Name) -> BindingValue:
        if node.name == "piecewise":
            fail(
                "Piecewise needs branches and a fallback.",
                node.position,
                "Use piecewise(value, condition, fallback).",
                span=node.span,
            )
        if node.name == "plot":
            fail(
                "Plotting needs an argument.",
                node.position,
                "Use plot(expr), or plot(expr,x,lower,upper).",
                span=node.span,
            )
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
        for index in range(1, len(node.name)):
            left, right = node.name[:index], node.name[index:]
            if left in self._environment and right in self._environment:
                fail(
                    "A joined name is ambiguous with existing definitions.",
                    node.position,
                    f"Write {left} {right} for multiplication, or define {node.name} explicitly.",
                )
        return ScalarValue(sp.Symbol(node.name))

    def _call(self, node: Call) -> ArgumentValue:
        if node.name in STRUCTURED_NAMES and node.primes:
            fail(
                "Primes on structured built-ins are not supported.",
                node.position,
                "Define f(t) with a scalar parameter, then use f'(t).",
                span=call_span(node),
            )
        if node.name == "map":
            return self._map_call(node)
        if node.name in STRUCTURED_NAMES:
            return structured_call(
                node.name, tuple(self.math_value(arg) for arg in node.arguments), node
            )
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
            return map_scalars(
                self.math_value(node.arguments[0]),
                lambda scalar: ScalarValue(scalar._expression.evalf()),
            )
        operation = builtin(node.name) if node.name not in self._environment else None
        if operation is not None and not node.primes and len(node.arguments) == 1:
            argument = self.math_value(node.arguments[0])
            if not isinstance(argument, ListValue):
                return map_scalars(
                    argument, lambda scalar: ScalarValue(operation(scalar._expression))
                )
        function = self._name(Name(node.name, node.position))
        if not isinstance(function, FunctionValue):
            fail(
                f"{node.name!r} is not a defined function.",
                node.position,
                f"For multiplication write {node.name} {node.argument_source} or {node.name}*{node.argument_source}; otherwise define the function first.",
            )
        if node.primes:
            function = self._differentiate(function, node.primes, node.position)
        return self.apply_function(
            function, tuple(self.argument(arg) for arg in node.arguments), node
        )

    def apply_function(
        self, function: FunctionValue, arguments: tuple[ArgumentValue, ...], node: Call
    ) -> ArgumentValue:
        """Apply captured functions without replacing scalar symbols by arrays."""
        if len(arguments) != len(function.parameters):
            fail(
                "Incorrect number of function arguments.",
                node.position,
                f"Call {node.name} with {len(function.parameters)} argument(s).",
                span=call_span(node),
            )
        if isinstance(function._body, FunctionTemplate):
            return self._apply_template(function, arguments, node)
        if any(not isinstance(argument, ScalarValue) for argument in arguments):
            invalid_arguments(
                node.name,
                f"scalar arguments, map({node.name}, value), or an explicitly structured function",
                node,
            )
        substitutions = {
            sp.Symbol(name): argument._expression
            for name, argument in zip(function.parameters, arguments, strict=True)
            if isinstance(argument, ScalarValue)
        }
        return ScalarValue(
            _rename_bound_variables(function._body).xreplace(substitutions)
        )

    def _apply_template(
        self, function: FunctionValue, arguments: tuple[ArgumentValue, ...], node: Call
    ) -> ArgumentValue:
        template = function._body
        assert isinstance(template, FunctionTemplate)
        environment = dict(template.captures)
        held = calculus_parameters(template, function.parameters)
        symbols: dict[str, sp.Symbol] = {}
        protected, substitutions = protect_arguments(arguments)
        for name, argument, safe_argument in zip(
            function.parameters, arguments, protected, strict=True
        ):
            if name in held:
                if not isinstance(argument, ScalarValue):
                    invalid_arguments(
                        node.name,
                        "scalar calculus parameters; vector Jacobians are not supported",
                        node,
                    )
                symbol = sp.Dummy(name)
                symbols[name] = symbol
                substitutions[symbol] = argument._expression
                environment[name] = ScalarValue(symbol)
            else:
                environment[name] = safe_argument
        local = Evaluator(environment, symbols)
        try:
            value = local.argument(template.expression)
            if isinstance(value, BooleanValue):
                if template.derivatives:
                    fail(
                        "A Boolean function cannot be differentiated.",
                        node.position,
                        "Differentiate a scalar-valued function instead.",
                        span=call_span(node),
                    )
                return replace_predicate(value, substitutions, node)
            for name in template.derivatives:

                def derivative(
                    scalar: ScalarValue, variable: sp.Symbol = symbols[name]
                ) -> ScalarValue:
                    require_unconditional(
                        scalar._expression, template.expression.position
                    )
                    return ScalarValue(sp.diff(scalar._expression, variable))

                value = map_scalars(
                    value,
                    derivative,
                )
            return map_scalars(
                value,
                lambda scalar: ScalarValue(
                    replace_scalar(
                        _rename_bound_variables(scalar._expression), substitutions, node
                    )
                ),
            )
        except InputError as error:
            original = error.error
            body_span = Span(
                Position(original.line, original.column),
                Position(
                    original.end_line or original.line,
                    original.end_column or original.column + 1,
                ),
            )
            fail(
                original.message,
                node.position,
                original.suggestion,
                span=call_span(node),
                related=(RelatedSpan("Function body", body_span), *original.related),
            )

    def _map_call(self, node: Call) -> MathValue:
        if len(node.arguments) != 2:
            invalid_arguments("map", "map(f, value)", node)
        function = self.value(node.arguments[0])
        if not isinstance(function, FunctionValue) or len(function.parameters) != 1:
            invalid_arguments(
                "map", "map(f, value) with a one-parameter function", node
            )
        value = self.math_value(node.arguments[1])
        if isinstance(value, ScalarValue):
            invalid_arguments(
                "map", "map(f, value) with a list, vector, or matrix", node
            )

        def apply(scalar: ScalarValue) -> ScalarValue:
            result = self.apply_function(function, (scalar,), node)
            if not isinstance(result, ScalarValue):
                invalid_arguments("map", "a function returning scalar entries", node)
            return result

        return map_scalars(value, apply)

    def _substitute(self, node: Substitute) -> ArgumentValue:
        local = self.with_variables(tuple(binding.target for binding in node.bindings))
        expression = local.argument(node.expression)
        replacements = {
            self.symbol_for(binding.target.name): self.expression(binding.expression)
            for binding in node.bindings
        }
        if isinstance(expression, BooleanValue):
            return replace_predicate(expression, replacements, node, simultaneous=True)
        return map_scalars(
            expression,
            lambda scalar: ScalarValue(
                replace_scalar(
                    _rename_bound_variables(scalar._expression),
                    replacements,
                    node,
                    simultaneous=True,
                )
            ),
        )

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
        if isinstance(function._body, FunctionTemplate):
            from dataclasses import replace

            template = replace(
                function._body,
                derivatives=(
                    *function._body.derivatives,
                    *((function.parameters[0],) * primes),
                ),
            )
            return FunctionValue(function.parameters, template)
        return FunctionValue(
            function.parameters,
            _differentiate_body(
                function._body, function.parameters[0], primes, position
            ),
        )


def _differentiate_body(
    body: sp.Expr, parameter: str, primes: int, position: Position
) -> sp.Expr:
    require_unconditional(body, position)
    return sp.diff(body, sp.Symbol(parameter), primes)


def _rename_bound_variables(expression: sp.Expr) -> sp.Expr:
    # Symbol.as_dummy() renames free symbols too; compound expressions only rename binders.
    return expression if isinstance(expression, sp.Symbol) else expression.as_dummy()


def _validate_math(
    value: MathValue, position: Position, span: Span | None = None
) -> None:
    from .values import MatrixValue, VectorValue

    if isinstance(value, ScalarValue):
        if value._expression.has(sp.nan, sp.zoo):
            fail(
                "The expression is undefined.",
                position,
                "Check the function domain and remove undefined arithmetic.",
                span=span,
            )
    elif isinstance(value, ListValue):
        for item in value.items:
            _validate_math(item, position, span)
    elif isinstance(value, VectorValue):
        for item in value.entries:
            _validate_math(item, position, span)
    elif isinstance(value, MatrixValue):
        for row in value.rows:
            for item in row:
                _validate_math(item, position, span)
