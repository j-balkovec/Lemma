"""Independent scientific branch oracles and captured-value substitution limits."""

import math
from pathlib import Path

import pytest

from lemma_math import (
    BooleanValue,
    ErrorResult,
    MathResult,
    PlotData,
    PlotValue,
    SamplingPolicy,
    Session,
    ValueResult,
    sample_plot,
)


def answer(session: Session, source: str) -> str:
    """Require a successful public display result."""
    result = session.eval_line(source)
    assert isinstance(result, MathResult), result
    return result.text


def test_piecewise_example_runs_without_output(
    capsys: pytest.CaptureFixture[str],
) -> None:
    session = Session()
    source = (Path(__file__).parents[1] / "examples/conditions.txt").read_text()
    assert all(not isinstance(result, ErrorResult) for result in session.run(source))
    assert answer(session, "safe(0)") == "0"
    assert answer(session, "safe(2)") == "1/2"
    assert answer(session, "clip(3)") == "1"
    assert answer(session, "inside(0)") == "true"
    assert capsys.readouterr().out == ""


@pytest.mark.parametrize("time", [-2, 0, 1, 2, 3])
def test_accelerate_then_coast_has_exact_boundary_values(time: int) -> None:
    session = Session()
    answer(session, "a=3")
    answer(session, "stop=2")
    answer(session, "velocity(t)=piecewise(0,t<0,a*t,t<=stop,a*stop)")
    answer(session, "a=9")
    expected = 0 if time < 0 else 3 * min(time, 2)
    assert answer(session, f"velocity({time})") == str(expected)


@pytest.mark.parametrize(
    "source,boundaries",
    [
        ("plot(piecewise(-1,x<0,1),x,-1,1)", (0.0,)),
        ("plot(piecewise(-1,x<1/7,1),x,-1,1)", (1 / 7,)),
        ("plot(piecewise(1,x^2<1,0),x,-2,2)", (-1.0, 1.0)),
        ("plot(piecewise(1/x,x<0,0),x,-1,1)", (0.0,)),
    ],
)
def test_conditional_sampling_splits_known_boundaries(
    source: str,
    boundaries: tuple[float, ...],
) -> None:
    result = Session().evaluate(source)
    assert isinstance(result, ValueResult), result
    assert isinstance(result.value, PlotValue)
    data = sample_plot(result.value)
    assert isinstance(data, PlotData), data
    assert data.coverage == "unknown"
    assert data.series[0].segments
    for boundary in boundaries:
        assert any(
            math.isclose(gap.lower, boundary, abs_tol=1e-14) for gap in data.gaps
        )
        for segment in data.series[0].segments:
            assert not segment[0][0] < boundary < segment[-1][0]


def test_sampled_clip_values_match_independent_python_arithmetic() -> None:
    session = Session()
    answer(session, "clip(x)=piecewise(-1,x < -1,1,x > 1,x)")
    result = session.evaluate("plot(clip(x),x,-3,3)")
    assert isinstance(result, ValueResult)
    assert isinstance(result.value, PlotValue)
    first = sample_plot(result.value)
    assert isinstance(first, PlotData)
    assert first == sample_plot(result.value)
    for segment in first.series[0].segments:
        for x, y in segment:
            assert y == pytest.approx(max(-1.0, min(x, 1.0)), abs=1e-12)


def test_conditional_sampling_obeys_aggregate_budget() -> None:
    result = Session().evaluate("plot(piecewise(sin(1/x),x!=0,0),x,-1,1)")
    assert isinstance(result, ValueResult)
    assert isinstance(result.value, PlotValue)
    data = sample_plot(result.value, SamplingPolicy(max_evaluations=97, max_points=33))
    assert isinstance(data, PlotData)
    assert data.evaluations <= 97
    assert (
        sum(len(segment) for series in data.series for segment in series.segments) <= 33
    )
    assert data.coverage == "unknown"


def test_captured_substitution_does_not_replay_source_branch_order() -> None:
    session = Session()
    answer(session, "p=piecewise(1,x>0,2,y>0,3)")
    answer(session, "f(x,y)=piecewise(1,x>0,2,y>0,3)")
    assert answer(session, "f(1,i)") == "1"
    result = session.evaluate("at(p,x=1,y=i)")
    assert isinstance(result, ErrorResult)
    assert result.error.message == "Ordered comparisons require real operands."
    answer(session, "q=x!=0 and y>0")
    assert isinstance(session.evaluate("at(q,x=0,y=i)"), ErrorResult)


def test_simplified_values_do_not_retain_erased_domain_obligations() -> None:
    session = Session()
    assert answer(session, "at(x<0 or x>=0,x=i)") == "true"
    assert answer(session, "at(piecewise(1,x<0,1),x=i)") == "1"
    answer(session, "f(x)=x<0 or x>=0")
    assert isinstance(session.evaluate("f(i)"), ErrorResult)


def test_predicate_functions_keep_argument_symbols_out_of_local_binders() -> None:
    session = Session()
    answer(session, "p(t)=integrate(t+y,y,0,1)>0")
    assert answer(session, "p(y)") == "y + 1/2 > 0"
    answer(session, "swap(x,y)=x<y")
    assert answer(session, "swap(y,x)") == "y < x"
    answer(session, "invert(p)=not p")
    result = session.evaluate("invert(swap(y,x))")
    assert isinstance(result, ValueResult)
    assert isinstance(result.value, BooleanValue)
    assert result.value.free_symbols == frozenset({"x", "y"})


@pytest.mark.parametrize(
    "operation",
    [
        "diff(piecewise(x,x>0,0),x)",
        "integrate(piecewise(x,x>0,0),x)",
        "limit(piecewise(x,x>0,0),x,0)",
        "sum(piecewise(x,x>0,0),x,-1,1)",
        "g'(0)",
        "diff(saved,x)",
    ],
)
def test_piecewise_calculus_never_claims_a_classical_boundary_result(
    operation: str,
) -> None:
    session = Session()
    answer(session, "g(x)=piecewise(x,x>0,0)")
    answer(session, "saved=piecewise(x,x>0,0)")
    result = session.evaluate(operation)
    assert isinstance(result, ErrorResult)
    assert (
        result.error.message
        == "Calculus of piecewise expressions is not supported yet."
    )


def test_smooth_branches_and_unconditional_simplification_still_allow_calculus() -> (
    None
):
    session = Session()
    assert answer(session, "diff(piecewise(x^2,true,0),x)") == "2*x"
    answer(session, "g(x)=piecewise(diff(x^2,x),x>0,0)")
    assert answer(session, "g(2)") == "4"


def test_known_inactive_conditions_and_branches_are_skipped_in_concrete_calls() -> None:
    session = Session()
    answer(session, "f(x,y)=piecewise(1,x>0,1/0,y>0,2)")
    assert answer(session, "f(1,i)") == "1"
    answer(session, "g(x)=x>0 or i<0")
    assert answer(session, "g(1)") == "true"
    assert isinstance(session.evaluate("g(-1)"), ErrorResult)
