"""Pure deterministic real-curve sampling, with explicit limits and uncertainty.

Finite sampling never certifies continuity or complete feature discovery. The
host must show warnings and impose its own process deadline: an evaluation count
cannot interrupt an individual symbolic operation.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import sympy as sp
from sympy.core.relational import Relational

from .assumptions import fact_truth
from .ast import Span
from .plot_data import PlotData, PlotGap, PlotSeries, SamplingPolicy, Segment
from .results import ErrorResult, MathError
from .values import DomainAssumption, PlotValue


def _error(message: str, suggestion: str, span: Span) -> ErrorResult:
    return ErrorResult(
        MathError(
            message,
            span.start.line,
            span.start.column,
            suggestion,
            span.end.line,
            span.end.column,
        )
    )


def _valid_policy(policy: SamplingPolicy) -> bool:
    integers = (
        (policy.precision, 2, 100),
        (policy.initial_points, 3, 4097),
        (policy.max_depth, 0, 16),
        (policy.max_evaluations, 3, 1_000_000),
        (policy.max_total_evaluations, 3, 1_000_000),
        (policy.max_curves, 1, 256),
        (policy.max_points, 2, 1_000_000),
        (policy.singularity_limit, 1, 1024),
    )
    return (
        all(
            type(value) is int and lower <= value <= upper
            for value, lower, upper in integers
        )
        and policy.initial_points <= policy.max_evaluations
        and all(
            isinstance(value, (int, float))
            and not isinstance(value, bool)
            and math.isfinite(value)
            and value > 0
            for value in (policy.absolute_tolerance, policy.relative_tolerance)
        )
    )


def _finite_real(expression: sp.Expr, precision: int) -> float | None:
    numeric = expression.evalf(precision)
    if numeric.is_real is not True or numeric.is_finite is not True:
        return None
    result = float(numeric)
    return result if math.isfinite(result) else None


def _polynomial_extrema(
    expression: sp.Expr, variable: sp.Symbol, lower: sp.Expr, upper: sp.Expr
) -> tuple[sp.Expr, ...] | None:
    polynomial = expression.as_poly(variable)
    if polynomial is None or polynomial.degree() > 2:
        return None
    candidates = [lower, upper]
    if polynomial.degree() == 2:
        vertex = -polynomial.nth(1) / (2 * polynomial.nth(2))
        from_lower = (vertex - lower).is_nonnegative
        from_upper = (upper - vertex).is_nonnegative
        if from_lower is True and from_upper is True:
            candidates.append(vertex)
        elif from_lower is not False and from_upper is not False:
            # Missing a possibly interior maximum cannot establish emptiness.
            return None
    return tuple(expression.subs(variable, candidate) for candidate in candidates)


def _proved_empty(
    expression: sp.Expr, variable: sp.Symbol, lower: sp.Expr, upper: sp.Expr
) -> bool:
    if not expression.free_symbols:
        return expression.is_real is False or expression.is_finite is False
    if sp.count_ops(expression) > 256:
        return False
    for power in expression.atoms(sp.Pow):
        exponent = power.exp
        if not isinstance(exponent, sp.Rational) or exponent.q % 2:
            continue
        extrema = _polynomial_extrema(power.base, variable, lower, upper)
        if extrema and all(item.is_negative is True for item in extrema):
            # An even root as a factor can cancel in a larger expression; only
            # certify the root itself, not arbitrary expressions containing it.
            if expression == power:
                return True
    if expression.func == sp.log:
        extrema = _polynomial_extrema(expression.args[0], variable, lower, upper)
        return bool(extrema) and all(
            item.is_nonpositive is True for item in extrema or ()
        )
    return False


def _known_poles(
    expression: sp.Expr,
    variable: sp.Symbol,
    lower: float,
    upper: float,
    policy: SamplingPolicy,
) -> tuple[tuple[float, ...], bool]:
    """Handle low-degree denominator roots and affine tangent poles only."""
    if sp.count_ops(expression) > 256:
        return (), True
    poles: set[float] = set()
    unknown = False
    denominator = expression.as_numer_denom()[1]
    if denominator.has(variable):
        polynomial = denominator.as_poly(variable)
        if polynomial is not None and polynomial.degree() <= 2:
            for root in sp.roots(polynomial):
                numeric = _finite_real(root, policy.precision)
                if numeric is not None and lower <= numeric <= upper:
                    poles.add(numeric)
        else:
            unknown = True
    for tangent in expression.atoms(sp.tan):
        polynomial = tangent.args[0].as_poly(variable)
        if polynomial is None or polynomial.degree() != 1:
            unknown = True
            continue
        slope = _finite_real(polynomial.nth(1), policy.precision)
        offset = _finite_real(polynomial.nth(0), policy.precision)
        if slope is None or offset is None or slope == 0:
            unknown = True
            continue
        first, last = sorted((slope * lower + offset, slope * upper + offset))
        if not math.isfinite(first) or not math.isfinite(last):
            unknown = True
            continue
        start = math.ceil((first - math.pi / 2) / math.pi)
        stop = math.floor((last - math.pi / 2) / math.pi)
        if stop - start + 1 > policy.singularity_limit:
            return tuple(sorted(poles)), True
        for index in range(start, stop + 1):
            point = ((index + 0.5) * math.pi - offset) / slope
            if lower <= point <= upper:
                poles.add(point)
    if len(poles) > policy.singularity_limit:
        return (), True
    return tuple(sorted(poles)), unknown


def _piecewise_breaks(
    expression: sp.Expr,
    variable: sp.Symbol,
    lower: float,
    upper: float,
    policy: SamplingPolicy,
) -> tuple[tuple[float, ...], tuple[float, ...], bool]:
    """Find bounded polynomial switch points and branch poles without certifying coverage."""
    if not expression.has(sp.Piecewise):
        return (), (), False
    if sp.count_ops(expression) > 256:
        return (), (), True
    switches: set[float] = set()
    poles: set[float] = set()
    for piece in expression.atoms(sp.Piecewise):
        for branch, condition in piece.args:
            found, _ = _known_poles(branch, variable, lower, upper, policy)
            poles.update(found)
            for relation in condition.atoms(Relational):
                polynomial = (relation.lhs - relation.rhs).as_poly(variable)
                if polynomial is None or polynomial.degree() > 2:
                    continue
                for root in sp.roots(polynomial):
                    numeric = _finite_real(root, policy.precision)
                    if numeric is not None and lower <= numeric <= upper:
                        switches.add(numeric)
    if len(switches | poles) > policy.singularity_limit:
        return (), (), True
    return tuple(sorted(switches)), tuple(sorted(poles)), True


@dataclass(slots=True)
class _Budget:
    policy: SamplingPolicy
    evaluations: int = 0
    points: int = 0
    exhausted: bool = False


@dataclass(slots=True)
class _CurveSampler:
    expression: sp.Expr
    variable: sp.Symbol
    index: int
    budget: _Budget
    assumptions: tuple[DomainAssumption, ...] = ()
    cache: dict[float, float | None] = field(default_factory=dict)
    evaluations: int = 0
    gaps: list[PlotGap] = field(default_factory=list)
    segments: list[Segment] = field(default_factory=list)
    current: list[tuple[float, float]] = field(default_factory=list)
    unresolved: bool = False

    def evaluate(self, point: float) -> float | None:
        if point in self.cache:
            return self.cache[point]
        policy = self.budget.policy
        if (
            self.evaluations >= policy.max_evaluations
            or self.budget.evaluations >= policy.max_total_evaluations
        ):
            self.budget.exhausted = True
            return None
        self.evaluations += 1
        self.budget.evaluations += 1
        try:
            numeric_point = sp.Float(point, policy.precision)
            if any(
                fact_truth(
                    DomainAssumption(
                        fact.property,
                        fact._expression.subs(self.variable, numeric_point),
                    )
                )
                is not True
                for fact in self.assumptions
            ):
                value = None
            else:
                value = _finite_real(
                    self.expression.subs(self.variable, numeric_point), policy.precision
                )
        except Exception:
            # A backend numeric failure is an invalid sample, never a host crash.
            value = None
        self.cache[point] = value
        return value

    def flush(self) -> None:
        if self.current:
            self.segments.append(tuple(self.current))
            self.current = []

    def gap(self, lower: float, upper: float, reason: str) -> None:
        self.flush()
        if (
            self.gaps
            and self.gaps[-1].upper == lower
            and self.gaps[-1].reason == reason
        ):
            previous = self.gaps[-1]
            self.gaps[-1] = PlotGap(self.index, previous.lower, upper, reason)
        else:
            self.gaps.append(PlotGap(self.index, lower, upper, reason))

    def append(self, points: tuple[tuple[float, float], ...]) -> None:
        for point in points:
            if self.current and self.current[-1] == point:
                continue
            if self.budget.points >= self.budget.policy.max_points:
                self.budget.exhausted = True
                self.unresolved = True
                self.flush()
                return
            self.current.append(point)
            self.budget.points += 1

    def interval(self, lower: float, upper: float, depth: int = 0) -> None:
        if lower >= upper:
            return
        # Off-center probes expose oscillations that vanish at regular mesh and
        # midpoint samples, without adding nondeterministic random sampling.
        positions = (
            lower,
            lower * 0.7886751345948129 + upper * 0.2113248654051871,
            lower * 0.5 + upper * 0.5,
            lower * 0.2113248654051871 + upper * 0.7886751345948129,
            upper,
        )
        values = tuple(self.evaluate(point) for point in positions)
        finite = all(value is not None for value in values)
        if not any(value is not None for value in values):
            self.unresolved = True
            self.gap(lower, upper, "No finite real samples; coverage unknown.")
            return
        acceptable = finite
        if finite:
            first, last = values[0], values[-1]
            assert first is not None and last is not None
            for point, value in zip(positions[1:-1], values[1:-1], strict=True):
                assert value is not None
                fraction = (point - lower) / (upper - lower)
                predicted = (1 - fraction) * first + fraction * last
                tolerance = self.budget.policy.absolute_tolerance + (
                    self.budget.policy.relative_tolerance
                    * max(abs(first), abs(last), abs(value))
                )
                if not math.isfinite(predicted) or abs(value - predicted) > tolerance:
                    acceptable = False
                    break
        if acceptable:
            self.append(
                tuple(
                    (point, value)
                    for point, value in zip(positions, values, strict=True)
                    if value is not None
                )
            )
            return
        midpoint = positions[2]
        if (
            depth >= self.budget.policy.max_depth
            or self.budget.exhausted
            or midpoint in (lower, upper)
        ):
            self.unresolved = True
            # Keep isolated valid probes, but never draw an unresolved bridge.
            self.gap(lower, upper, "Refinement limit; coverage unknown.")
            for point, value in zip(positions, values, strict=True):
                if value is not None:
                    self.append(((point, value),))
                    self.flush()
            return
        self.interval(lower, midpoint, depth + 1)
        self.interval(midpoint, upper, depth + 1)

    def sample(
        self,
        lower: float,
        upper: float,
        poles: tuple[float, ...],
        switches: tuple[float, ...] = (),
    ) -> None:
        policy = self.budget.policy
        cuts = set(poles) | set(switches)
        mesh = tuple(
            lower * (1 - index / (policy.initial_points - 1))
            + upper * (index / (policy.initial_points - 1))
            for index in range(policy.initial_points)
        )
        for point in mesh:
            if point not in cuts:
                self.evaluate(point)
        boundaries = sorted(set(mesh).union(cuts))
        for first, last in zip(boundaries[:-1], boundaries[1:], strict=True):
            start = math.nextafter(first, last) if first in cuts else first
            end = math.nextafter(last, first) if last in cuts else last
            if first in cuts:
                self.gap(
                    first,
                    first,
                    "Known pole." if first in poles else "Piecewise boundary.",
                )
            self.interval(start, end)
            if last in cuts:
                self.gap(
                    last,
                    last,
                    "Known pole." if last in poles else "Piecewise boundary.",
                )
        self.flush()


def sample_plot(
    value: PlotValue, policy: SamplingPolicy | None = None
) -> PlotData | ErrorResult:
    """Sample captured curves without I/O, generated source, or global state.

    Invalid policies return ``Invalid plot sampling policy.`` Proven empty real
    domains return ``Plot has no real values in the requested interval.`` Finding
    no finite samples alone returns empty data with unknown coverage instead.
    """
    chosen = SamplingPolicy() if policy is None else policy
    try:
        valid = isinstance(chosen, SamplingPolicy) and _valid_policy(chosen)
    except (ArithmeticError, TypeError, ValueError):
        valid = False
    if not valid:
        return _error(
            "Invalid plot sampling policy.",
            "Use finite positive tolerances and integer sampling limits within the documented bounds.",
            value.span,
        )
    if (
        value.curve_count == 0
        or value.curve_count > chosen.max_curves
        or value.curve_count * chosen.initial_points > chosen.max_total_evaluations
    ):
        return _error(
            "Plot exceeds the aggregate sampling limits.",
            "Reduce the curve count or increase the sampling limits within the documented bounds.",
            value.span,
        )
    try:
        lower = _finite_real(value._lower._expression, chosen.precision)
        upper = _finite_real(value._upper._expression, chosen.precision)
        if (
            lower is None
            or upper is None
            or lower >= upper
            or not math.isfinite(upper - lower)
        ):
            return _error(
                "Plot bounds cannot be represented as a finite increasing numeric interval.",
                "Choose finite increasing bounds within the numeric sampling range.",
                value.span,
            )
        variable = sp.Symbol(value.variable)
        budget = _Budget(chosen)
        series: list[PlotSeries] = []
        gaps: list[PlotGap] = []
        warnings = ["Finite sampling cannot certify all features or continuity."]
        if value.assumptions:
            warnings.append(
                "Explicit assumptions restrict the plotted domain; coverage is unknown."
            )
        analysis_unknown = bool(value.assumptions)
        unresolved = False
        for index, curve in enumerate(value._curves, start=1):
            expression = curve._expression
            if _proved_empty(
                expression, variable, value._lower._expression, value._upper._expression
            ):
                span = (
                    value.curve_spans[index - 1]
                    if index <= len(value.curve_spans)
                    else value.span
                )
                return _error(
                    "Plot has no real values in the requested interval.",
                    "Choose a real-valued expression or an interval in its real domain.",
                    span,
                )
            poles, unknown = _known_poles(expression, variable, lower, upper, chosen)
            switches, branch_poles, conditional = _piecewise_breaks(
                expression, variable, lower, upper, chosen
            )
            poles = tuple(sorted(set(poles) | set(branch_poles)))
            analysis_unknown = analysis_unknown or unknown or conditional
            sampler = _CurveSampler(
                expression, variable, index, budget, value.assumptions
            )
            sampler.sample(lower, upper, poles, switches)
            series.append(PlotSeries(sp.sstr(expression), tuple(sampler.segments)))
            gaps.extend(sampler.gaps)
            unresolved = unresolved or sampler.unresolved
        if budget.exhausted:
            warnings.append("Sampling budget exhausted; coverage is unknown.")
        if analysis_unknown:
            warnings.append(
                "Symbolic pole analysis is incomplete; coverage is unknown."
            )
        if unresolved:
            warnings.append("Some intervals remain unresolved; coverage is unknown.")
        if not any(item.segments for item in series):
            warnings.append("No finite real samples were found; coverage is unknown.")
        return PlotData(
            value.variable,
            (lower, upper),
            tuple(series),
            tuple(gaps),
            tuple(warnings),
            budget.evaluations,
            chosen,
            "unknown"
            if budget.exhausted or analysis_unknown or unresolved
            else "partial"
            if gaps
            else "sampled",
            value.span,
            value.document_id,
            value.revision,
        )
    except Exception:
        return _error(
            "Plot sampling failed in the algebra backend.",
            "Simplify the expression or choose a smaller real interval.",
            value.span,
        )
