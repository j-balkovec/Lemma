"""Independent numeric, domain and resource oracles for pure plotting data."""

import math
from dataclasses import replace

import pytest
import sympy as sp

from lemma_math.ast import Position, Span
from lemma_math.plot_data import PlotData, SamplingPolicy
from lemma_math.plotting import sample_plot
from lemma_math.results import ErrorResult
from lemma_math.values import PlotValue, ScalarValue


def plot(
    expression: sp.Expr, lower: sp.Expr | None = None, upper: sp.Expr | None = None
) -> PlotValue:
    """Capture a backend expression without relying on the frontend under construction."""
    span = Span(Position(3, 7), Position(3, 12))
    return PlotValue(
        "x",
        (ScalarValue(expression),),
        ScalarValue(sp.Integer(-1) if lower is None else lower),
        ScalarValue(sp.Integer(1) if upper is None else upper),
        span,
        (span,),
        "plot(x)",
        "document",
        "revision-1",
    )


def data(value: PlotValue, policy: SamplingPolicy | None = None) -> PlotData:
    """Require successful sampling for an independent oracle."""
    result = sample_plot(value, policy)
    assert isinstance(result, PlotData), result
    return result


@pytest.mark.parametrize("power", [0, 1, 2, 3])
def test_polynomial_points_match_independent_arithmetic(power: int) -> None:
    result = data(plot(sp.Symbol("x") ** power))
    points = [point for segment in result.series[0].segments for point in segment]
    assert points and points[0][0] == -1 and points[-1][0] == 1
    assert all(
        math.isclose(y, x**power, rel_tol=1e-12, abs_tol=1e-12) for x, y in points
    )
    assert result.evaluations <= result.policy.max_evaluations


def test_trig_points_are_deterministic_and_finite() -> None:
    value = plot(sp.sin(sp.Symbol("x")), -sp.pi, sp.pi)
    first = data(value)
    assert first == data(value)
    assert first.source_span == value.span
    assert first.document_id == "document" and first.revision == "revision-1"
    for segment in first.series[0].segments:
        for x, y in segment:
            assert math.isfinite(x) and math.isfinite(y)
            assert math.isclose(y, math.sin(x), abs_tol=1e-12)


@pytest.mark.parametrize("expression", [1 / sp.Symbol("x"), sp.tan(sp.Symbol("x"))])
def test_known_poles_never_have_a_segment_across_them(expression: sp.Expr) -> None:
    result = data(plot(expression, -sp.pi, sp.pi))
    poles = [gap.lower for gap in result.gaps if gap.reason == "Known pole."]
    assert poles
    for segment in result.series[0].segments:
        for pole in poles:
            assert not (segment[0][0] < pole < segment[-1][0])


@pytest.mark.parametrize(
    "expression", [sp.sqrt(sp.Symbol("x")), sp.log(sp.Symbol("x"))]
)
def test_invalid_real_domain_is_a_gap_not_imaginary_projection(
    expression: sp.Expr,
) -> None:
    result = data(plot(expression))
    assert result.gaps and result.coverage != "sampled"
    points = [point for segment in result.series[0].segments for point in segment]
    assert points and all(x >= 0 for x, _ in points)
    assert all(math.isfinite(y) for _, y in points)


@pytest.mark.parametrize("expression", [sp.I, sp.sqrt(sp.Symbol("x"))])
def test_proved_empty_domain_returns_located_error(expression: sp.Expr) -> None:
    result = sample_plot(plot(expression, sp.Integer(-2), sp.Integer(-1)))
    assert isinstance(result, ErrorResult)
    assert result.error.message == "Plot has no real values in the requested interval."
    assert (result.error.line, result.error.column) == (3, 7)


def test_unknown_empty_sampling_does_not_claim_mathematical_emptiness() -> None:
    x = sp.Symbol("x")
    value = plot(sp.sqrt(sp.sin(100 * x) - sp.Rational(999999, 1000000)))
    result = data(value, SamplingPolicy(initial_points=3, max_evaluations=3))
    assert result.coverage == "unknown"
    assert not result.series[0].segments
    assert "No finite real samples were found; coverage is unknown." in result.warnings


def test_off_grid_probes_expose_regular_mesh_aliasing() -> None:
    x = sp.Symbol("x")
    result = data(plot(sp.sin(200 * x), sp.Integer(0), 2 * sp.pi))
    ys = [y for segment in result.series[0].segments for _, y in segment]
    assert ys and max(abs(y) for y in ys) > 0.5
    assert result.coverage == "unknown"
    assert any("budget" in warning for warning in result.warnings)


