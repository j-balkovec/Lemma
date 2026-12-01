"""Translate backend calculus answers into Lemma scalar, conditional or case-split values.

SymPy reports conditional answers as ``Piecewise`` objects whose conditions use
complex-analysis spellings such as ``Abs(arg(a)) < pi/2``. Lemma never shows
those spellings: each answer becomes an ordinary scalar, a value guarded by an
explicit predicate requirement, a case split, or a located error (v0.11).
"""

from collections.abc import Callable, Mapping
from typing import NoReturn

import sympy as sp
from sympy.core.relational import Relational

from .ast import Expr
from .errors import fail
from .values import (
    CaseBranch,
    CaseSplitValue,
    ConditionalValue,
    DomainAssumption,
    Otherwise,
    ScalarValue,
)

Recompute = Callable[[Mapping[sp.Symbol, sp.Expr]], sp.Expr]

_UNEVALUATED = (sp.Integral, sp.Limit, sp.Sum, sp.Product, sp.Derivative)
_UNREPRESENTABLE = (
    sp.arg,
    sp.re,
    sp.im,
    sp.polar_lift,
    sp.periodic_argument,
    sp.principal_branch,
    sp.exp_polar,
    sp.unpolarify,
)
_ORDERED = (sp.StrictGreaterThan, sp.GreaterThan, sp.StrictLessThan, sp.LessThan)


LEMMA_FUNCTIONS = (
    sp.exp,
    sp.log,
    sp.sin,
    sp.cos,
    sp.tan,
    sp.asin,
    sp.acos,
    sp.atan,
    sp.Abs,
    sp.Piecewise,
)


def writable(expression: sp.Basic) -> bool:
    """Whether every function in an expression has a Lemma spelling."""
    return all(
        isinstance(function, LEMMA_FUNCTIONS)
        for function in expression.atoms(sp.Function)
    )


def calculus_value(
    result: sp.Expr,
    node: Expr,
    recompute: Recompute | None = None,
    unevaluated: sp.Expr | None = None,
) -> ScalarValue | ConditionalValue | CaseSplitValue:
    """Convert one backend answer, or report why it cannot be stated in Lemma.

    An answer needing functions Lemma cannot write (erf, zeta, ...) stays as the
    unevaluated operation, so its text remains valid Lemma input (v0.12).
    """
    values = (
        [value for value, _ in result.args]
        if isinstance(result, sp.Piecewise)
        else [result]
    )
    if unevaluated is not None and not all(writable(value) for value in values):
        return ScalarValue(unevaluated)
    if result.has(sp.AccumBounds):
        fail(
            "The operation does not converge.",
            node.position,
            "The value oscillates; check the bounds or the expression.",
            span=node.span,
        )
    if result.has(sp.Piecewise):
        result = sp.piecewise_fold(result)
    if not isinstance(result, sp.Piecewise):
        return ScalarValue(_closed_form(result, node))
    evaluated: list[tuple[sp.Expr, sp.Basic]] = []
    previous: list[sp.Basic] = []
    unresolved_tail = False
    for index, (value, raw_condition) in enumerate(result.args):
        condition = lemma_condition(raw_condition, node)
        # Piecewise branches are ordered; make each one exclusive of earlier ones.
        effective = sp.And(condition, *(sp.Not(item) for item in previous))
        effective = sp.simplify_logic(effective) if previous else effective
        previous.append(condition)
        if effective is sp.false:
            continue
        if value.has(*_UNEVALUATED) and index == len(result.args) - 1:
            unresolved_tail = True
            if not evaluated:
                return ScalarValue(_closed_form(value, node))
            continue
        evaluated.append((_closed_form(value, node), effective))
    if unresolved_tail:
        if len(evaluated) > 1:
            fail(
                "The result has several convergence cases.",
                node.position,
                "Declare parameter signs with Assuming(...) so a single case applies.",
                span=node.span,
            )
        value, condition = evaluated[0]
        return ConditionalValue(
            ScalarValue(value),
            (
                DomainAssumption(
                    "predicate", condition, _otherwise(condition, recompute)
                ),
            ),
        )
    if len(evaluated) == 1:
        value, condition = evaluated[0]
        if condition is sp.true:
            return ScalarValue(value)
        return ConditionalValue(
            ScalarValue(value), (DomainAssumption("predicate", condition),)
        )
    return CaseSplitValue(
        tuple(CaseBranch(ScalarValue(value), cond) for value, cond in evaluated)
    )


