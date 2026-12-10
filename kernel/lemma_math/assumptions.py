"""Local intrinsic-symbol refinement and explicit immutable domain requirements."""

from collections.abc import Callable, Iterable, Mapping

import sympy as sp

from .ast import Expr
from .conditions import replace_predicate, replace_scalar
from .errors import fail
from .structured import map_scalars
from .values import (
    ArgumentValue,
    BindingValue,
    BooleanValue,
    CaseBranch,
    CaseSplitValue,
    ConditionalValue,
    DomainAssumption,
    FunctionValue,
    ListValue,
    MathValue,
    MatrixValue,
    OperandValue,
    QuantityValue,
    ScalarValue,
    SolutionPoint,
    SolutionSetValue,
    VectorValue,
)


def fact_truth(fact: DomainAssumption) -> bool | None:
    """Check finite-real/sign/exact-integer facts without any global query context."""
    if fact.property == "nonzero":
        zero = fact._expression.is_zero
        return False if zero is True else True if zero is False else None
    if fact.property == "predicate":
        if fact._expression is sp.true:
            return True
        return False if fact._expression is sp.false else None
    result = getattr(fact._expression, f"is_{fact.property}")
    return True if result is True else False if result is False else None


def normalize(
    facts: tuple[DomainAssumption, ...], node: Expr
) -> tuple[DomainAssumption, ...]:
    """Discharge proved requirements, reject false ones and deduplicate unknowns."""
    result: list[DomainAssumption] = []
    seen: set[DomainAssumption] = set()
    properties: dict[sp.Expr, set[str]] = {}
    for fact in facts:
        truth = fact_truth(fact)
        if truth is False:
            fail(
                f"Assumption violated: {fact.text}.",
                node.position,
                "Use values satisfying every retained assumption, or choose a different scope.",
                span=node.span,
            )
        if truth is True:
            continue
        names = properties.setdefault(fact._expression, set())
        names.add(fact.property)
        if {"positive", "negative"} <= names:
            fail(
                "Contradictory assumptions.",
                node.position,
                "A value cannot be both strictly positive and strictly negative.",
                span=node.span,
            )
        if fact not in seen:
            if len(result) >= 128:
                fail(
                    "Too many retained assumptions; the limit is 128.",
                    node.position,
                    "Split the calculation into smaller scopes or establish some requirements with exact values.",
                    span=node.span,
                )
            seen.add(fact)
            result.append(fact)
    return tuple(result)


def split(value: OperandValue) -> tuple[ArgumentValue, tuple[DomainAssumption, ...]]:
    """Expose a flat payload and its requirements at an audited lifting boundary."""
    return (
        (value.value, value.assumptions)
        if isinstance(value, ConditionalValue)
        else (value, ())
    )


def guarded(
    value: OperandValue, facts: tuple[DomainAssumption, ...], node: Expr
) -> OperandValue:
    """Combine requirements without changing ordinary unconditional value kinds."""
    payload, inherited = split(value)
    remaining = normalize((*inherited, *facts), node)
    if not remaining:
        return payload
    if not isinstance(
        payload, (ScalarValue, BooleanValue, ListValue, VectorValue, MatrixValue)
    ):
        fail(
            "Conditional collections are not supported yet.",
            node.position,
            "Use conditional scalar results, or substitute values that establish their requirements first.",
            span=node.span,
        )
    return ConditionalValue(payload, remaining)


def map_operand(
    value: OperandValue, transform: Callable[[sp.Basic], sp.Basic], node: Expr
) -> OperandValue:
    """Transform payloads and fact subjects together, retaining a flat wrapper."""
    payload, facts = split(value)
    changed = tuple(
        DomainAssumption(fact.property, transform(fact._expression), fact.otherwise)
        for fact in facts
    )
    # Check requirements before transforming a potentially undefined payload.
    changed = normalize(changed, node)
    if isinstance(payload, BooleanValue):
        result: ArgumentValue = BooleanValue(transform(payload._expression))
    else:
        result = map_scalars(
            payload, lambda scalar: ScalarValue(transform(scalar._expression))
        )
    return guarded(result, changed, node)


