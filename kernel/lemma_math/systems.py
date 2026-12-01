"""Certified complete exact solutions of polynomial and rational systems (v0.11).

SymPy's system solvers can silently drop solutions, for example returning no
solutions for a quintic. Every returned solution set is therefore checked
against an independent count of distinct complex solutions before display.
"""

from collections.abc import Iterator, Sequence
from itertools import product
from typing import TYPE_CHECKING, NoReturn

import sympy as sp
from sympy.polys.polyerrors import (
    CoercionFailed,
    GeneratorsError,
    PolificationFailed,
    PolynomialError,
)

from .assumptions import normalize
from .ast import AssumptionProperty, Position, Solve
from .errors import fail
from .values import DomainAssumption, ScalarValue, SolutionSetValue

if TYPE_CHECKING:
    from .evaluator import Evaluator

MAX_EQUATIONS = 16
MAX_VARIABLES = 8
MAX_SOLUTIONS = 256
MAX_MONOMIALS = 4096


def solve_system(form: Solve, evaluator: "Evaluator") -> SolutionSetValue:
    """Solve equations for all exact solutions, or report why that is impossible."""
    position = form.position
    names = tuple(variable.name for variable in form.variables)
    if len(form.equations) > MAX_EQUATIONS or len(names) > MAX_VARIABLES:
        fail(
            f"A system is limited to {MAX_EQUATIONS} equations and {MAX_VARIABLES} variables.",
            position,
            "Split the problem into smaller systems.",
        )
    if len({name.name for name in names}) != len(names):
        fail(
            "Repeated solve variable.",
            position,
            "List each variable once: Solve eq1, eq2 for [x, y].",
        )
    local = evaluator.with_variables(names) if names else evaluator
    facts: list[DomainAssumption] = []
    equations: list[sp.Expr] = []
    for left, right in form.equations:
        lhs, left_facts = local.scalar_operand(left)
        rhs, right_facts = local.scalar_operand(right)
        facts.extend((*left_facts, *right_facts))
        equations.append(lhs - rhs)
    if names:
        symbols = tuple(local.symbol_for(name.name) for name in names)
        spellings = tuple(name.name for name in names)
        properties = tuple(variable.property for variable in form.variables)
    else:
        if len(equations) != 1:
            fail(
                "A system needs its variables.",
                position,
                "Name the variables: Solve eq1, eq2 for [x, y].",
            )
        free = sorted(equations[0].free_symbols, key=sp.default_sort_key)
        if len(free) != 1:
            fail(
                "The solve variable is ambiguous.",
                position,
                "Add the variable: Solve lhs = rhs for x, or Solve(lhs == rhs, x).",
            )
        symbols, spellings, properties = (free[0],), (str(free[0]),), (None,)
    equations = [equation for equation in equations if equation != 0]
    if not equations:
        fail(
            "The equation is an identity.",
            position,
            "An identity holds for every value; write an equation that constrains the variable.",
        )
    if len(equations) == 1 and len(symbols) == 1:
        try:
            found = sorted(sp.solve(equations[0], symbols[0]), key=sp.default_sort_key)
        except NotImplementedError:
            _incomplete(position)
        points = [
            (value,)
            for value in found
            if _writable(value, position) and _satisfies(value, properties[0], position)
        ]
    else:
        points = [
            point
            for point in _certified_points(equations, symbols, position)
            if all(
                _satisfies(value, prop, position)
                for value, prop in zip(point, properties, strict=True)
            )
        ]
        points.sort(
            key=lambda point: (
                not all(value.is_real is True for value in point),
                sp.default_sort_key(sp.Tuple(*point)),
            )
        )
    requirements = normalize(tuple(facts), form.equations[0][0])
    solved = {symbol.name for symbol in symbols}
    if any(
        {symbol.name for symbol in fact._expression.free_symbols} & solved
        for fact in requirements
    ):
        fail(
            "An equation carries a requirement on a solve variable.",
            position,
            "Solve the unconditional equation, then check each solution; use a declaration such as for positive(x) to restrict solutions.",
        )
    return SolutionSetValue(
        spellings,
        tuple(tuple(ScalarValue(value) for value in point) for point in points),
        requirements,
    )


