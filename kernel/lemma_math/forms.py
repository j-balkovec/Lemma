"""Lower explicitly named mathematical forms to backend-independent AST nodes."""

from typing import cast

from .ast import (
    AssumingExpr,
    AssumptionDeclaration,
    AssumptionProperty,
    Bounds,
    Call,
    Derivative,
    Expr,
    Integral,
    Limit,
    Name,
    Operation,
    OperationExpr,
    PiecewiseExpr,
    Position,
    Span,
    Summation,
    Transform,
    TransformOperator,
)
from .errors import fail

FORMS = frozenset(
    {"Diff", "Integrate", "Limit", "Sum", "Simplify", "Expand", "Factor", "Approx"}
)


def lower_call(call: Call) -> Expr:
    """Give special forms precise arity and binding rules; leave normal calls alone."""
    if call.name == "Assuming":
        if call.primes or not 2 <= len(call.arguments) <= 33:
            fail(
                "Invalid assuming form.",
                call.position,
                "Use Assuming(expr, real(x), positive(y), ...) with 1 to 32 declarations and no primes.",
                span=call.span,
            )
        declarations = []
        for argument in call.arguments[1:]:
            if (
                not isinstance(argument, Call)
                or argument.primes
                or argument.name not in {"real", "positive", "negative", "integer"}
                or len(argument.arguments) != 1
                or not isinstance(argument.arguments[0], Name)
            ):
                fail(
                    "Invalid assumption declaration.",
                    argument.position,
                    "Use real(x), positive(x), negative(x), or integer(x) with one bare name.",
                    span=argument.span,
                )
            declarations.append(
                AssumptionDeclaration(
                    cast(AssumptionProperty, argument.name), argument.arguments[0]
                )
            )
        return AssumingExpr(
            call.arguments[0], tuple(declarations), call.position, call.span
        )
    if call.name == "Piecewise":
        if call.primes or len(call.arguments) < 3 or len(call.arguments) % 2 == 0:
            fail(
                "Invalid piecewise form.",
                call.position,
                "Use Piecewise(value, condition, ..., fallback) without primes.",
                span=Span(
                    call.position,
                    Position(call.position.line, call.position.column + len(call.name)),
                ),
            )
        if len(call.arguments) > 129:
            fail(
                "A piecewise expression has too many branches; the limit is 64.",
                call.position,
                "Split the calculation into smaller named functions.",
                span=call.span,
            )
        return PiecewiseExpr(
            tuple(zip(call.arguments[:-1:2], call.arguments[1::2], strict=True)),
            call.arguments[-1],
            call.position,
            call.span,
        )
    if call.name not in FORMS:
        return call
    if call.primes:
        fail(
            "A mathematical form cannot be differentiated with primes.",
            call.position,
            "Use Diff(expr,x) around the completed expression; perform approximation after differentiating.",
        )
    arguments = call.arguments
    _check_arity(call)
    operation: Operation
    match call.name:
        case "Diff":
            operation = Derivative(arguments[0], _variable(arguments[1]))
        case "Integrate":
            bounds = Bounds(arguments[2], arguments[3]) if len(arguments) == 4 else None
            operation = Integral(arguments[0], _variable(arguments[1]), bounds)
        case "Limit":
            operation = Limit(arguments[0], _variable(arguments[1]), arguments[2])
        case "Sum":
            operation = Summation(
                arguments[0],
                _variable(arguments[1]),
                Bounds(arguments[2], arguments[3]),
            )
        case _:
            operation = Transform(
                cast(TransformOperator, call.name.lower()), arguments[0]
            )
    return OperationExpr(operation, call.position, call.span)


def _check_arity(call: Call) -> None:
    expected: tuple[int, ...]
    match call.name:
        case "Diff":
            expected = (2,)
        case "Integrate":
            expected = (2, 4)
        case "Limit":
            expected = (3,)
        case "Sum":
            expected = (4,)
        case _:
            expected = (1,)
    if len(call.arguments) not in expected:
        counts = " or ".join(str(count) for count in expected)
        hint = (
            " For higher or mixed derivatives use nested Diff calls."
            if call.name == "Diff"
            else ""
        )
        fail(
            f"Incorrect number of arguments for {call.name}.",
            call.position,
            f"Use {call.name} with {counts} {'argument' if expected == (1,) else 'arguments'}.{hint}",
        )


def _variable(expression: Expr) -> Name:
    if isinstance(expression, Name):
        return expression
    fail(
        "A calculus variable must be a bare name.",
        expression.position,
        "Use a variable name such as x, rather than a value or expression.",
    )