def substitute(
    value: OperandValue,
    replacements: Mapping[sp.Symbol, sp.Expr],
    node: Expr,
    *,
    simultaneous: bool = False,
) -> OperandValue:
    """Substitute scalar subjects and payload simultaneously or hygienically."""
    payload, facts = split(value)
    changed = substitute_facts(facts, replacements, node, simultaneous=simultaneous)
    if isinstance(payload, BooleanValue):
        result: ArgumentValue = replace_predicate(
            payload, replacements, node, simultaneous=simultaneous
        )
    else:
        result = _replace_payload(payload, replacements, node, simultaneous)
    return guarded(result, changed, node)


def substitute_facts(
    facts: tuple[DomainAssumption, ...],
    replacements: Mapping[sp.Symbol, sp.Expr],
    node: Expr,
    *,
    simultaneous: bool = False,
) -> tuple[DomainAssumption, ...]:
    """Substitute requirements, reporting a violated one before any payload."""
    changed = tuple(
        DomainAssumption(
            fact.property,
            replace_predicate(
                BooleanValue(fact._expression),
                replacements,
                node,
                simultaneous=simultaneous,
            )._expression
            if fact.property == "predicate"
            else replace_scalar(
                fact._expression, replacements, node, simultaneous=simultaneous
            ),
            fact.otherwise,
        )
        for fact in facts
    )
    for original, updated in zip(facts, changed, strict=True):
        if (
            original.property in {"nonzero", "predicate"}
            and fact_truth(updated) is False
        ):
            fail(
                f"Assumption violated: {original.text}.",
                node.position,
                "Use values satisfying every retained assumption.",
                span=node.span,
            )
    return normalize(changed, node)


def _replace_payload(
    payload: MathValue,
    replacements: Mapping[sp.Symbol, sp.Expr],
    node: Expr,
    simultaneous: bool,
) -> MathValue:
    return map_scalars(
        payload,
        lambda scalar: ScalarValue(
            replace_scalar(
                scalar._expression, replacements, node, simultaneous=simultaneous
            )
        ),
    )


def scope_symbols(
    facts: tuple[DomainAssumption, ...], node: Expr
) -> dict[sp.Symbol, sp.Symbol]:
    """Create private temporary symbols for compatible simple-symbol requirements."""
    flags: dict[sp.Symbol, dict[str, bool]] = {}
    for fact in normalize(facts, node):
        if fact.property in {"nonzero", "predicate"}:
            continue
        subject = fact._expression
        if isinstance(subject, sp.Symbol):
            flags.setdefault(subject, dict(subject.assumptions0))[fact.property] = True
    try:
        return {
            symbol: sp.Dummy(f"<scope:{symbol.name}>", **properties)
            for symbol, properties in flags.items()
        }
    except ValueError:
        fail(
            "Contradictory assumptions.",
            node.position,
            "Use compatible real, sign and integer facts.",
            span=node.span,
        )


def scoped(
    value: BindingValue, symbols: Mapping[sp.Symbol, sp.Symbol], node: Expr
) -> BindingValue:
    """Refine copied values without rewriting functions or bound CAS variables."""
    if not symbols or isinstance(
        value,
        (FunctionValue, CaseSplitValue, SolutionSetValue, SolutionPoint, QuantityValue),
    ):
        # Case splits are rejected by every consumer except At, never refined.
        return value
    return map_operand(
        value, lambda expression: expression.subs(symbols, simultaneous=True), node
    )


def guarded_cases(
    value: CaseSplitValue, facts: tuple[DomainAssumption, ...], node: Expr
) -> CaseSplitValue:
    """Attach inherited requirements to every branch of a case split."""
    return CaseSplitValue(value.branches, normalize((*value.assumptions, *facts), node))