_LEMMA_FUNCTIONS = (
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


def _writable(value: sp.Expr, position: Position) -> bool:
    special = sorted(
        {
            type(function).__name__
            for function in value.atoms(sp.Function)
            if not isinstance(function, _LEMMA_FUNCTIONS)
        }
    )
    if special:
        fail(
            f"The solution needs functions Lemma cannot write ({', '.join(special)}).",
            position,
            "Lemma writes solutions with its own functions only.",
        )
    return True


def _certified_points(
    equations: Sequence[sp.Expr], symbols: tuple[sp.Symbol, ...], position: Position
) -> list[tuple[sp.Expr, ...]]:
    if any(equation.has(sp.Float) for equation in equations):
        fail(
            "Systems need exact coefficients.",
            position,
            "Replace decimal approximations with exact fractions.",
        )
    numerators: list[sp.Expr] = []
    denominators: list[sp.Expr] = []
    for equation in equations:
        numerator, denominator = sp.fraction(sp.together(equation))
        extra = (numerator.free_symbols | denominator.free_symbols) - set(symbols)
        if extra:
            names = ", ".join(sorted(str(symbol) for symbol in extra))
            fail(
                f"Systems with parameters are not supported yet: {names}.",
                position,
                "Substitute numbers for the parameters, or add them to the variable list.",
            )
        for part in (numerator, denominator):
            _polynomial(part, symbols, position)
        numerators.append(sp.expand(numerator))
        denominators.append(denominator)
    basis = sp.groebner(numerators, *symbols, order="lex")
    if list(basis.exprs) == [1]:
        return []
    if not basis.is_zero_dimensional:
        fail(
            "The system has infinitely many solutions.",
            position,
            "Add independent equations, or solve for fewer variables.",
        )
    expected = _distinct_solution_count(numerators, symbols, position)
    try:
        found = sp.solve_poly_system(list(basis.exprs), *symbols) or []
    except (NotImplementedError, PolynomialError):
        _incomplete(position)
    points: list[tuple[sp.Expr, ...]] = []
    for raw in found:
        point = tuple(sp.radsimp(sp.expand(value)) for value in raw)
        if any(value.has(sp.CRootOf, sp.RootSum) for value in point):
            _incomplete(position)
        substitution = dict(zip(symbols, point, strict=True))
        if not all(
            _is_zero(numerator.xreplace(substitution), position)
            for numerator in numerators
        ):
            _incomplete(position)
        if not any(
            all(
                _is_zero(first - second, position)
                for first, second in zip(point, other, strict=True)
            )
            for other in points
        ):
            points.append(point)
    if len(points) != expected:
        _incomplete(position)
    return [
        point
        for point in points
        if not any(
            _is_zero(
                denominator.xreplace(dict(zip(symbols, point, strict=True))), position
            )
            for denominator in denominators
        )
    ]


def _polynomial(
    expression: sp.Expr, symbols: tuple[sp.Symbol, ...], position: Position
) -> None:
    try:
        sp.Poly(expression, *symbols, domain="QQ")
    except (CoercionFailed, GeneratorsError, PolificationFailed, PolynomialError):
        fail(
            "Only polynomial or rational systems with rational coefficients are supported.",
            position,
            "Rewrite the equations as polynomials in the variables; transcendental systems need a separate specification.",
        )


def _distinct_solution_count(
    numerators: Sequence[sp.Expr], symbols: tuple[sp.Symbol, ...], position: Position
) -> int:
    """Count distinct complex solutions from the radical ideal's standard monomials."""
    generators = list(numerators)
    for symbol in symbols:
        others = [other for other in symbols if other != symbol]
        eliminated = sp.groebner(numerators, *others, symbol, order="lex")
        univariate = [
            item for item in eliminated.exprs if item.free_symbols <= {symbol}
        ]
        generators.append(sp.sqf_part(univariate[-1], symbol))
    radical = sp.groebner(generators, *symbols, order="grevlex")
    leading = [
        sp.Poly(item, *symbols).monoms(order="grevlex")[0] for item in radical.exprs
    ]
    bounds = []
    for index in range(len(symbols)):
        powers = [
            monomial[index]
            for monomial in leading
            if all(
                exponent == 0
                for other, exponent in enumerate(monomial)
                if other != index
            )
        ]
        bounds.append(min(powers))
    total = 1
    for bound in bounds:
        total *= bound
    if total > MAX_MONOMIALS:
        fail(
            "The system is too large to solve exactly.",
            position,
            "Reduce the degree or the number of variables.",
        )
    return sum(
        1
        for exponents in _exponents(bounds)
        if not any(
            all(e >= m for e, m in zip(exponents, monomial, strict=True))
            for monomial in leading
        )
    )


def _exponents(bounds: Sequence[int]) -> Iterator[tuple[int, ...]]:
    return product(*(range(bound) for bound in bounds))


def _is_zero(expression: sp.Expr, position: Position) -> bool:
    value = sp.expand(sp.radsimp(expression))
    if value == 0:
        return True
    decided = value.equals(0)
    if decided is None:
        _incomplete(position)
    return bool(decided)


def _satisfies(
    value: sp.Expr, property: AssumptionProperty | None, position: Position
) -> bool:
    if property is None:
        return True
    truth = getattr(sp.radsimp(sp.expand(value)), f"is_{property}")
    if truth is None:
        fail(
            f"Whether a solution is {property} could not be decided.",
            position,
            f"Remove the {property}(...) declaration to see every solution.",
        )
    return bool(truth)


def _incomplete(position: Position) -> NoReturn:
    fail(
        "Could not find every solution exactly.",
        position,
        "Lemma returns complete exact solution sets only; roots without a closed form in radicals are not supported.",
    )
