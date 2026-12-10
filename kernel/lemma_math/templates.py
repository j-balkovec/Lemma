"""Definition-time capture and syntax inspection for shape-generic functions."""

from collections.abc import Iterator, Mapping
from dataclasses import fields, is_dataclass

import sympy as sp

from .ast import (
    AssumingExpr,
    Binary,
    BooleanLiteral,
    Call,
    Comparison,
    Derivative,
    DSolve,
    Expr,
    FunctionReference,
    Group,
    Index,
    Integral,
    Limit,
    ListLiteral,
    Logical,
    LogicalNot,
    Name,
    Negative,
    OperationExpr,
    PiecewiseExpr,
    RootBracket,
    Solve,
    Substitute,
    Summation,
    Transform,
    VectorDerivative,
)
from .errors import fail
from .structured import map_scalars
from .values import (
    ArgumentValue,
    BindingValue,
    BooleanValue,
    FunctionTemplate,
    FunctionValue,
    ScalarValue,
)
from .vocabulary import STRUCTURED_NAMES


def syntax_nodes(expression: Expr) -> Iterator[object]:
    """Visit immutable syntax records without inspecting captured runtime values."""
    stack: list[object] = [expression]
    while stack:
        node = stack.pop()
        yield node
        if isinstance(node, tuple):
            stack.extend(node)
        elif is_dataclass(node) and not isinstance(node, type):
            stack.extend(
                getattr(node, field.name)
                for field in fields(node)
                if field.name not in {"position", "span"}
            )


def uses_structures(
    expression: Expr,
    environment: Mapping[str, BindingValue],
    parameters: tuple[str, ...],
) -> bool:
    """Identify explicit structured syntax or captured structured dependencies."""
    free_names = _free_names(expression, frozenset(parameters))
    for node in syntax_nodes(expression):
        if isinstance(
            node,
            (
                ListLiteral,
                Index,
                BooleanLiteral,
                Comparison,
                Logical,
                LogicalNot,
                PiecewiseExpr,
                AssumingExpr,
            ),
        ):
            return True
        if isinstance(node, Binary) and (
            node.operator.startswith(".") or node.operator == "@"
        ):
            return True
        if isinstance(node, OperationExpr) and isinstance(
            node.operation, (VectorDerivative, Solve, DSolve, RootBracket)
        ):
            return True
        if isinstance(node, Call):
            function = environment.get(node.name)
            if (
                node.name in STRUCTURED_NAMES
                or isinstance(function, FunctionValue)
                and isinstance(function._body, FunctionTemplate)
            ):
                return True
        if isinstance(node, Name) and node.name in free_names:
            value = environment.get(node.name)
            if value is not None and not isinstance(
                value, (ScalarValue, FunctionValue)
            ):
                return True
    return False


def make_template(
    parameters: tuple[str, ...],
    expression: Expr,
    environment: Mapping[str, BindingValue],
    source: str,
    scalar_functions: frozenset[str],
) -> FunctionTemplate:
    """Capture free bindings and reject undefined callees before storing a function."""
    for node in syntax_nodes(expression):
        if isinstance(node, Call) and node.name not in STRUCTURED_NAMES:
            if (
                node.name in environment
                and not isinstance(environment[node.name], FunctionValue)
                or node.name not in environment
                and node.name not in scalar_functions
            ):
                fail(
                    f"{node.name!r} is not a defined function.",
                    node.position,
                    f"Define {node.name} first, or use explicit multiplication.",
                )
    names = _free_names(expression, frozenset(parameters))
    free: set[str] = set()
    for name in names:
        value = environment.get(name)
        if value is not None:
            free.update(value.free_symbols)
        elif name not in scalar_functions | STRUCTURED_NAMES | {
            "pi",
            "e",
            "i",
            "infinity",
            "Log",
        }:
            free.add(name)
    free.update(_calculus_outputs(expression, frozenset(parameters)))
    return FunctionTemplate(
        expression,
        tuple((name, value) for name, value in environment.items() if name in names),
        source,
        frozenset(free),
    )