def lemma_condition(condition: sp.Basic, node: Expr) -> sp.Basic:
    """Restate a backend condition as a Lemma predicate, or report it."""
    if condition is sp.true or condition is sp.false:
        return condition
    if isinstance(condition, sp.Not):
        return lemma_condition(sp.to_nnf(condition), node)
    if isinstance(condition, (sp.And, sp.Or)):
        return condition.func(
            *(lemma_condition(argument, node) for argument in condition.args)
        )
    if isinstance(condition, Relational):
        return _relation(condition, node)
    _unrepresentable(node)


def _relation(relation: Relational, node: Expr) -> sp.Basic:
    sides = (relation.lhs, relation.rhs)
    if any(side in (sp.oo, -sp.oo) for side in sides) and not all(
        side.is_number for side in sides
    ):
        # Finiteness of an ordinary scalar; Lemma scalars denote finite values.
        return sp.true
    relation = _real_line(relation)
    if any(side.has(*_UNREPRESENTABLE, *_UNEVALUATED) for side in relation.args):
        _unrepresentable(node)
    return _isolate(relation)


def _real_line(relation: Relational) -> sp.Basic:
    """Apply the v0.11 sufficient real-line rewrites of complex conditions."""
    left, right = relation.lhs, relation.rhs
    if (
        isinstance(left, sp.Abs)
        and isinstance(left.args[0], sp.arg)
        and right.is_number
    ):
        subject = left.args[0].args[0]
        if (
            isinstance(relation, sp.StrictLessThan)
            and right.is_positive
            and (right - sp.pi).is_nonpositive
        ) or (isinstance(relation, sp.Eq) and right.is_zero):
            return sp.Gt(subject, 0)
    if isinstance(left, sp.arg) and isinstance(relation, sp.Eq) and right.is_zero:
        return sp.Gt(left.args[0], 0)
    if isinstance(relation, _ORDERED):
        parts = relation.atoms(sp.re)
        if parts and not relation.has(sp.im, sp.arg):
            return relation.xreplace({part: part.args[0] for part in parts})
    return relation


def _isolate(relation: sp.Basic) -> sp.Basic:
    """Solve a relation linear in one symbol for that symbol, e.g. a - 1 > 0."""
    if not isinstance(relation, Relational):
        return relation
    difference = relation.lhs - relation.rhs
    symbols = difference.free_symbols
    if len(symbols) != 1:
        return relation
    symbol = next(iter(symbols))
    try:
        polynomial = sp.Poly(difference, symbol)
    except sp.PolynomialError:
        return relation
    lead = polynomial.LC()
    if polynomial.degree() != 1 or not lead.is_number or lead.is_zero is not False:
        return relation
    root = -polynomial.TC() / lead
    if isinstance(relation, _ORDERED):
        if lead.is_extended_real is not True:
            return relation
        if lead.is_negative:
            return relation.reversed.func(symbol, root)
    return relation.func(symbol, root)


def _otherwise(condition: sp.Basic, recompute: Recompute | None) -> Otherwise:
    region = sp.to_nnf(sp.Not(condition))
    unknown = Otherwise("no closed form is established otherwise")
    if recompute is None or not isinstance(condition, _ORDERED):
        return unknown
    symbol, bound = condition.lhs, condition.rhs
    if not isinstance(symbol, sp.Symbol) or bound.is_extended_real is not True:
        return unknown
    step = sp.Dummy("step", positive=True)
    below = isinstance(condition, (sp.StrictGreaterThan, sp.GreaterThan))
    points = [bound - step if below else bound + step]
    if isinstance(condition, (sp.StrictGreaterThan, sp.StrictLessThan)):
        points.append(bound)
    for point in points:
        try:
            value = recompute({symbol: point})
        except (NotImplementedError, ValueError, TypeError):
            return unknown
        if value not in (sp.oo, -sp.oo) and not value.has(sp.AccumBounds):
            return unknown
    return Otherwise("diverges for", region)


def _closed_form(value: sp.Expr, node: Expr) -> sp.Expr:
    if value.has(sp.Piecewise, *_UNREPRESENTABLE):
        _unrepresentable(node)
    return value


def _unrepresentable(node: Expr) -> NoReturn:
    fail(
        "The result's conditions cannot be stated in Lemma.",
        node.position,
        "Declare parameter properties with Assuming(..., positive(a)) or substitute values first.",
        span=node.span,
    )
