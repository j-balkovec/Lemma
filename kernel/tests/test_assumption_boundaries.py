"""Independent scoping, identity, host-context and conditional plot oracles."""

import math
from collections.abc import Callable
from pathlib import Path

import pytest
import sympy as sp

from lemma_math import (
    ConditionalValue,
    ErrorResult,
    MathResult,
    PlotData,
    PlotValue,
    ScalarValue,
    Session,
    ValueResult,
    sample_plot,
)


def answer(session: Session, source: str) -> str:
    """Require a successful public display result."""
    result = session.eval_line(source)
    assert isinstance(result, MathResult), result
    return result.text


def test_assumption_example_executes_and_retains_its_plot_domain() -> None:
    source = (Path(__file__).parents[1] / "examples/assumptions.txt").read_text()
    session = Session()
    plots = []
    for line, text in enumerate(source.splitlines(), 1):
        result = session.evaluate(text, line)
        assert not isinstance(result, ErrorResult), result
        if isinstance(result, ValueResult) and isinstance(result.value, PlotValue):
            plots.append(result.value)
    assert len(plots) == 1
    assert plots[0].assumptions[0].text == "positive(x)"
    data = sample_plot(plots[0])
    assert isinstance(data, PlotData)
    assert any(series.segments for series in data.series)


def test_ambient_sympy_context_cannot_strengthen_local_assumptions() -> None:
    x = sp.Symbol("x")
    baseline = Session().evaluate("assuming(sqrt(x^2),real(x))")
    original = frozenset(sp.assumptions.global_assumptions)
    for fact in (sp.Q.positive(x), sp.Q.negative(x), sp.Q.integer(x)):
        with sp.assumptions.assuming(fact):
            before = frozenset(sp.assumptions.global_assumptions)
            assert Session().evaluate("assuming(sqrt(x^2),real(x))") == baseline
            assert frozenset(sp.assumptions.global_assumptions) == before
    assert frozenset(sp.assumptions.global_assumptions) == original


def test_scope_exit_restores_original_canonical_symbol_identity() -> None:
    x = sp.Symbol("x")
    result = Session().evaluate("assuming(sqrt(x^2),positive(x))")
    assert isinstance(result, ValueResult)
    assert isinstance(result.value, ConditionalValue)
    assert isinstance(result.value.value, ScalarValue)
    assert result.value.value._expression is x
    assert result.value.assumptions[0]._expression is x
    assert not result.value.value._expression.has(sp.Dummy)


@pytest.mark.parametrize(
    "outer,inner", [("real", "positive"), ("positive", "real"), ("integer", "negative")]
)
def test_nested_scopes_refine_compatibly_and_keep_requirements(
    outer: str, inner: str
) -> None:
    session = Session()
    expression = f"assuming(assuming(sqrt(x^2),{inner}(x)),{outer}(x))"
    result = session.evaluate(expression)
    assert isinstance(result, ValueResult), result
    assert isinstance(result.value, ConditionalValue)
    assert all("_" not in fact.text for fact in result.value.assumptions)
    assert isinstance(session.evaluate(f"at({expression},x=i)"), ErrorResult)


def test_calculus_substitution_and_plot_binders_shadow_scope_symbols() -> None:
    session = Session()
    assert (
        answer(session, "assuming(integrate(sqrt(x^2),x,-1,1),positive(x))")
        == "1 where positive(x)"
    )
    assert (
        answer(session, "assuming(at(sqrt(x^2),x=-2),positive(x))")
        == "2 where positive(x)"
    )
    assert (
        answer(session, "assuming(sum(x,x,-1,1),positive(x))") == "0 where positive(x)"
    )
    assert answer(session, "sqrt(x^2)") == "sqrt(x**2)"


def test_conditional_replacements_and_simultaneous_swaps_keep_subjects_aligned() -> (
    None
):
    session = Session()
    answer(session, "a=assuming(x-y,positive(x),negative(y))")
    assert answer(session, "at(a,x=y,y=x)") == "-x + y where positive(y), negative(x)"
    assert answer(session, "at(a,x=2,y=-3)") == "5"
    assert isinstance(session.evaluate("at(a,x=-2,y=3)"), ErrorResult)
    assert (
        answer(session, "at(a,x=assuming(z,integer(z)),y=-1)")
        == "z + 1 where positive(z), integer(z)"
    )


def test_captured_conditions_are_independent_of_same_named_parameters() -> None:
    session = Session()
    answer(session, "a=assuming(x,positive(x))")
    answer(session, "f(x)=a")
    assert answer(session, "f(-3)") == "x where positive(x)"
    assert answer(session, "at(f(-3),x=2)") == "2"
    assert isinstance(session.evaluate("at(f(-3),x=-2)"), ErrorResult)


def test_scoped_refinement_copies_captured_values_without_mutating_functions() -> None:
    session = Session()
    answer(session, "f(t)=sqrt(t^2)")
    answer(session, "a=sqrt(x^2)")
    assert answer(session, "assuming(f(x),positive(x))") == "x where positive(x)"
    assert answer(session, "assuming(a,real(x))") == "Abs(x) where real(x)"
    assert answer(session, "f(x)") == "sqrt(x**2)"
    assert answer(session, "a") == "sqrt(x**2)"


def test_conditional_truth_retains_requirements_through_short_circuiting() -> None:
    session = Session()
    answer(session, "p=assuming(true,positive(x))")
    assert answer(session, "p or 1/0==0") == "true where positive(x)"
    assert answer(session, "not p") == "false where positive(x)"
    assert isinstance(session.evaluate("at(not p,x=-1)"), ErrorResult)
    assert answer(session, "false and assuming(true,positive(x))") == "false"


