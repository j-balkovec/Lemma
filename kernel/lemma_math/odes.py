"""Explicit closed-form ODE solutions, verified by exact substitution (v0.11)."""

import re
from dataclasses import fields, is_dataclass, replace
from typing import NoReturn, TypeVar

import sympy as sp
from sympy.polys.polyerrors import PolynomialError

from .ast import Call, DSolve, Expr, FunctionReference, Name, Position
from .errors import fail
from .evaluator import Evaluator, validate_variable
from .templates import free_names
from .values import DomainAssumption, FunctionValue, ODEOrigin, ScalarValue

MAX_CONDITIONS = 8
MAX_ORDER = 8
_ELEMENTARY = (
    sp.exp,
    sp.log,
    sp.sin,
    sp.cos,
    sp.tan,
    sp.asin,
    sp.acos,
    sp.atan,
    sp.Abs,
)
_HYPERBOLIC = (sp.sinh, sp.cosh, sp.tanh, sp.coth, sp.sech, sp.csch)
_Node = TypeVar("_Node")


def solve_ode(statement: DSolve, evaluator: Evaluator) -> FunctionValue:
    """Solve one ODE with initial conditions for an explicit verified solution."""
    name, variable, position = (
        statement.function,
        statement.variable,
        statement.position,
    )
    validate_variable(name)
    if name.name == variable.name:
        fail(
            "The unknown function and its variable need different names.",
            name.position,
            "Write the unknown as y(t).",
        )
    local = evaluator.with_variables((variable,))
    t = local.symbol_for(variable.name)
    unknown = sp.Function(name.name)(t)
    equations = [
        pair
        for pair in statement.equations
        if not _is_condition(pair[0], name, variable)
    ]
    conditions = [
        pair for pair in statement.equations if _is_condition(pair[0], name, variable)
    ]
    if len(equations) != 1:
        fail(
            "DSolve needs exactly one differential equation.",
            position,
            "Write one ODE, then initial conditions such as y(0) = 1.",
        )
    if len(conditions) > MAX_CONDITIONS:
        fail(
            f"DSolve accepts at most {MAX_CONDITIONS} initial conditions.",
            position,
            "Remove redundant initial conditions.",
        )
    left, right = equations[0]
    orders = sorted(_orders(left, name, variable) | _orders(right, name, variable))
    if not orders or orders[-1] == 0:
        fail(
            "The equation has no derivative of the unknown function.",
            left.position,
            f"Use {name.name}' or {name.name}'' in the differential equation.",
        )
    if orders[-1] > MAX_ORDER:
        fail(
            f"ODE order is limited to {MAX_ORDER}.",
            left.position,
            "Reduce the order of the equation.",
        )
    for order in orders:
        local = local.bind(
            _placeholder(name.name, order), ScalarValue(unknown.diff(t, order))
        )
    lhs = local.expression(_unknown_terms(left, name, variable))
    rhs = local.expression(_unknown_terms(right, name, variable))
    ode = sp.expand(lhs - rhs)
    _require_polynomial(ode, unknown, t, orders[-1], left.position)
    initial: dict[sp.Expr, sp.Expr] = {}
    for pair in conditions:
        key, value = _condition(pair, name, variable, unknown, t, evaluator, local)
        if key in initial:
            fail(
                "Repeated initial condition.",
                pair[0].position,
                "Give each initial value once.",
                span=pair[0].span,
            )
        initial[key] = value
    try:
        solved = sp.dsolve(ode, unknown, ics=initial or None)
    except (NotImplementedError, ValueError, TypeError, PolynomialError):
        _no_closed_form(position)
    if isinstance(solved, list):
        fail(
            "The equation has several solution branches.",
            position,
            "Add initial conditions or rewrite the equation so a single explicit solution exists.",
        )
    if solved.has(sp.Integral, sp.Sum):
        _no_closed_form(position)
    if (
        not isinstance(solved, sp.Eq)
        or solved.lhs != unknown
        or solved.rhs.has(unknown.func)
    ):
        fail(
            "Only an implicit solution was found.",
            position,
            "Lemma returns explicit solutions y(t) = ... only.",
        )
    solution = solved.rhs
    if solution.has(*_HYPERBOLIC):
        solution = solution.rewrite(sp.exp)
    if solution.has(sp.Integral, sp.Sum, sp.Derivative, sp.Subs):
        _no_closed_form(position)
    special = sorted(
        {
            type(function).__name__
            for function in solution.atoms(sp.Function)
            if not isinstance(function, _ELEMENTARY)
        }
    )
    if special:
        fail(
            f"The solution needs special functions ({', '.join(special)}).",
            position,
            "Lemma represents elementary closed forms only.",
        )
    _verify(ode, unknown, solution, initial, t, position)
    problem = (
        sp.Eq(lhs, rhs, evaluate=False),
        *(sp.Eq(key, value, evaluate=False) for key, value in initial.items()),
    )
    solution = _fresh_constants(solution, problem, evaluator)
    requirements = _parameter_requirements(solution, t)
    return FunctionValue(
        (variable.name,),
        solution,
        requirements,
        origin=ODEOrigin(name.name, problem),
    )