def select_case(
    value: CaseSplitValue,
    replacements: Mapping[sp.Symbol, sp.Expr],
    node: Expr,
) -> OperandValue | CaseSplitValue:
    """Substitute into every branch, keeping only branches that may still apply."""
    # Shared requirements are checked before any branch is considered.
    facts = substitute_facts(value.assumptions, replacements, node, simultaneous=True)
    remaining: list[CaseBranch] = []
    for branch in value.branches:
        condition = replace_predicate(
            BooleanValue(branch.condition), replacements, node, simultaneous=True
        )
        if condition.truth is False:
            continue
        # Substitute the payload only once its own branch is possible.
        payload = _replace_payload(branch.value, replacements, node, True)
        assert isinstance(payload, (ScalarValue, ListValue))
        if condition.truth is True:
            return guarded(payload, facts, node)
        remaining.append(CaseBranch(payload, condition._expression))
    if not remaining:
        fail(
            "No case applies after substitution.",
            node.position,
            "Substitute values that satisfy one of the case conditions.",
            span=node.span,
        )
    if len(remaining) == 1:
        return guarded(
            remaining[0].value,
            (*facts, DomainAssumption("predicate", remaining[0].condition)),
            node,
        )
    return CaseSplitValue(tuple(remaining), facts)


def erased_denominators(
    replacements: Iterable[sp.Expr], result: OperandValue
) -> tuple[DomainAssumption, ...]:
    """Keep nonzero requirements for substituted denominators the result lost (v0.11)."""
    candidates: list[sp.Expr] = []
    for value in replacements:
        if not isinstance(value, sp.Expr) or not value.free_symbols:
            continue
        denominator = sp.fraction(sp.together(value) if value.is_Add else value)[1]
        if denominator == 1:
            continue
        try:
            factors = [factor for factor, _ in sp.factor_list(denominator)[1]]
        except (sp.PolynomialError, NotImplementedError):
            factors = [denominator]
        candidates.extend(
            factor
            for factor in factors
            if factor.free_symbols and factor.is_zero is not False
        )
    if not candidates:
        return ()
    payload, _ = split(result)
    leaves: list[sp.Expr] = []

    def collect(scalar: ScalarValue) -> ScalarValue:
        leaves.append(scalar._expression)
        return scalar

    if not isinstance(payload, BooleanValue):
        map_scalars(payload, collect)
    shown = [sp.fraction(sp.together(leaf))[1] for leaf in leaves]
    return tuple(
        DomainAssumption("nonzero", factor)
        for factor in dict.fromkeys(candidates)
        if not any(_divides(factor, denominator) for denominator in shown)
    )


def _divides(factor: sp.Expr, denominator: sp.Expr) -> bool:
    return bool(sp.fraction(sp.cancel(denominator / factor))[1] == 1)


def cas_symbol_names(value: OperandValue | CaseSplitValue) -> frozenset[str]:
    """Names of free CAS symbols in a payload, its requirements or case conditions."""
    symbols: set[sp.Symbol] = set()

    def collect(scalar: ScalarValue) -> ScalarValue:
        symbols.update(scalar._expression.free_symbols)
        return scalar

    if isinstance(value, CaseSplitValue):
        for branch in value.branches:
            map_scalars(branch.value, collect)
            symbols |= branch.condition.free_symbols
    else:
        payload, facts = split(value)
        for fact in facts:
            symbols |= fact._expression.free_symbols
        if isinstance(payload, BooleanValue):
            symbols |= payload._expression.free_symbols
        else:
            map_scalars(payload, collect)
    names = set()
    for symbol in symbols:
        name = symbol.name
        # Scoped refinement symbols are spelled "<scope:x>" (see scope_symbols).
        if name.startswith("<scope:") and name.endswith(">"):
            name = name[len("<scope:") : -1]
        names.add(name)
    return frozenset(names)
