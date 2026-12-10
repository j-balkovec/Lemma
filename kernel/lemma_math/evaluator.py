"""Translate syntax values to SymPy against an explicitly supplied environment."""

from collections.abc import Callable, Mapping
from typing import TypeAlias

import sympy as sp

from .assumptions import (
    cas_symbol_names,
    erased_denominators,
    guarded,
    guarded_cases,
    map_operand,
    normalize,
    scope_symbols,
    scoped,
    select_case,
    split,
)
from .assumptions import substitute as substitute_assumptions
from .ast import (
    AssumingExpr,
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
    Position,
    Span,
    Substitute,
)
from .conditions import (
    compare,
    require_unconditional,
)
from .diagnostics import allocation_error, call_span, invalid_arguments
from .errors import InputError, fail
from .lexer import KEYWORDS
from .operations import evaluate_operation
from .quantities import arithmetic as quantity_arithmetic
from .quantities import exact as quantity_exact
from .quantities import make as make_quantity
from .quantities import unit as quantity_unit
from .results import RelatedSpan
from .structured import (
    MAX_ENTRIES,
    STRUCTURED_NAMES,
    binary_value,
    index_value,
    map_scalars,
    structured_call,
)
from .structured_indexing import exact_index, expression_span
from .templates import calculus_parameters, protect_arguments
from .values import (
    ArgumentValue,
    BindingValue,
    BooleanValue,
    CaseBranch,
    CaseSplitValue,
    ConditionalValue,
    DomainAssumption,
    FunctionTemplate,
    FunctionValue,
    ListValue,
    MathValue,
    OperandValue,
    QuantityValue,
    ScalarValue,
    SolutionPoint,
    SolutionSetValue,
)
from .vocabulary import COMMAND_SPELLINGS, DECLARATION_WORDS

Environment: TypeAlias = Mapping[str, BindingValue]


