"""Lower explicitly named mathematical forms to backend-independent AST nodes."""

from typing import cast

from .ast import (
    AssumingExpr,
    AssumptionDeclaration,
    AssumptionProperty,
    Bounds,
    Call,
    Comparison,
    Derivative,
    DSolve,
    Expr,
    Integral,
    Limit,
    ListLiteral,
    Name,
    Negative,
    Number,
    Operation,
    OperationExpr,
    PiecewiseExpr,
    Position,
    RootBracket,
    Solve,
    SolveVariable,
    Span,
    Summation,
    Transform,
    TransformOperator,
    VectorDerivative,
    VectorDerivativeKind,
)
from .errors import fail
from .vocabulary import DECLARATION_WORDS

FORMS = frozenset(
    {
        "Diff",
        "Integrate",
        "Limit",
        "Sum",
        "Simplify",
        "Expand",
        "Factor",
        "Approx",
        "Gradient",
        "Hessian",
        "Jacobian",
        "Solve",
        "DSolve",
        "RootBracket",
    }
)
MAX_DERIVATIVE_ORDER = 64
MAX_DERIVATIVE_VARIABLES = 16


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
    if call.name in {"Solve", "DSolve"} and not call.primes:
        return OperationExpr(_solve_call(call), call.position, call.span)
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
            return _derivatives(call)
        case "Gradient" | "Hessian" | "Jacobian":
            operation = VectorDerivative(
                cast(VectorDerivativeKind, call.name.lower()),
                arguments[0],
                _variable_list(arguments[1]),
            )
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
        case "RootBracket":
            steps = arguments[4]
            if (
                not isinstance(steps, Number)
                or not steps.text.isascii()
                or not steps.text.isdecimal()
                or len(steps.text) > 3
                or not 1 <= int(steps.text) <= 128
            ):
                fail(
                    "Invalid root-bracketing step count.",
                    steps.position,
                    "Use a literal integer from 1 to 128.",
                    span=steps.span,
                )
            operation = RootBracket(
                arguments[0],
                _variable(arguments[1]),
                Bounds(arguments[2], arguments[3]),
                int(steps.text),
            )
        case _:
            precision = None
            if call.name == "Approx" and len(arguments) == 2:
                digits = arguments[1]
                if (
                    not isinstance(digits, Number)
                    or not digits.text.isascii()
                    or not digits.text.isdecimal()
                    or len(digits.text) > 3
                    or not 2 <= int(digits.text) <= 100
                ):
                    fail(
                        "Invalid approximation precision.",
                        digits.position,
                        "Use a literal integer from 2 to 100 for the working precision.",
                        span=digits.span,
                    )
                precision = int(digits.text)
            operation = Transform(
                cast(TransformOperator, call.name.lower()), arguments[0], precision
            )
    return OperationExpr(operation, call.position, call.span)


