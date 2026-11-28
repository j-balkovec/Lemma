"""Versioned plotting syntax, eager capture, diagnostics and display compatibility."""

import pytest
import sympy as sp

from lemma_math import (
    ErrorResult,
    FunctionValue,
    MathResult,
    PlotValue,
    Session,
    ValueResult,
    VectorValue,
    sample_plot,
)
from lemma_math.ast import Evaluate, Name, PlotExpr
from lemma_math.parser import parse_line


def _plot(session: Session, source: str) -> PlotValue:
    result = session.evaluate(source)
    assert isinstance(result, ValueResult), result
    assert isinstance(result.value, PlotValue), result
    return result.value


def test_plot_parser_keeps_local_binding_and_original_span() -> None:
    statement = parse_line("  plot(x^2,x,-2,2)", line=7)
    assert isinstance(statement, Evaluate)
    assert isinstance(statement.expression, PlotExpr)
    node = statement.expression
    assert isinstance(node.variable, Name)
    assert node.variable.name == "x"
    assert node.bounds is not None
    assert node.span is not None
    assert (node.span.start.line, node.span.start.column) == (7, 3)
    assert node.span.end.column == 19


def test_short_plot_has_exact_default_domain_and_compatible_summary() -> None:
    session = Session()
    result = session.evaluate("plot(x^2)")
    assert isinstance(result, ValueResult)
    assert isinstance(result.value, PlotValue)
    assert result.value.variable == "x"
    assert result.value.curve_count == 1
    assert result.value.domain == ("-10", "10")
    assert result.value.free_symbols == frozenset()
    assert result.presentation.text == "plot(1 curve, x in [-10, 10])"
    assert session.eval_line("plot(x^2)") == result.presentation


def test_plot_free_variable_inference_does_not_privilege_x() -> None:
    assert _plot(Session(), "plot(velocity^2)").variable == "velocity"


def test_explicit_binder_shadows_outer_values_without_mutation() -> None:
    for binding in ("x=3", "x=vector([3])"):
        session = Session()
        original = session.eval_line(binding)
        assert isinstance(original, MathResult)
        value = _plot(session, "plot(x^2,x,-2,2)")
        assert str(value._curves[0]._expression) == "x**2"
        result = session.eval_line("x")
        assert isinstance(result, MathResult)
        assert result.text == original.text.split(" = ", 1)[1]


def test_bounds_use_outer_environment_and_preserve_exact_numbers() -> None:
    session = Session()
    session.evaluate("x=3")
    value = _plot(session, "plot(x^2,x,-x,x)")
    assert value.domain == ("-3", "3")
    assert _plot(session, "plot(x,x,-pi,pi)").domain == ("-pi", "pi")


def test_plot_aliases_are_snapshots_and_preserve_source_identity() -> None:
    session = Session()
    session.evaluate("a=2")
    session.evaluate("f(t)=a*t^2")
    result = session.evaluate(
        "p=plot(f(x),x,-2,2)", line=8, document_id="model", revision="r1"
    )
    assert isinstance(result, ValueResult)
    assert isinstance(result.value, PlotValue)
    first = result.value
    session.evaluate("a=7")
    session.evaluate("f(t)=t")
    alias = _plot(session, "q=p")
    assert alias is first
    assert str(alias._curves[0]._expression) == "2*x**2"
    assert (alias.span.start.line, alias.document_id, alias.revision) == (
        8,
        "model",
        "r1",
    )


def test_stored_eager_value_does_not_recover_previously_bound_symbol() -> None:
    session = Session()
    session.evaluate("x=3")
    session.evaluate("a=x^2")
    assert str(_plot(session, "plot(a,x,-2,2)")._curves[0]._expression) == "9"
    result = session.evaluate("plot(x^2)")
    assert isinstance(result, ErrorResult)
    assert result.error.message == "No free plotting variable remains."


def test_multiple_scalar_curves_and_named_presentation() -> None:
    result = Session().evaluate("p=plot([sin(x),cos(x)],x,-pi,pi)")
    assert isinstance(result, ValueResult)
    assert isinstance(result.value, PlotValue)
    assert result.value.curve_count == 2
    assert result.presentation.text == "p = plot(2 curves, x in [-pi, pi])"


