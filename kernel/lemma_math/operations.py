"""Shape-preserving scalar calculus over immutable mathematical values."""

from __future__ import annotations

from typing import TYPE_CHECKING, NoReturn

import sympy as sp

from .assumptions import guarded, split
from .ast import (
    Binary,
    Call,
    Derivative,
    DSolve,
    Expr,
    Group,
    Integral,
    Limit,
    Name,
    Negative,
    Number,
    Operation,
    OperationExpr,
    RootBracket,
    Solve,
    Summation,
    Transform,
    VectorDerivative,
)
from .calculus import calculus_value
from .conditions import require_unconditional
from .errors import fail
from .structured import map_scalars
from .templates import syntax_nodes
from .values import (
    CaseSplitValue,
    ConditionalValue,
    DomainAssumption,
    FunctionValue,
    ListValue,
    MatrixValue,
    OperandValue,
    ScalarValue,
    SolutionSetValue,
    VectorValue,
)

if TYPE_CHECKING:
    from .evaluator import Evaluator


def _root_bracket(statement: RootBracket, evaluator: Evaluator) -> ListValue:
    """Bisect only syntactically bounded polynomials using exact rationals."""
    seen = 0

    def reject(node: Expr) -> NoReturn:
        fail(
            "RootBracket requires a bounded rational polynomial.",
            node.position,
            "Use numeric literals and the local variable with +, -, *, literal division and nonnegative literal powers; degree is limited to 32.",
            span=node.span,
        )

    def degree(node: Expr, budget: int = 1024) -> tuple[int, int]:
        nonlocal seen
        seen += 1
        if seen > 128:
            reject(node)
        if isinstance(node, Number):
            parts = node.text.lower().split("e")
            if len(node.text) > 128 or (len(parts) == 2 and abs(int(parts[1])) > 128):
                reject(node)
            magnitude = abs(int(parts[1])) if len(parts) == 2 else 0
            cost = 4 * (len(node.text) + magnitude + 1)
            if cost > budget:
                reject(node)
            return 0, cost
        if isinstance(node, Name):
            if node.name != statement.variable.name:
                reject(node)
            return 1, 1
        if isinstance(node, (Group, Negative)):
            return degree(node.operand, budget)
        if isinstance(node, Binary):
            left, left_cost = degree(node.left, budget)
            if node.operator == "^":
                right = node.right
                if (
                    left == 0
                    and not isinstance(node.left, Number)
                    or not isinstance(right, Number)
                    or not right.text.isascii()
                    or not right.text.isdecimal()
                    or len(right.text) > 2
                    or int(right.text) > 32
                ):
                    reject(node)
                degree(right, budget)
                result = left * int(right.text)
                cost = max(1, left_cost * int(right.text))
            elif node.operator == "/":
                if not isinstance(node.right, Number):
                    reject(node)
                _, right_cost = degree(node.right, budget)
                if sp.Rational(node.right.text) == 0:
                    reject(node)
                result = left
                cost = left_cost + right_cost
            elif node.operator in {"+", "-", "*"}:
                right_degree, right_cost = degree(node.right, budget)
                result = (
                    left + right_degree
                    if node.operator == "*"
                    else max(left, right_degree)
                )
                cost = left_cost + right_cost + 2
            else:
                reject(node)
            if result > 32 or cost > budget:
                reject(node)
            return result, cost
        reject(node)

    degree(statement.expression)
    local = evaluator.with_variables((statement.variable,))
    expression = local.expression(statement.expression)
    variable = local.symbol_for(statement.variable.name)
    polynomial = sp.Poly(expression, variable, domain=sp.QQ)
    bounds = []
    for bound in (statement.bounds.lower, statement.bounds.upper):
        if any(isinstance(item, Name) for item in syntax_nodes(bound)):
            fail(
                "RootBracket requires direct rational bounds.",
                bound.position,
                "Use rational expressions of numeric literals without names or calls.",
                span=bound.span,
            )
        degree(bound, 200)
        value, facts = evaluator._math_operand(bound)
        if (
            facts
            or not isinstance(value, ScalarValue)
            or not isinstance(value._expression, sp.Rational)
        ):
            fail(
                "RootBracket requires exact rational bounds.",
                bound.position,
                "Use finite exact rational bounds without retained requirements.",
                span=bound.span,
            )
        bounds.append(value._expression)
    lower, upper = bounds
    if lower >= upper:
        fail(
            "Invalid root bracket.",
            statement.bounds.lower.position,
            "Use a lower bound strictly below the upper bound.",
            span=statement.bounds.lower.span,
        )
    low_value = polynomial.eval(lower)
    high_value = polynomial.eval(upper)
    if low_value == 0:
        upper = lower
    elif high_value == 0:
        lower = upper
    elif low_value * high_value > 0:
        fail(
            "Root bracket does not change sign.",
            statement.expression.position,
            "Choose rational endpoints with opposite signs, or an endpoint that is a root.",
            span=statement.expression.span,
        )
    else:
        for _ in range(statement.steps):
            middle = (lower + upper) / 2
            mid_value = polynomial.eval(middle)
            if mid_value == 0:
                lower = upper = middle
                break
            if low_value * mid_value < 0:
                upper = middle
            else:
                lower, low_value = middle, mid_value
    estimate = (lower + upper) / 2
    residual = abs(polynomial.eval(estimate))
    return ListValue(
        tuple(ScalarValue(value) for value in (estimate, residual, lower, upper))
    )