def _fresh_constants(
    solution: sp.Expr, problem: tuple[sp.Basic, ...], evaluator: Evaluator
) -> sp.Expr:
    """Rename generated C1, C2, ... so they never collide with user names (v0.12)."""
    used = set().union(*(item.free_symbols for item in problem))
    generated = sorted(
        (
            symbol
            for symbol in solution.free_symbols - used
            if re.fullmatch(r"C[0-9]+", symbol.name)
        ),
        key=lambda symbol: int(symbol.name[1:]),
    )
    taken = {symbol.name for symbol in used}
    replacements: dict[sp.Symbol, sp.Symbol] = {}
    index = 1
    for symbol in generated:
        while f"C{index}" in taken or evaluator.is_bound(f"C{index}"):
            index += 1
        replacements[symbol] = sp.Symbol(f"C{index}")
        taken.add(f"C{index}")
        index += 1
    return solution.xreplace(replacements)


def _is_condition(left: Expr, name: Name, variable: Name) -> bool:
    return (
        isinstance(left, Call)
        and left.name == name.name
        and len(left.arguments) == 1
        and not (
            isinstance(left.arguments[0], Name)
            and left.arguments[0].name == variable.name
        )
    )


def _placeholder(name: str, order: int) -> str:
    # Not a valid identifier, so it can never shadow or capture a user name.
    return f"{name}'{order}"


def _orders(node: object, name: Name, variable: Name) -> set[int]:
    if isinstance(node, Name) and node.name == name.name:
        return {0}
    if isinstance(node, FunctionReference) and node.name == name.name:
        return {node.primes}
    if isinstance(node, Call) and node.name == name.name:
        if (
            len(node.arguments) != 1
            or not isinstance(node.arguments[0], Name)
            or node.arguments[0].name != variable.name
        ):
            fail(
                f"In the differential equation, {name.name} applies only to {variable.name}.",
                node.position,
                f"Write {name.name}({variable.name}) or {name.name}; put conditions such as {name.name}(0) = 1 after a comma.",
                span=node.span,
            )
        return {node.primes}
    if isinstance(node, tuple):
        return set().union(*(_orders(item, name, variable) for item in node))
    if is_dataclass(node) and not isinstance(node, type):
        return set().union(
            *(
                _orders(getattr(node, field.name), name, variable)
                for field in fields(node)
                if field.name not in {"position", "span"}
            )
        )
    return set()