def calculus_parameters(
    template: FunctionTemplate, parameters: tuple[str, ...]
) -> frozenset[str]:
    """Find scalar parameters needing symbolic evaluation before numeric substitution."""
    names = set(template.derivatives)
    for node in syntax_nodes(template.expression):
        if isinstance(node, OperationExpr):
            operation = node.operation
            if isinstance(operation, VectorDerivative):
                names.update(variable.name for variable in operation.variables)
            elif (
                isinstance(operation, Derivative)
                or isinstance(operation, Integral)
                and operation.bounds is None
            ):
                names.add(operation.variable.name)
    return frozenset(names.intersection(parameters))


def protect_arguments(
    arguments: tuple[ArgumentValue, ...],
) -> tuple[tuple[ArgumentValue, ...], dict[sp.Symbol, sp.Expr]]:
    """Shield argument free symbols from binders in a captured function body."""
    protected: dict[sp.Symbol, sp.Symbol] = {}

    def protect(scalar: ScalarValue) -> ScalarValue:
        for symbol in scalar._expression.free_symbols:
            if symbol not in protected:
                protected[symbol] = sp.Dummy(symbol.name, **symbol.assumptions0)
        return ScalarValue(scalar._expression.xreplace(protected))

    values: list[ArgumentValue] = []
    for argument in arguments:
        if isinstance(argument, BooleanValue):
            for symbol in argument._expression.free_symbols:
                if symbol not in protected:
                    protected[symbol] = sp.Dummy(symbol.name, **symbol.assumptions0)
            values.append(BooleanValue(argument._expression.xreplace(protected)))
        else:
            values.append(map_scalars(argument, protect))
    return tuple(values), {hidden: original for original, hidden in protected.items()}


def _free_names(expression: Expr, bound: frozenset[str]) -> frozenset[str]:
    match expression:
        case AssumingExpr(operand, declarations, _):
            return _free_names(operand, bound).union(
                *(
                    _free_names(declaration.target, bound)
                    for declaration in declarations
                )
            )
        case Name(name, _):
            return frozenset() if name in bound else frozenset({name})
        case FunctionReference(name, _, _):
            return frozenset({name})
        case Call(name, arguments, _, _, _) if (
            name in {"Quantity", "InUnit"} and len(arguments) == 2
        ):
            return frozenset({name}) | _free_names(arguments[0], bound)
        case Call(name, arguments, _, _, _):
            return frozenset({name}).union(
                *(_free_names(arg, bound) for arg in arguments)
            )
        case Group(operand, _) | Negative(operand, _) | LogicalNot(operand, _):
            return _free_names(operand, bound)
        case (
            Binary(_, left, right, _)
            | Comparison(_, left, right, _)
            | Logical(_, left, right, _)
        ):
            return _free_names(left, bound) | _free_names(right, bound)
        case PiecewiseExpr(branches, fallback, _):
            return _free_names(fallback, bound).union(
                *(
                    _free_names(value, bound) | _free_names(condition, bound)
                    for value, condition in branches
                )
            )
        case ListLiteral(elements, _):
            return frozenset().union(
                *(_free_names(element, bound) for element in elements)
            )
        case Index(base, indices, _):
            return _free_names(base, bound).union(
                *(_free_names(index, bound) for index in indices)
            )
        case Substitute(operand, bindings, _, _, sources):
            # Solution sources bind names known only at run time; keep operand names.
            names = frozenset(binding.target.name for binding in bindings)
            return _free_names(operand, bound | names).union(
                *(_free_names(binding.expression, bound) for binding in bindings),
                *(_free_names(source, bound) for source in sources),
            )
        case OperationExpr(operation, _):
            if isinstance(operation, Transform):
                return _free_names(operation.expression, bound)
            if isinstance(operation, VectorDerivative):
                return _free_names(
                    operation.expression,
                    bound | {variable.name for variable in operation.variables},
                )
            if isinstance(operation, (Solve, DSolve)):
                local = _solve_locals(operation)
                return frozenset().union(
                    *(
                        _free_names(side, bound | local)
                        for pair in operation.equations
                        for side in pair
                    )
                )
            names = _free_names(operation.expression, bound | {operation.variable.name})
            if isinstance(operation, Limit):
                names |= _free_names(operation.point, bound)
            elif (
                isinstance(operation, (Integral, Summation, RootBracket))
                and operation.bounds is not None
            ):
                names |= _free_names(operation.bounds.lower, bound) | _free_names(
                    operation.bounds.upper, bound
                )
            return names
    return frozenset()