def validate_variable(name: Name) -> None:
    """Reject reserved syntax and constants until constant shadowing is specified."""
    if (
        constant(name.name) is not None
        or name.name
        in KEYWORDS | STRUCTURED_NAMES | DECLARATION_WORDS | {"where", "Log"}
        or builtin(name.name) is not None
    ):
        fail(
            f"{name.name!r} is reserved.",
            name.position,
            "Choose a different name; built-in names and constants are reserved.",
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
        case "infinity":
            return sp.oo
    return None


def builtin(name: str) -> Callable[[sp.Expr], sp.Expr] | None:
    """Resolve supported unary functions without evaluating arbitrary source."""
    functions: dict[str, Callable[[sp.Expr], sp.Expr]] = {
        "Sin": sp.sin,
        "Cos": sp.cos,
        "Tan": sp.tan,
        "Asin": sp.asin,
        "Acos": sp.acos,
        "Atan": sp.atan,
        "Exp": sp.exp,
        "Ln": sp.log,
        "Sqrt": sp.sqrt,
        "Abs": sp.Abs,
    }
    return functions.get(name)


class Evaluator:
    """Evaluate immutable mathematical values against an explicit lexical environment."""

    def __init__(
        self,
        environment: Environment,
        symbols: Mapping[str, sp.Symbol] | None = None,
        *,
        scope: Mapping[sp.Symbol, sp.Symbol] | None = None,
    ) -> None:
        self._environment = environment
        self._symbols = dict(symbols or {})
        self._scope = dict(scope or {})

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
            scope={
                symbol: temporary
                for symbol, temporary in self._scope.items()
                if symbol
                not in {
                    identity
                    for name in names
                    for identity in (sp.Symbol(name.name), self.symbol_for(name.name))
                }
            },
        )

    def bind(self, name: str, value: BindingValue) -> "Evaluator":
        """Add one local binding without mutating this evaluator."""
        environment = dict(self._environment)
        environment[name] = value
        return Evaluator(environment, self._symbols, scope=self._scope)

    def value(self, node: Expr) -> BindingValue:
        """Evaluate a value and refine its free symbols only inside a local scope."""
        return scoped(self._value(node), self._scope, node)

    def _value(self, node: Expr) -> BindingValue:
        """Evaluate scalar, collection, or function syntax into an immutable value."""
        match node:
            case AssumingExpr():
                return self._assuming(node)
            case BooleanLiteral(literal, _):
                return BooleanValue(sp.true if literal else sp.false)
            case Comparison(_, left, right, _):
                first, first_facts = self._scalar_operand(left)
                second, second_facts = self._scalar_operand(right)
                return guarded(
                    compare(node, first, second), (*first_facts, *second_facts), node
                )
            case LogicalNot(operand, _):
                predicate, facts = self._boolean_operand(operand)
                return guarded(BooleanValue(sp.Not(predicate._expression)), facts, node)
            case Logical(operator, left, right, _):
                first, facts = self._boolean_operand(left)
                if (operator == "and" and first.truth is False) or (
                    operator == "or" and first.truth is True
                ):
                    return guarded(first, facts, node)
                second, more = self._boolean_operand(right)
                operation = sp.And if operator == "and" else sp.Or
                return guarded(
                    BooleanValue(operation(first._expression, second._expression)),
                    (*facts, *more),
                    node,
                )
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
                original = self.value(operand)
                if isinstance(original, QuantityValue):
                    result = quantity_arithmetic(
                        "*", ScalarValue(sp.Integer(-1)), original, node
                    )
                else:
                    value, facts = self._evaluated_math_operand(original, operand)
                    result = guarded(
                        binary_value(
                            "-",
                            ScalarValue(sp.Integer(0)),
                            value,
                            Binary("-", zero, operand, position),
                        ),
                        facts,
                        node,
                    )
            case Binary(operator, left, right, _):
                first_value = self.value(left)
                if isinstance(first_value, QuantityValue):
                    result = self._quantity_binary(
                        operator, first_value, self.value(right), node
                    )
                elif isinstance(first_value, CaseSplitValue):
                    result = _case_arithmetic(
                        operator, first_value, self.value(right), node, True
                    )
                else:
                    first, first_facts = self._evaluated_math_operand(first_value, left)
                    second_value = self.value(right)
                    if isinstance(second_value, QuantityValue):
                        result = self._quantity_binary(
                            operator, first_value, second_value, node
                        )
                    elif isinstance(second_value, CaseSplitValue):
                        result = _case_arithmetic(
                            operator, second_value, first_value, node, False
                        )
                    else:
                        second, second_facts = self._evaluated_math_operand(
                            second_value, right
                        )
                        result = guarded(
                            binary_value(operator, first, second, node),
                            (*first_facts, *second_facts),
                            node,
                        )
            case ListLiteral(elements, _):
                if len(elements) > MAX_ENTRIES:
                    allocation_error(len(elements), node)
                result = ListValue(
                    tuple(self.math_value(element) for element in elements)
                )
            case Index(base, indices, _):
                container = self.value(base)
                if isinstance(container, (SolutionSetValue, SolutionPoint)):
                    return self._solution_index(container, indices, node)
                value, facts = self._math_operand(base)
                evaluated_indices = tuple(
                    self._math_operand(index) for index in indices
                )
                result = guarded(
                    index_value(
                        value, tuple(index for index, _ in evaluated_indices), node
                    ),
                    (
                        *facts,
                        *(
                            fact
                            for _, requirements in evaluated_indices
                            for fact in requirements
                        ),
                    ),
                    node,
                )
            case Call():
                result = self._call(node)
            case OperationExpr(operation, _):
                result = evaluate_operation(operation, self)
            case Substitute():
                result = self._substitute(node)
            case _:
                raise AssertionError(f"Unhandled expression: {node!r}")
        if isinstance(result, (SolutionSetValue, SolutionPoint, QuantityValue)):
            pass
        elif isinstance(result, CaseSplitValue):
            for branch in result.branches:
                _validate_math(branch.value, node.position, node.span)
        elif isinstance(result, ConditionalValue):
            if not isinstance(result.value, BooleanValue):
                _validate_math(result.value, node.position, node.span)
        elif not isinstance(result, (FunctionValue, BooleanValue)):
            _validate_math(
                result,
                node.position,
                call_span(node) if isinstance(node, Call) else None,
            )
        return result

    def math_value(self, node: Expr) -> MathValue:
        """Require a mathematical value, excluding a function object."""
        value = _without_cases(self.value(node), node)
        if isinstance(value, ConditionalValue):
            fail(
                "This operation does not support conditional values yet.",
                node.position,
                "Substitute values satisfying all requirements first, or use a supported scalar operation.",
                span=node.span,
            )
        if isinstance(value, BooleanValue):
            fail(
                "A Boolean value cannot be used as a mathematical operand.",
                node.position,
                "Use predicates as conditions; use scalar expressions for arithmetic and collections.",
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

    def argument(self, node: Expr) -> OperandValue:
        """Permit explicit predicates in template arguments while preserving math guards."""
        value = _without_cases(self.value(node), node)
        if isinstance(value, FunctionValue):
            return self.math_value(node)
        return value

    def _math_operand(
        self, node: Expr
    ) -> tuple[MathValue, tuple[DomainAssumption, ...]]:
        return self._evaluated_math_operand(self.value(node), node)

    def _evaluated_math_operand(
        self, evaluated: BindingValue, node: Expr
    ) -> tuple[MathValue, tuple[DomainAssumption, ...]]:
        value = _without_cases(evaluated, node)
        if isinstance(value, FunctionValue):
            value = self.math_value(node)
        value, facts = split(value)
        if isinstance(value, BooleanValue):
            fail(
                "A Boolean value cannot be used as a mathematical operand.",
                node.position,
                "Use predicates as conditions; use scalar expressions for arithmetic and collections.",
                span=node.span,
            )
        return value, facts

    def scalar_operand(
        self, node: Expr
    ) -> tuple[sp.Expr, tuple[DomainAssumption, ...]]:
        """Require a scalar and expose its retained requirements separately."""
        return self._scalar_operand(node)

    def is_bound(self, name: str) -> bool:
        """Whether a name has a binding in this lexical environment."""
        return name in self._environment

    def _scalar_operand(
        self, node: Expr
    ) -> tuple[sp.Expr, tuple[DomainAssumption, ...]]:
        value, facts = self._math_operand(node)
        if not isinstance(value, ScalarValue):
            fail(
                "A scalar expression is required.",
                node.position,
                "Use a scalar value; this argument cannot be a collection.",
                span=node.span,
            )
        return value._expression, facts

    def _boolean_operand(
        self, node: Expr
    ) -> tuple[BooleanValue, tuple[DomainAssumption, ...]]:
        value, facts = split(self.argument(node))
        if not isinstance(value, BooleanValue):
            fail(
                "A Boolean condition is required.",
                node.position,
                "Use true, false, or a comparison such as x>0.",
                span=node.span,
            )
        return value, facts

    def _assuming(self, node: AssumingExpr) -> OperandValue:
        facts: list[DomainAssumption] = []
        for declaration in node.declarations:
            expression, inherited = self._scalar_operand(declaration.target)
            facts.extend(inherited)
            facts.append(DomainAssumption(declaration.property, expression))
        remaining = normalize(tuple(facts), node)
        symbols = scope_symbols(remaining, node)
        combined = {
            original: symbols.get(temporary, temporary)
            for original, temporary in self._scope.items()
        }
        combined.update(symbols)
        local = Evaluator(
            self._environment,
            self._symbols,
            scope=combined,
        )
        try:
            value = local.argument(node.expression)
            if not isinstance(split(value)[0], (ScalarValue, BooleanValue)):
                fail(
                    "Assumption scopes require a scalar or Boolean result.",
                    node.position,
                    "Put the scope on individual scalar expressions, not a collection or function.",
                    span=node.span,
                )
            value = map_operand(
                value,
                lambda expression: expression.xreplace(
                    {temporary: original for original, temporary in symbols.items()}
                ),
                node,
            )
        except InputError as error:
            from dataclasses import replace

            message, suggestion = error.error.message, error.error.suggestion
            for original, temporary in symbols.items():
                for spelling in (str(temporary), temporary.name):
                    message = message.replace(spelling, str(original))
                    suggestion = suggestion.replace(spelling, str(original))
            raise InputError(
                replace(error.error, message=message, suggestion=suggestion)
            ) from None
        return guarded(value, remaining, node)

    def _piecewise(self, node: PiecewiseExpr) -> OperandValue:
        branches: list[tuple[sp.Expr, sp.Basic]] = []
        facts: list[DomainAssumption] = []
        for expression, condition in node.branches:
            predicate, conditions = self._boolean_operand(condition)
            facts.extend(conditions)
            if predicate.truth is False:
                continue
            value, conditions = self._scalar_operand(expression)
            facts.extend(conditions)
            if predicate.truth is True:
                if not branches:
                    return guarded(ScalarValue(value), tuple(facts), node)
                branches.append((value, sp.true))
                break
            branches.append((value, predicate._expression))
        else:
            fallback, conditions = self._scalar_operand(node.fallback)
            facts.extend(conditions)
            if not branches:
                return guarded(ScalarValue(fallback), tuple(facts), node)
            branches.append((fallback, sp.true))
        return guarded(ScalarValue(sp.Piecewise(*branches)), tuple(facts), node)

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
        if node.name == "Log" and "Log" not in self._environment:
            fail(
                "Log needs a base.",
                node.position,
                "Write Ln(x) for the natural logarithm, or Log(x, b) for base b.",
                span=node.span,
            )
        if node.name == "Piecewise":
            fail(
                "Piecewise needs branches and a fallback.",
                node.position,
                "Use Piecewise(value, condition, fallback).",
                span=node.span,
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

    def _call(self, node: Call) -> OperandValue | CaseSplitValue | QuantityValue:
        if node.name in {"Quantity", "InUnit"}:
            return self._quantity_call(node)
        if node.name in STRUCTURED_NAMES and node.primes:
            fail(
                "Primes on structured built-ins are not supported.",
                node.position,
                "Define f(t) with a scalar parameter, then use f'(t).",
                span=call_span(node),
            )
        if node.name == "Map":
            return self._map_call(node)
        if node.name in STRUCTURED_NAMES:
            arguments = tuple(self._math_operand(arg) for arg in node.arguments)
            result = structured_call(
                node.name.lower(), tuple(value for value, _ in arguments), node
            )
            inherited = tuple(fact for _, facts in arguments for fact in facts)
            if isinstance(result, CaseSplitValue):
                return guarded_cases(result, inherited, node)
            return guarded(result, inherited, node)
        if node.name == "Log" and "Log" not in self._environment:
            return self._logarithm(node)
        operation = builtin(node.name) if node.name not in self._environment else None
        if operation is not None and not node.primes and len(node.arguments) == 1:
            argument, facts = self._math_operand(node.arguments[0])
            if not isinstance(argument, ListValue):
                return guarded(
                    map_scalars(
                        argument,
                        lambda scalar: ScalarValue(operation(scalar._expression)),
                    ),
                    facts,
                    node,
                )
        if node.name in DECLARATION_WORDS and node.name not in self._environment:
            fail(
                f"'{node.name}' is a declaration word.",
                node.position,
                f"Use {node.name}(x) inside Assuming(...) or a Solve variable list.",
                span=call_span(node),
            )
        function = self._name(Name(node.name, node.position))
        if not isinstance(function, FunctionValue):
            command = COMMAND_SPELLINGS.get(node.name)
            fail(
                f"{node.name!r} is not a defined function.",
                node.position,
                f"Did you mean {command}{node.argument_source}? Built-in commands are capitalized."
                if command
                else f"For multiplication write {node.name} {node.argument_source} or {node.name}*{node.argument_source}; otherwise define the function first.",
            )
        if node.primes:
            function = self._differentiate(function, node.primes, node.position)
        return self.apply_function(
            function, tuple(self.argument(arg) for arg in node.arguments), node
        )

    def _quantity_binary(
        self, operator: str, left: BindingValue, right: BindingValue, node: Binary
    ) -> ScalarValue | QuantityValue:
        if not isinstance(left, (ScalarValue, QuantityValue)) or not isinstance(
            right, (ScalarValue, QuantityValue)
        ):
            fail(
                "This operation does not support quantities.",
                node.position,
                "Use exact rational scalars or compatible quantities.",
                span=node.span,
            )
        return quantity_arithmetic(operator, left, right, node)

    def _quantity_call(self, node: Call) -> ScalarValue | QuantityValue:
        if node.primes or len(node.arguments) != 2:
            invalid_arguments(node.name, f"{node.name}(value, unit)", node)
        value_node, unit_node = node.arguments
        factor, dims = quantity_unit(unit_node)
        if node.name == "Quantity":
            magnitude, facts = self._math_operand(value_node)
            if facts or not isinstance(magnitude, ScalarValue):
                fail(
                    "A quantity requires an unconditional exact scalar.",
                    value_node.position,
                    "Use an exact rational scalar without retained requirements.",
                    span=value_node.span,
                )
            return make_quantity(
                quantity_exact(magnitude, value_node) * factor, dims, node
            )
        value = self.value(value_node)
        if isinstance(value, QuantityValue):
            if value.dimensions != dims:
                fail(
                    "Quantity dimensions do not match.",
                    unit_node.position,
                    "Choose a compatible conversion unit.",
                    span=unit_node.span,
                )
            return ScalarValue(
                quantity_exact(ScalarValue(value.magnitude / factor), node)
            )
        if isinstance(value, ScalarValue) and not any(dims):
            return ScalarValue(quantity_exact(value, value_node) / factor)
        fail(
            "Quantity dimensions do not match.",
            value_node.position,
            "Convert a quantity to a unit with matching dimensions.",
            span=value_node.span,
        )

    def _logarithm(self, node: Call) -> OperandValue:
        """Log(x, b) is the base-b logarithm; Ln is the only natural logarithm."""
        if node.primes or len(node.arguments) != 2:
            fail(
                "Log needs a base.",
                node.position,
                "Write Ln(x) for the natural logarithm, or Log(x, b) for base b.",
                span=call_span(node),
            )
        argument, facts = self._math_operand(node.arguments[0])
        base, more = self._scalar_operand(node.arguments[1])
        if isinstance(argument, ListValue):
            invalid_arguments(
                "Log", "Log(x, b) with a scalar, vector or matrix x", node
            )
        return guarded(
            map_scalars(
                argument,
                lambda scalar: ScalarValue(sp.log(scalar._expression, base)),
            ),
            (*facts, *more),
            node,
        )

    def apply_function(
        self, function: FunctionValue, arguments: tuple[OperandValue, ...], node: Call
    ) -> OperandValue:
        """Lift explicit argument requirements through an immutable captured function."""
        unpacked = tuple(split(argument) for argument in arguments)
        result = self._apply_function(
            function, tuple(value for value, _ in unpacked), node
        )
        return guarded(
            result, tuple(fact for _, facts in unpacked for fact in facts), node
        )

    def _apply_function(
        self, function: FunctionValue, arguments: tuple[ArgumentValue, ...], node: Call
    ) -> OperandValue:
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
                f"scalar arguments, Map({node.name}, value), or an explicitly structured function",
                node,
            )
        substitutions = {
            sp.Symbol(name): argument._expression
            for name, argument in zip(function.parameters, arguments, strict=True)
            if isinstance(argument, ScalarValue)
        }
        result = ScalarValue(
            _rename_bound_variables(function._body).xreplace(substitutions)
        )
        requirements = tuple(
            DomainAssumption(
                fact.property,
                fact._expression.xreplace(substitutions),
                fact.otherwise,
            )
            for fact in function.requirements
        )
        return guarded(
            result,
            (
                *requirements,
                *erased_denominators(substitutions.values(), result),
            ),
            node,
        )

    def _apply_template(
        self, function: FunctionValue, arguments: tuple[ArgumentValue, ...], node: Call
    ) -> OperandValue:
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
            payload, facts = split(value)
            if isinstance(payload, BooleanValue):
                if template.derivatives:
                    fail(
                        "A Boolean function cannot be differentiated.",
                        node.position,
                        "Differentiate a scalar-valued function instead.",
                        span=call_span(node),
                    )
                return substitute_assumptions(value, substitutions, node)
            if facts and template.derivatives:
                fail(
                    "Calculus of conditional values is not supported yet.",
                    node.position,
                    "Establish the requirements first, or differentiate an unconditional smooth expression.",
                    span=call_span(node),
                )
            value = payload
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
            renamed = map_scalars(
                value,
                lambda scalar: ScalarValue(_rename_bound_variables(scalar._expression)),
            )
            substituted = substitute_assumptions(
                guarded(renamed, facts, node), substitutions, node
            )
            return guarded(
                substituted,
                erased_denominators(
                    (
                        argument._expression
                        for argument in arguments
                        if isinstance(argument, ScalarValue)
                    ),
                    substituted,
                ),
                node,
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
            invalid_arguments("map", "Map(f, value)", node)
        function = self.value(node.arguments[0])
        if not isinstance(function, FunctionValue) or len(function.parameters) != 1:
            invalid_arguments(
                "map", "Map(f, value) with a one-parameter function", node
            )
        value = self.math_value(node.arguments[1])
        if isinstance(value, ScalarValue):
            invalid_arguments(
                "map", "Map(f, value) with a list, vector, or matrix", node
            )

        def apply(scalar: ScalarValue) -> ScalarValue:
            result = self.apply_function(function, (scalar,), node)
            if not isinstance(result, ScalarValue):
                invalid_arguments("map", "a function returning scalar entries", node)
            return result

        return map_scalars(value, apply)

    def _solution_index(
        self,
        container: SolutionSetValue | SolutionPoint,
        indices: tuple[Expr, ...],
        node: Index,
    ) -> BindingValue:
        """Select a solution, or a single-variable value, by one-based position."""
        size = (
            len(container.points)
            if isinstance(container, SolutionSetValue)
            else len(container.values)
        )
        if len(indices) != 1:
            fail(
                "A solution set takes one index.",
                node.position,
                "Write points[1] for the first solution.",
                span=node.span,
            )
        offset = exact_index(
            self.math_value(indices[0]), size, 1, expression_span(indices[0])
        )
        if isinstance(container, SolutionPoint):
            return guarded(container.values[offset], container.requirements, node)
        point = container.points[offset]
        if len(container.variables) == 1:
            return guarded(point[0], container.requirements, node)
        return SolutionPoint(container.variables, point, container.requirements)

    def _substitute(self, node: Substitute) -> OperandValue | CaseSplitValue:
        supplied: dict[str, tuple[sp.Expr, Expr]] = {}
        inherited: list[DomainAssumption] = []
        explicit = {binding.target.name for binding in node.bindings}
        for source in node.sources:
            point = self.value(source)
            if not isinstance(point, SolutionPoint):
                fail(
                    "At expects name=value bindings or one solution.",
                    source.position,
                    "Write bindings such as x=2, or pass one solution such as points[1].",
                    span=source.span,
                )
            inherited.extend(point.requirements)
            for variable, bound in zip(point.variables, point.values, strict=True):
                if variable in supplied or variable in explicit:
                    fail(
                        "Repeated substitution target.",
                        source.position,
                        f"Bind {variable} once; solutions and bindings are simultaneous.",
                        span=source.span,
                    )
                supplied[variable] = (bound._expression, source)
        targets = (
            *(binding.target for binding in node.bindings),
            *(
                Name(variable, origin.position)
                for variable, (_, origin) in supplied.items()
            ),
        )
        local = self.with_variables(targets)
        expression = local.value(node.expression)
        if isinstance(expression, FunctionValue):
            local.math_value(node.expression)
            raise AssertionError("math_value rejects functions")
        if isinstance(expression, (SolutionSetValue, SolutionPoint, QuantityValue)):
            _without_cases(expression, node.expression)
            raise AssertionError("solution values are rejected")
        replacements = {
            self.symbol_for(variable): bound
            for variable, (bound, _) in supplied.items()
        }
        present = cas_symbol_names(expression)
        for binding in node.bindings:
            if binding.target.name not in present:
                fail(
                    f"At binding {binding.target.name} does not occur in the expression.",
                    binding.target.position,
                    "Bind only variables of the expression; check the spelling.",
                    span=binding.target.span,
                )
            replacement, facts = self._scalar_operand(binding.expression)
            replacements[self.symbol_for(binding.target.name)] = replacement
            inherited.extend(facts)
        if isinstance(expression, CaseSplitValue):
            chosen = select_case(expression, replacements, node)
            if isinstance(chosen, CaseSplitValue):
                if inherited:
                    fail(
                        "A conditional substitution cannot refine a case split.",
                        node.position,
                        "Substitute values without their own requirements, or select a branch first.",
                        span=node.span,
                    )
                return chosen
            return guarded(chosen, tuple(inherited), node)
        payload, facts = split(expression)
        if isinstance(payload, BooleanValue):
            renamed: OperandValue = expression
        else:
            renamed = guarded(
                map_scalars(
                    payload,
                    lambda scalar: ScalarValue(
                        _rename_bound_variables(scalar._expression)
                    ),
                ),
                facts,
                node,
            )
        substituted = substitute_assumptions(
            renamed, replacements, node, simultaneous=True
        )
        return guarded(
            substituted,
            (*inherited, *erased_denominators(replacements.values(), substituted)),
            node,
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
            return FunctionValue(function.parameters, template, function.requirements)
        return FunctionValue(
            function.parameters,
            _differentiate_body(
                function._body, function.parameters[0], primes, position
            ),
            function.requirements,
        )


def _without_cases(value: BindingValue, node: Expr) -> OperandValue | FunctionValue:
    if isinstance(value, QuantityValue):
        fail(
            "This operation does not support quantities.",
            node.position,
            "Use dimensional arithmetic or explicitly convert with InUnit.",
            span=node.span,
        )
    if isinstance(value, SolutionSetValue):
        fail(
            "A solution set is not a mathematical value.",
            node.position,
            "Index it, as in points[1], and pass a solution to At(expr, points[1]).",
            span=node.span,
        )
    if isinstance(value, SolutionPoint):
        fail(
            "A solution is a set of bindings, not a mathematical value.",
            node.position,
            "Substitute it with At(expr, solution), or index a coordinate such as solution[1].",
            span=node.span,
        )
    if isinstance(value, CaseSplitValue):
        fail(
            "This operation does not accept a case split.",
            node.position,
            "Select a branch first with At(value, name=number); a case split is never resolved implicitly.",
            span=node.span,
        )
    return value


def _case_arithmetic(
    operator: str,
    cases: CaseSplitValue,
    other: BindingValue,
    node: Binary,
    cases_first: bool,
) -> CaseSplitValue:
    if (
        operator not in {"+", "-", "*"}
        or not isinstance(other, ScalarValue)
        or other._expression.is_number is not True
        or other._expression.is_finite is not True
        or other._expression.has(sp.Float)
        or any(not isinstance(branch.value, ScalarValue) for branch in cases.branches)
    ):
        _without_cases(cases, node)
        raise AssertionError("case split rejection must raise")
    branches = []
    for branch in cases.branches:
        assert isinstance(branch.value, ScalarValue)
        left, right = (branch.value, other) if cases_first else (other, branch.value)
        value = binary_value(operator, left, right, node)
        assert isinstance(value, ScalarValue)
        branches.append(CaseBranch(value, branch.condition))
    return CaseSplitValue(tuple(branches), cases.assumptions)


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