def test_oscillatory_singularity_is_bounded_and_warns() -> None:
    x = sp.Symbol("x")
    policy = SamplingPolicy(max_evaluations=257)
    result = data(plot(sp.sin(1 / x)), policy)
    assert result.evaluations <= 257
    assert result.coverage == "unknown"
    assert result.warnings
    assert all(
        math.isfinite(coordinate)
        for series in result.series
        for segment in series.segments
        for point in segment
        for coordinate in point
    )


@pytest.mark.parametrize(
    "policy",
    [
        SamplingPolicy(precision=True),
        SamplingPolicy(initial_points=1),
        SamplingPolicy(initial_points=10**12),
        SamplingPolicy(max_depth=-1),
        SamplingPolicy(absolute_tolerance=float("nan")),
        SamplingPolicy(absolute_tolerance=10**1000),
        SamplingPolicy(relative_tolerance=float("inf")),
        SamplingPolicy(max_points=0),
        SamplingPolicy(singularity_limit=10**12),
    ],
)
def test_invalid_policy_is_a_typed_error_before_allocating(
    policy: SamplingPolicy,
) -> None:
    result = sample_plot(plot(sp.Symbol("x")), policy)
    assert isinstance(result, ErrorResult)
    assert result.error.message == "Invalid plot sampling policy."


def test_aggregate_evaluations_and_vertices_are_bounded() -> None:
    value = plot(sp.Symbol("x") ** 2)
    value = replace(value, _curves=value._curves * 2, curve_spans=value.curve_spans * 2)
    policy = SamplingPolicy(max_total_evaluations=133, max_points=17)
    result = data(value, policy)
    assert result.evaluations <= 133
    assert (
        sum(len(segment) for series in result.series for segment in series.segments)
        <= 17
    )
    assert result.coverage == "unknown"


def test_curve_and_aggregate_budget_preflight() -> None:
    value = plot(sp.Symbol("x"))
    value = replace(value, _curves=value._curves * 3)
    for policy in (
        SamplingPolicy(max_curves=2),
        SamplingPolicy(max_total_evaluations=65),
    ):
        result = sample_plot(value, policy)
        assert isinstance(result, ErrorResult)
        assert result.error.message == "Plot exceeds the aggregate sampling limits."


def test_dense_tangent_poles_do_not_enumerate_unbounded_sets() -> None:
    result = data(
        plot(sp.tan(10**20 * sp.Symbol("x"))), SamplingPolicy(max_evaluations=65)
    )
    assert result.coverage == "unknown" and result.evaluations <= 65


def test_sampling_is_silent(capsys: pytest.CaptureFixture[str]) -> None:
    data(plot(sp.Symbol("x") ** 2))
    assert capsys.readouterr() == ("", "")


@pytest.mark.parametrize(
    ("lower", "upper"),
    [
        (sp.Integer(1), sp.Integer(1)),
        (sp.Integer(2), sp.Integer(1)),
        (-sp.oo, sp.Integer(1)),
        (sp.I, sp.Integer(1)),
        (sp.Integer(0), sp.Integer(10) ** 1000),
        (sp.Symbol("a"), sp.Integer(1)),
    ],
)
def test_unrepresentable_bounds_return_a_typed_error(
    lower: sp.Expr, upper: sp.Expr
) -> None:
    result = sample_plot(plot(sp.Symbol("x"), lower, upper))
    assert isinstance(result, ErrorResult)
    assert (result.error.line, result.error.column) == (3, 7)


def test_nonfinite_samples_never_reach_public_data() -> None:
    result = data(plot(sp.exp(1000 * sp.Symbol("x"))))
    assert result.coverage == "unknown"
    assert all(
        math.isfinite(coordinate)
        for series in result.series
        for segment in series.segments
        for point in segment
        for coordinate in point
    )


def test_no_plotting_library_or_source_evaluator_is_used(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def prohibited(*args: object, **kwargs: object) -> None:
        raise AssertionError("Source compilation must not be used by the sampler.")

    monkeypatch.setattr(sp, "lambdify", prohibited)
    result = data(plot(sp.Symbol("x") ** 2))
    assert result.series[0].segments


def test_unknown_quadratic_vertex_cannot_certify_empty_domain() -> None:
    # The bounded analytical helper must decline a proof when it cannot locate
    # the vertex; endpoint values alone do not bound a concave quadratic.
    from lemma_math.plotting import _polynomial_extrema

    x, center = sp.symbols("x center", real=True)
    assert (
        _polynomial_extrema(1 - (x - center) ** 2, x, sp.Integer(-1), sp.Integer(1))
        is None
    )