def _unknown_terms(node: _Node, name: Name, variable: Name) -> _Node:
    """Replace y, y', y(t), y''(t), ... with private placeholder names."""
    if isinstance(node, (Name, FunctionReference, Call)) and node.name == name.name:
        primes = 0 if isinstance(node, Name) else node.primes
        return Name(_placeholder(name.name, primes), node.position, node.span)  # type: ignore[return-value]
    if isinstance(node, tuple):
        return tuple(_unknown_terms(item, name, variable) for item in node)  # type: ignore[return-value]
    if is_dataclass(node) and not isinstance(node, type):
        changes = {
            field.name: _unknown_terms(getattr(node, field.name), name, variable)
            for field in fields(node)
            if field.name not in {"position", "span", "variable", "variables", "target"}
        }
        return replace(node, **changes)
    return node


def _require_polynomial(
    ode: sp.Expr, unknown: sp.Expr, t: sp.Symbol, order: int, position: Position
) -> None:
    derivatives = [sp.Dummy(f"d{index}") for index in range(order + 1)]
    flattened = ode
    for index in range(order, -1, -1):
        flattened = flattened.subs(unknown.diff(t, index), derivatives[index])
    try:
        if flattened.has(unknown.func):
            raise PolynomialError
        degree = sp.Poly(flattened, *derivatives).total_degree()
    except PolynomialError:
        degree = None
    if degree is None or degree > 1:
        fail(
            "Only linear ODEs are supported.",
            position,
            "Write an equation linear in the unknown and its derivatives; nonlinear general solutions can omit singular solutions.",
        )


def _condition(
    pair: tuple[Expr, Expr],
    name: Name,
    variable: Name,
    unknown: sp.Expr,
    t: sp.Symbol,
    outer: Evaluator,
    local: Evaluator,
) -> tuple[sp.Expr, sp.Expr]:
    left, right = pair
    assert isinstance(left, Call)
    if name.name in free_names(right, frozenset()):
        fail(
            "An initial value cannot mention the unknown function.",
            right.position,
            f"Give a value such as {name.name}(0) = 1.",
            span=right.span,
        )
    point = local.expression(left.arguments[0])
    if t in point.free_symbols:
        fail(
            f"An initial condition needs a point free of {variable.name}.",
            left.arguments[0].position,
            f"Write a fixed point, such as {name.name}(0) = 1.",
            span=left.arguments[0].span,
        )
    if left.primes > MAX_ORDER:
        fail(
            f"ODE order is limited to {MAX_ORDER}.",
            left.position,
            "Use lower-order initial conditions.",
        )
    key = (
        unknown.func(point)
        if left.primes == 0
        else unknown.diff(t, left.primes).subs(t, point)
    )
    return key, outer.expression(right)


def _verify(
    ode: sp.Expr,
    unknown: sp.Expr,
    solution: sp.Expr,
    initial: dict[sp.Expr, sp.Expr],
    t: sp.Symbol,
    position: Position,
) -> None:
    verified, _ = sp.checkodesol(ode, sp.Eq(unknown, solution))
    if verified is not True:
        _unverified(position)
    for key, value in initial.items():
        if isinstance(key, sp.Subs):
            derivative, point = key.args[0], key.args[2][0]
            order = derivative.derivative_count
            actual = sp.diff(solution, t, order).subs(t, point)
        else:
            actual = solution.subs(t, key.args[0])
        if sp.simplify(actual - value) != 0:
            _unverified(position)


def _parameter_requirements(
    solution: sp.Expr, t: sp.Symbol
) -> tuple[DomainAssumption, ...]:
    denominator = sp.fraction(sp.together(solution))[1]
    try:
        factors = [factor for factor, _ in sp.factor_list(denominator)[1]]
    except (PolynomialError, NotImplementedError):
        factors = [denominator]
    return tuple(
        DomainAssumption("nonzero", factor)
        for factor in factors
        if factor.free_symbols
        and t not in factor.free_symbols
        and factor.is_zero is not False
    )


def _no_closed_form(position: Position) -> NoReturn:
    fail(
        "No closed-form solution was found.",
        position,
        "Lemma solves ODEs exactly only; numerical ODE solving is out of scope.",
    )


def _unverified(position: Position) -> NoReturn:
    fail(
        "The solution could not be verified.",
        position,
        "Lemma returns only solutions that provably satisfy the equation and its conditions.",
    )