@pytest.mark.parametrize(
    "property,valid,invalid",
    [
        ("real", "-2", "i"),
        ("real", "0", "inf"),
        ("positive", "1/3", "0"),
        ("positive", "pi", "-1"),
        ("negative", "-1/3", "0"),
        ("integer", "-3", "1/2"),
        ("integer", "0", "sqrt(2)"),
    ],
)
def test_domain_boundaries_match_independent_exact_arithmetic(
    property: str, valid: str, invalid: str
) -> None:
    session = Session()
    assert answer(session, f"at(assuming(7,{property}(x)),x={valid})") == "7"
    assert isinstance(
        session.evaluate(f"at(assuming(7,{property}(x)),x={invalid})"), ErrorResult
    )


def test_approximate_integer_is_not_silently_certified() -> None:
    result = Session().evaluate("at(assuming(1,integer(x)),x=N(2))")
    assert isinstance(result, ValueResult)
    assert isinstance(result.value, ConditionalValue)
    assert result.value.assumptions[0].property == "integer"


@pytest.mark.parametrize(
    "property,condition",
    [
        ("positive", lambda point: point > 0),
        ("negative", lambda point: point < 0),
        ("real", lambda point: math.isfinite(point)),
    ],
)
def test_plot_points_respect_explicit_domains(
    property: str, condition: Callable[[float], bool]
) -> None:
    result = Session().evaluate(f"plot(assuming(sqrt(x^2),{property}(x)),x,-2,2)")
    assert isinstance(result, ValueResult), result
    assert isinstance(result.value, PlotValue)
    assert result.value.assumptions
    data = sample_plot(result.value)
    assert isinstance(data, PlotData), data
    assert data.coverage == "unknown"
    points = [
        point
        for series in data.series
        for segment in series.segments
        for point in segment
    ]
    assert points
    assert all(
        condition(x) and math.isclose(y, abs(x), abs_tol=1e-12) for x, y in points
    )
    assert any("assumptions" in warning for warning in data.warnings)


def test_guard_names_can_supply_the_only_plot_variable() -> None:
    result = Session().evaluate("plot(assuming(x/x,positive(x)))")
    assert isinstance(result, ValueResult)
    assert isinstance(result.value, PlotValue)
    assert result.value.variable == "x"
    data = sample_plot(result.value)
    assert isinstance(data, PlotData)
    assert all(
        x > 0 and y == 1
        for series in data.series
        for segment in series.segments
        for x, y in segment
    )


@pytest.mark.parametrize(
    "source",
    [
        "plot(assuming(x,integer(x)),x,-2,2)",
        "plot(x,x,assuming(-2,positive(y)),2)",
        "plot(assuming(x,positive(y)),x,-2,2)",
        "assuming(x)",
        "assuming(x,real(x),negative(x),positive(x))",
    ],
)
def test_unsupported_domains_and_unresolved_plot_parameters_error(source: str) -> None:
    assert isinstance(Session().evaluate(source), ErrorResult)


def test_private_scope_names_do_not_escape_diagnostics() -> None:
    result = Session().evaluate("assuming([1][x],positive(x))", line=6)
    assert isinstance(result, ErrorResult)
    assert result.error.line == 6
    assert "_x" not in result.error.message
    assert "_x" not in result.error.suggestion
    assert "<scope:" not in result.error.message
    assert "<scope:" not in result.error.suggestion


@pytest.mark.parametrize(
    "source,subject",
    [
        ("assuming(vector([1])[x],positive(x))", "x"),
        ("assuming(vector([1])[x+1],positive(x))", "x + 1"),
        ("assuming(assuming(vector([1])[x],positive(x)),integer(x))", "x"),
    ],
)
def test_scoped_index_errors_restore_display_normalized_temporary_names(
    source: str, subject: str
) -> None:
    result = Session().evaluate(source)
    assert isinstance(result, ErrorResult)
    assert (
        result.error.message
        == f"Index must be a concrete exact integer; got {subject}."
    )


@pytest.mark.parametrize(
    "source,message",
    [
        ("assuming(_x(1),positive(x))", "'_x' is not a defined function."),
        (
            "assuming(vector([1])[_x],positive(x))",
            "Index must be a concrete exact integer; got _x.",
        ),
    ],
)
def test_scope_error_normalization_preserves_real_underscore_identifiers(
    source: str, message: str
) -> None:
    result = Session().evaluate(source)
    assert isinstance(result, ErrorResult)
    assert result.error.message == message


def test_retained_fact_budget_is_enforced_after_deduplication() -> None:
    session = Session()
    for index in range(128):
        expression = f"assuming(1,positive(x{index}))" + (
            f"+a{index - 1}" if index else ""
        )
        answer(session, f"a{index}={expression}")
    assert "where" in answer(session, "a127+a127")
    result = session.evaluate("a127+assuming(1,positive(extra))")
    assert isinstance(result, ErrorResult)
    assert result.error.message == "Too many retained assumptions; the limit is 128."


def test_assumption_diagnostics_keep_original_unicode_source_spans() -> None:
    source = "\tassuming(θ,real(θ+1))"
    result = Session().evaluate(source, line=12)
    assert isinstance(result, ErrorResult)
    assert result.error.message == "Invalid assumption declaration."
    assert result.error.line == 12
    assert result.error.column == source.index("real") + 1