@pytest.mark.parametrize(
    ("source", "message"),
    [
        ("plot()", "Incorrect number of arguments for plot."),
        ("plot(x,x)", "Incorrect number of arguments for plot."),
        ("plot'(x)", "A plot cannot be differentiated with primes."),
        ("plot(x,x+1,0,1)", "A plotting variable must be a bare name."),
        ("plot(x+y)", "The plotting variable is ambiguous."),
        ("plot(3)", "No free plotting variable remains."),
        ("plot(a*x,x,-2,2)", "Unresolved plot parameters: a."),
        ("plot([],x,0,1)", "A plot requires a scalar or a nonempty list of scalars."),
        (
            "plot(vector([1]),x,0,1)",
            "A plot requires a scalar or a nonempty list of scalars.",
        ),
        ("plot(x,x,0,a)", "Plot bounds must be finite real numeric scalars."),
        ("plot(x,x,0,inf)", "Plot bounds must be finite real numeric scalars."),
        ("plot(x,x,0,i)", "Plot bounds must be finite real numeric scalars."),
        ("plot(x,x,2,1)", "Plot bounds must be increasing."),
        ("plot(x,x,1,1)", "Plot bounds must be increasing."),
    ],
)
def test_plot_diagnostics_are_values(source: str, message: str) -> None:
    result = Session().evaluate(source, line=11)
    assert isinstance(result, ErrorResult), result
    assert result.error.message == message
    assert result.error.line == 11
    assert result.error.suggestion


@pytest.mark.parametrize(
    "source",
    ["p+1", "[p]", "sin(p)", "at(p,x=2)", "f(t)=p", "f(t)=plot(t^2)"],
)
def test_plots_are_not_implicitly_mathematical_values(source: str) -> None:
    session = Session()
    session.evaluate("p=plot(x^2)")
    result = session.evaluate(source)
    assert isinstance(result, ErrorResult), result


def test_failed_plot_definition_preserves_previous_binding() -> None:
    session = Session()
    session.evaluate("p=3")
    assert isinstance(session.evaluate("p=plot(a*x,x,-1,1)"), ErrorResult)
    result = session.eval_line("p")
    assert isinstance(result, MathResult)
    assert result.text == "3"


@pytest.mark.parametrize(
    ("definition", "text"),
    [
        ("f(t)=sum(p,p,1,3)", "6"),
        ("f(t)=at(p,p=t)", "4"),
        ("f(p)=p^2", "16"),
    ],
)
def test_local_binders_shadow_outer_plot_values(definition: str, text: str) -> None:
    session = Session()
    session.evaluate("p=plot(x^2)")
    result = session.evaluate(definition)
    assert isinstance(result, ValueResult), result
    answer = session.eval_line("f(4)")
    assert isinstance(answer, MathResult), answer
    assert answer.text == text


def test_plot_cannot_be_rebound_as_variable_or_parameter() -> None:
    for source in ("plot=3", "f(plot)=plot+1", "plot(x,plot,0,1)"):
        assert isinstance(Session().evaluate(source), ErrorResult)


@pytest.mark.parametrize("source", ["  plot()", "  plot'(x)"])
def test_plot_form_failures_have_exact_callee_spans(source: str) -> None:
    result = Session().evaluate(source, line=7)
    assert isinstance(result, ErrorResult)
    assert (
        result.error.line,
        result.error.column,
        result.error.end_line,
        result.error.end_column,
    ) == (7, 3, 7, 7)


def test_plot_locations_count_pasted_symbols_as_original_code_points() -> None:
    source = "\tplot(θ^2,θ,0,a)"
    result = Session().evaluate(source, line=9)
    assert isinstance(result, ErrorResult)
    assert result.error.column == source.index("a") + 1
    assert result.error.end_column == source.index("a") + 2


def test_failed_deferred_sampling_preserves_plot_and_rejects_missing_curve() -> None:
    session = Session()
    value = _plot(session, "p=plot([x,i],x,-1,1)")
    assert isinstance(sample_plot(value), ErrorResult)
    assert _plot(session, "p") is value


def test_structured_function_metadata_is_conservative_but_results_are_exact() -> None:
    session = Session()
    result = session.evaluate("f(t)=diff(vector([t]),x)")
    assert isinstance(result, ValueResult)
    assert isinstance(result.value, FunctionValue)
    assert result.value.free_symbols == frozenset({"x"})
    answer = session.evaluate("f(3)")
    assert isinstance(answer, ValueResult)
    assert isinstance(answer.value, VectorValue)
    assert answer.value.free_symbols == frozenset()


def test_curve_limit_is_checked_before_evaluating_function_calls() -> None:
    source = "plot([" + ",".join(["missing(x)"] * 17) + "],x,-1,1)"
    result = Session().evaluate(source)
    assert isinstance(result, ErrorResult)
    assert result.error.message == "A plot has too many curves; the limit is 16."


def test_summary_failure_does_not_commit_a_plot_definition(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    session = Session()
    session.evaluate("p=3")

    def unavailable(value: object) -> str:
        raise ValueError("internal backend detail")

    with monkeypatch.context() as patch:
        patch.setattr(sp, "latex", unavailable)
        result = session.evaluate("p=plot(x^2)")
    assert isinstance(result, ErrorResult)
    assert "internal backend" not in result.error.message
    answer = session.eval_line("p")
    assert isinstance(answer, MathResult)
    assert answer.text == "3"