def evaluate_operation(
    statement: Operation, evaluator: Evaluator
) -> OperandValue | CaseSplitValue | SolutionSetValue | FunctionValue:
    """Map a scalar mathematical operation over leaves, retaining kind and shape."""
    if isinstance(statement, Transform):
        if statement.precision is not None:
            for syntax in syntax_nodes(statement.expression):
                if (
                    isinstance(syntax, OperationExpr)
                    or isinstance(syntax, Name)
                    and evaluator.is_bound(syntax.name)
                    or isinstance(syntax, Call)
                    and syntax.name
                    not in {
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
                ):
                    fail(
                        "Explicit precision requires a direct exact expression.",
                        statement.expression.position,
                        "Use exact literals, constants and scalar built-ins without bindings or nested special forms.",
                        span=statement.expression.span,
                    )
        expression, facts = evaluator._math_operand(statement.expression)
        if statement.precision is not None:
            if (
                not isinstance(expression, ScalarValue)
                or facts
                or expression._expression.has(sp.Float)
                or expression._expression.is_number is not True
                or expression._expression.is_real is not True
                or expression._expression.is_finite is not True
            ):
                fail(
                    "Explicit precision requires an exact finite real scalar.",
                    statement.expression.position,
                    "Use an exact real number without symbolic variables or retained requirements.",
                    span=statement.expression.span,
                )
            try:
                approximation = expression._expression.evalf(
                    statement.precision, strict=True
                )
            except sp.core.evalf.PrecisionExhausted:
                fail(
                    "The requested numerical precision could not be reached.",
                    statement.expression.position,
                    "Try fewer digits or simplify the exact input.",
                    span=statement.expression.span,
                )
            if approximation == 0:
                approximation = sp.Float(0, statement.precision)
            return ScalarValue(approximation)
        return guarded(
            map_scalars(
                expression,
                lambda scalar: ScalarValue(
                    _transform(statement.operation, scalar._expression)
                ),
            ),
            facts,
            statement.expression,
        )
    if isinstance(statement, VectorDerivative):
        return _vector_derivative(statement, evaluator)
    if isinstance(statement, RootBracket):
        return _root_bracket(statement, evaluator)
    if isinstance(statement, Solve):
        from .systems import solve_system

        return solve_system(statement, evaluator)
    if isinstance(statement, DSolve):
        from .odes import solve_ode

        return solve_ode(statement, evaluator)
    local = evaluator.with_variables((statement.variable,))
    expression = local.math_value(statement.expression)
    variable = local.symbol_for(statement.variable.name)
    lower = upper = None
    if isinstance(statement, (Integral, Summation)) and statement.bounds is not None:
        lower, upper = (
            evaluator.expression(statement.bounds.lower),
            evaluator.expression(statement.bounds.upper),
        )
        if isinstance(statement, Summation):
            for value, node in (
                (lower, statement.bounds.lower),
                (upper, statement.bounds.upper),
            ):
                if value not in (sp.oo, -sp.oo) and value.is_integer is False:
                    fail(
                        "Invalid summation bound.",
                        node.position,
                        "Use an integer, a symbolic integer bound, or Infinity.",
                    )
            if sp.simplify(lower - upper).is_positive is True:
                fail(
                    "Reversed summation bounds are not specified.",
                    statement.bounds.lower.position,
                    "Use increasing bounds; reversed-sum conventions need a spec decision.",
                )
    point = (
        evaluator.expression(statement.point) if isinstance(statement, Limit) else None
    )
    if isinstance(statement, Limit):
        assert point is not None
        if variable in point.free_symbols:
            fail(
                "The limit point depends on the approach variable.",
                statement.point.position,
                "Use a bound independent of the approach variable, such as 0 or a.",
            )

    def compute(value: sp.Expr) -> sp.Expr:
        match statement:
            case Derivative():
                return sp.diff(value, variable)
            case Integral(_, _, None):
                return sp.integrate(value, variable)
            case Integral():
                return sp.integrate(value, (variable, lower, upper))
            case Summation():
                return sp.summation(value, (variable, lower, upper))
            case Limit():
                assert point is not None
                return _limit(value, variable, point, statement)
        raise AssertionError(statement)

    def convert(scalar: ScalarValue) -> ScalarValue | ConditionalValue | CaseSplitValue:
        value = scalar._expression
        require_unconditional(value, statement.expression.position)
        try:
            result = compute(value)
        except (NotImplementedError, ValueError, TypeError) as error:
            _backend_error(error, statement)
        return calculus_value(
            result,
            statement.expression,
            lambda replacements: compute(value.xreplace(replacements)),
            unevaluated(value),
        )

    def unevaluated(value: sp.Expr) -> sp.Expr:
        match statement:
            case Derivative():
                return sp.Derivative(value, variable)
            case Integral(_, _, None):
                return sp.Integral(value, variable)
            case Integral():
                return sp.Integral(value, (variable, lower, upper))
            case Summation():
                return sp.Sum(value, (variable, lower, upper))
            case Limit():
                return sp.Limit(value, variable, point)
        raise AssertionError(statement)

    if isinstance(expression, ScalarValue):
        return convert(expression)
    collected: list[DomainAssumption] = []

    def apply(scalar: ScalarValue) -> ScalarValue:
        converted = convert(scalar)
        if isinstance(converted, CaseSplitValue):
            fail(
                "A case split cannot be an entry of a collection.",
                statement.expression.position,
                "Apply the operation to a single scalar, or substitute parameter values first.",
                span=statement.expression.span,
            )
        payload, requirements = split(converted)
        collected.extend(requirements)
        assert isinstance(payload, ScalarValue)
        return payload

    return guarded(
        map_scalars(expression, apply), tuple(collected), statement.expression
    )


def _backend_error(
    error: Exception, statement: Integral | Derivative | Limit | Summation
) -> NoReturn:
    if "sign" in str(error):
        fail(
            "The result depends on the sign of a parameter.",
            statement.expression.position,
            "Declare the sign, for example Assuming(Limit(Exp(-a*x),x,Infinity), positive(a)).",
            span=statement.expression.span,
        )
    fail(
        "This operation could not be evaluated exactly.",
        statement.expression.position,
        "Try a simpler expression, or substitute concrete parameter values first.",
        span=statement.expression.span,
    )


def _transform(operation: str, expression: sp.Expr) -> sp.Expr:
    match operation:
        case "simplify":
            return sp.simplify(expression)
        case "expand":
            return sp.expand(expression)
        case "factor":
            return sp.factor(expression)
        case "approx":
            return expression.evalf()
    raise AssertionError(operation)


def _limit(
    expression: sp.Expr, variable: sp.Symbol, point: sp.Expr, statement: Limit
) -> sp.Expr:
    right = sp.limit(expression, variable, point, dir="+")
    if right.has(sp.AccumBounds, sp.nan, sp.zoo):
        fail(
            "The limit does not converge.",
            statement.expression.position,
            "This expression does not converge; check the function or choose another approach point.",
        )
    if point in (sp.oo, -sp.oo):
        return right
    left = sp.limit(expression, variable, point, dir="-")
    if right != left and sp.simplify(right - left) != 0:
        fail(
            "A two-sided limit could not be established.",
            statement.expression.position,
            "The left and right limits disagree or cannot be matched; one-sided syntax needs a spec decision.",
        )
    return right


def _vector_derivative(
    statement: VectorDerivative, evaluator: Evaluator
) -> VectorValue | MatrixValue:
    """Differentiate scalar components over an ordered local variable list."""
    local = evaluator.with_variables(statement.variables)
    symbols = tuple(local.symbol_for(name.name) for name in statement.variables)
    value = local.math_value(statement.expression)
    node = statement.expression
    if statement.kind == "jacobian":
        items = (
            value.entries
            if isinstance(value, VectorValue)
            else value.items
            if isinstance(value, ListValue)
            else ()
        )
        if not items or any(not isinstance(item, ScalarValue) for item in items):
            fail(
                "Jacobian requires a flat list or vector of scalar components.",
                node.position,
                "Write Jacobian([F1, F2], [x, y]) or pass a vector-valued expression.",
                span=node.span,
            )
        components = tuple(
            _smooth(item._expression, statement)
            for item in items
            if isinstance(item, ScalarValue)
        )
        return MatrixValue(
            tuple(
                tuple(ScalarValue(sp.diff(component, x)) for x in symbols)
                for component in components
            )
        )
    if not isinstance(value, ScalarValue):
        fail(
            f"{statement.kind.capitalize()} requires a scalar expression.",
            node.position,
            "Use Jacobian for vector-valued expressions, or pass one scalar expression.",
            span=node.span,
        )
    function = _smooth(value._expression, statement)
    if statement.kind == "gradient":
        return VectorValue(tuple(ScalarValue(sp.diff(function, x)) for x in symbols))
    return MatrixValue(
        tuple(
            tuple(ScalarValue(sp.diff(function, x, y)) for y in symbols)
            for x in symbols
        )
    )


def _smooth(expression: sp.Expr, statement: VectorDerivative) -> sp.Expr:
    require_unconditional(expression, statement.expression.position)
    return expression