def _solve_locals(operation: Solve | DSolve) -> frozenset[str]:
    if isinstance(operation, DSolve):
        return frozenset({operation.function.name, operation.variable.name})
    return frozenset(variable.name.name for variable in operation.variables)


def free_names(expression: Expr, bound: frozenset[str]) -> frozenset[str]:
    """Return lexical free names, excluding mathematical local binders."""
    return _free_names(expression, bound)


def _calculus_outputs(expression: Expr, bound: frozenset[str]) -> frozenset[str]:
    """Track local calculus symbols that can survive without capturing globals."""
    match expression:
        case AssumingExpr(operand, _, _):
            return _calculus_outputs(operand, bound)
        case OperationExpr(operation, _):
            if isinstance(operation, Transform):
                return _calculus_outputs(operation.expression, bound)
            if isinstance(operation, VectorDerivative):
                local = {variable.name for variable in operation.variables}
                return _calculus_outputs(operation.expression, bound | local) | (
                    local - bound
                )
            if isinstance(operation, (Solve, DSolve)):
                return frozenset()
            variable = operation.variable.name
            names = _calculus_outputs(operation.expression, bound | {variable})
            if (
                isinstance(operation, Derivative)
                or isinstance(operation, Integral)
                and operation.bounds is None
            ) and variable not in bound:
                names |= {variable}
            if isinstance(operation, Limit):
                names |= _calculus_outputs(operation.point, bound)
            elif (
                isinstance(operation, (Integral, Summation, RootBracket))
                and operation.bounds is not None
            ):
                names |= _calculus_outputs(
                    operation.bounds.lower, bound
                ) | _calculus_outputs(operation.bounds.upper, bound)
            return names
        case Substitute(operand, bindings, _):
            names = frozenset(binding.target.name for binding in bindings)
            return _calculus_outputs(operand, bound | names).union(
                *(_calculus_outputs(binding.expression, bound) for binding in bindings)
            )
        case Group(operand, _) | Negative(operand, _) | LogicalNot(operand, _):
            return _calculus_outputs(operand, bound)
        case (
            Binary(_, left, right, _)
            | Comparison(_, left, right, _)
            | Logical(_, left, right, _)
        ):
            return _calculus_outputs(left, bound) | _calculus_outputs(right, bound)
        case PiecewiseExpr(branches, fallback, _):
            return _calculus_outputs(fallback, bound).union(
                *(
                    _calculus_outputs(value, bound)
                    | _calculus_outputs(condition, bound)
                    for value, condition in branches
                )
            )
        case Call(name, elements, _, _, _) if (
            name in {"Quantity", "InUnit"} and len(elements) == 2
        ):
            return _calculus_outputs(elements[0], bound)
        case Call(_, elements, _, _, _) | ListLiteral(elements, _):
            return frozenset().union(
                *(_calculus_outputs(element, bound) for element in elements)
            )
        case Index(base, indices, _):
            return _calculus_outputs(base, bound).union(
                *(_calculus_outputs(index, bound) for index in indices)
            )
    return frozenset()