def _check_arity(call: Call) -> None:
    expected: tuple[int, ...]
    match call.name:
        case "Diff":
            if len(call.arguments) >= 2:
                return
            expected = (2,)
        case "Gradient" | "Hessian" | "Jacobian":
            expected = (2,)
        case "Integrate":
            expected = (2, 4)
        case "Limit":
            expected = (3,)
        case "Sum":
            expected = (4,)
        case "RootBracket":
            expected = (5,)
        case "Approx":
            expected = (1, 2)
        case _:
            expected = (1,)
    if len(call.arguments) not in expected:
        counts = (
            "2 or more"
            if call.name == "Diff"
            else " or ".join(str(count) for count in expected)
        )
        hint = (
            " Add more variables or orders for higher derivatives: Diff(f, x, 2, y)."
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


def _derivatives(call: Call) -> Expr:
    """Lower Diff(f, x, 2, y) to nested first derivatives, applied left to right."""
    expression = call.arguments[0]
    variables: list[Name] = []
    after_variable = False
    for argument in call.arguments[1:]:
        if isinstance(argument, Number) or (
            isinstance(argument, Negative) and isinstance(argument.operand, Number)
        ):
            order = _order(argument, after_variable)
            after_variable = False
            count = len(variables) + order - 1
        else:
            order = 0
            count = len(variables) + (
                len(argument.elements) if isinstance(argument, ListLiteral) else 1
            )
            after_variable = True
        if count > MAX_DERIVATIVE_ORDER:
            fail(
                f"Derivative order is limited to {MAX_DERIVATIVE_ORDER}.",
                argument.position,
                "Use a smaller total order.",
                span=argument.span,
            )
        if order:
            variables.extend((variables[-1],) * (order - 1))
        elif isinstance(argument, ListLiteral):
            variables.extend(_variable_list(argument))
            after_variable = False
        else:
            variables.append(_variable(argument))
    for variable in variables:
        expression = OperationExpr(
            Derivative(expression, variable), call.position, call.span
        )
    return expression


def _order(argument: Expr, after_variable: bool) -> int:
    text = argument.text if isinstance(argument, Number) else ""
    if not after_variable or not text.isdigit() or int(text) < 1:
        fail(
            "A derivative order must be a positive integer literal after a variable.",
            argument.position,
            "Write the order right after its variable, such as Diff(f, x, 2).",
            span=argument.span,
        )
    return int(text)


def _variable_list(expression: Expr) -> tuple[Name, ...]:
    if (
        not isinstance(expression, ListLiteral)
        or not 1 <= len(expression.elements) <= MAX_DERIVATIVE_VARIABLES
        or any(not isinstance(item, Name) for item in expression.elements)
    ):
        fail(
            "Expected a list of variable names.",
            expression.position,
            f"Use a bracketed list of 1 to {MAX_DERIVATIVE_VARIABLES} names, such as [x, y].",
            span=expression.span,
        )
    names = tuple(cast(Name, item) for item in expression.elements)
    if len({name.name for name in names}) != len(names):
        fail(
            "Repeated variable in the list.",
            expression.position,
            "List each variable once, such as [x, y].",
            span=expression.span,
        )
    return names


def _solve_call(call: Call) -> Solve | DSolve:
    """Lower Solve(eq, ..., variables) and DSolve(ode, ic, ..., y(t))."""
    arguments = call.arguments
    if not arguments:
        fail(
            f"Incorrect number of arguments for {call.name}.",
            call.position,
            "Use Solve(eq1, eq2, [x, y]) or DSolve(ode, y(0) == 1, y(t)).",
        )
    if call.name == "DSolve":
        target = arguments[-1]
        if (
            len(arguments) < 2
            or not isinstance(target, Call)
            or target.primes
            or len(target.arguments) != 1
            or not isinstance(target.arguments[0], Name)
            or target.name in DECLARATION_WORDS
        ):
            fail(
                "DSolve needs the unknown as its last argument.",
                (target if arguments else call).position,
                "Write DSolve(ode, y(0) == 1, y(t)).",
                span=target.span,
            )
        function = Name(target.name, target.position, target.span)
        variable = target.arguments[0]
        assert isinstance(variable, Name)
        return DSolve(_relations(arguments[:-1]), function, variable, call.position)
    last = arguments[-1]
    if isinstance(last, Comparison):
        return Solve(_relations(arguments), (), call.position)
    if len(arguments) < 2:
        fail(
            "Solve needs at least one equation.",
            call.position,
            "Write Solve(x^2 == 4, x).",
        )
    return Solve(_relations(arguments[:-1]), _solve_variables(last), call.position)


def _relations(arguments: tuple[Expr, ...]) -> tuple[tuple[Expr, Expr], ...]:
    pairs = []
    for argument in arguments:
        if not isinstance(argument, Comparison) or argument.operator != "==":
            fail(
                "An equation argument is written lhs == rhs.",
                argument.position,
                "Use == for each equation, such as x^2 == 4.",
                span=argument.span,
            )
        pairs.append((argument.left, argument.right))
    return tuple(pairs)


def _solve_variables(expression: Expr) -> tuple[SolveVariable, ...]:
    items = (
        expression.elements if isinstance(expression, ListLiteral) else (expression,)
    )
    if not items:
        fail(
            "Expected a variable, a declaration or a list.",
            expression.position,
            "Write x, real(x), or [x, real(y)].",
            span=expression.span,
        )
    variables = []
    for item in items:
        if isinstance(item, Name):
            variables.append(SolveVariable(item))
        elif (
            isinstance(item, Call)
            and item.name in DECLARATION_WORDS
            and not item.primes
            and len(item.arguments) == 1
            and isinstance(item.arguments[0], Name)
        ):
            variables.append(
                SolveVariable(item.arguments[0], cast(AssumptionProperty, item.name))
            )
        else:
            fail(
                "Expected a variable, a declaration or a list.",
                item.position,
                "Write x, real(x), or [x, real(y)].",
                span=item.span,
            )
    return tuple(variables)
