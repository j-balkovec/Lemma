"""Independent scoping, identity, host-context and conditional oracles."""

from pathlib import Path

import pytest
import sympy as sp

from lemma_math import (
    ConditionalValue,
    ErrorResult,
    MathResult,
    ScalarValue,
    Session,
    ValueResult,
)


def answer(session: Session, source: str) -> str:
    """Require a successful public display result."""
    result = session.eval_line(source)
    assert isinstance(result, MathResult), result
    return result.text


def test_assumption_example_executes() -> None:
    source = (Path(__file__).parent / "fixtures/programs/assumptions.txt").read_text()
    session = Session()
    for line, text in enumerate(source.splitlines(), 1):
        assert not isinstance(session.evaluate(text, line), ErrorResult)


def test_ambient_sympy_context_cannot_strengthen_local_assumptions() -> None:
    x = sp.Symbol("x")
    baseline = Session().evaluate("Assuming(Sqrt(x^2),real(x))")
    original = frozenset(sp.assumptions.global_assumptions)
    for fact in (sp.Q.positive(x), sp.Q.negative(x), sp.Q.integer(x)):
        with sp.assumptions.assuming(fact):
            before = frozenset(sp.assumptions.global_assumptions)
            assert Session().evaluate("Assuming(Sqrt(x^2),real(x))") == baseline
            assert frozenset(sp.assumptions.global_assumptions) == before
    assert frozenset(sp.assumptions.global_assumptions) == original


def test_scope_exit_restores_original_canonical_symbol_identity() -> None:
    x = sp.Symbol("x")
    result = Session().evaluate("Assuming(Sqrt(x^2),positive(x))")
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
    expression = f"Assuming(Assuming(Sqrt(x^2),{inner}(x)),{outer}(x))"
    result = session.evaluate(expression)
    assert isinstance(result, ValueResult), result
    assert isinstance(result.value, ConditionalValue)
    assert all("_" not in fact.text for fact in result.value.assumptions)
    assert isinstance(session.evaluate(f"At({expression},x=i)"), ErrorResult)


def test_calculus_substitution_binders_shadow_scope_symbols() -> None:
    session = Session()
    assert (
        answer(session, "Assuming(Integrate(Sqrt(x^2),x,-1,1),positive(x))")
        == "1 where positive(x)"
    )
    assert (
        answer(session, "Assuming(At(Sqrt(x^2),x=-2),positive(x))")
        == "2 where positive(x)"
    )
    assert (
        answer(session, "Assuming(Sum(x,x,-1,1),positive(x))") == "0 where positive(x)"
    )
    assert answer(session, "Sqrt(x^2)") == "sqrt(x**2)"


def test_conditional_replacements_and_simultaneous_swaps_keep_subjects_aligned() -> (
    None
):
    session = Session()
    answer(session, "a=Assuming(x-y,positive(x),negative(y))")
    assert answer(session, "At(a,x=y,y=x)") == "-x + y where positive(y), negative(x)"
    assert answer(session, "At(a,x=2,y=-3)") == "5"
    assert isinstance(session.evaluate("At(a,x=-2,y=3)"), ErrorResult)
    assert (
        answer(session, "At(a,x=Assuming(z,integer(z)),y=-1)")
        == "z + 1 where positive(z), integer(z)"
    )


def test_captured_conditions_are_independent_of_same_named_parameters() -> None:
    session = Session()
    answer(session, "a=Assuming(x,positive(x))")
    answer(session, "f(x)=a")
    assert answer(session, "f(-3)") == "x where positive(x)"
    assert answer(session, "At(f(-3),x=2)") == "2"
    assert isinstance(session.evaluate("At(f(-3),x=-2)"), ErrorResult)


def test_scoped_refinement_copies_captured_values_without_mutating_functions() -> None:
    session = Session()
    answer(session, "f(t)=Sqrt(t^2)")
    answer(session, "a=Sqrt(x^2)")
    assert answer(session, "Assuming(f(x),positive(x))") == "x where positive(x)"
    assert answer(session, "Assuming(a,real(x))") == "Abs(x) where real(x)"
    assert answer(session, "f(x)") == "sqrt(x**2)"
    assert answer(session, "a") == "sqrt(x**2)"


def test_conditional_truth_retains_requirements_through_short_circuiting() -> None:
    session = Session()
    answer(session, "p=Assuming(true,positive(x))")
    assert answer(session, "p or 1/0==0") == "true where positive(x)"
    assert answer(session, "not p") == "false where positive(x)"
    assert isinstance(session.evaluate("At(not p,x=-1)"), ErrorResult)
    assert answer(session, "false and Assuming(true,positive(x))") == "false"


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
    assert answer(session, f"At(Assuming(7,{property}(x)),x={valid})") == "7"
    assert isinstance(
        session.evaluate(f"At(Assuming(7,{property}(x)),x={invalid})"), ErrorResult
    )


def test_approximate_integer_is_not_silently_certified() -> None:
    result = Session().evaluate("At(Assuming(1,integer(x)),x=Approx(2))")
    assert isinstance(result, ValueResult)
    assert isinstance(result.value, ConditionalValue)
    assert result.value.assumptions[0].property == "integer"


@pytest.mark.parametrize(
    "source",
    [
        "Assuming(x)",
        "Assuming(x,real(x),negative(x),positive(x))",
    ],
)
def test_invalid_assumption_domains_error(source: str) -> None:
    assert isinstance(Session().evaluate(source), ErrorResult)


def test_private_scope_names_do_not_escape_diagnostics() -> None:
    result = Session().evaluate("Assuming([1][x],positive(x))", line=6)
    assert isinstance(result, ErrorResult)
    assert result.error.line == 6
    assert "_x" not in result.error.message
    assert "_x" not in result.error.suggestion
    assert "<scope:" not in result.error.message
    assert "<scope:" not in result.error.suggestion


@pytest.mark.parametrize(
    "source,subject",
    [
        ("Assuming(Vector([1])[x],positive(x))", "x"),
        ("Assuming(Vector([1])[x+1],positive(x))", "x + 1"),
        ("Assuming(Assuming(Vector([1])[x],positive(x)),integer(x))", "x"),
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
        ("Assuming(_x(1),positive(x))", "'_x' is not a defined function."),
        (
            "Assuming(Vector([1])[_x],positive(x))",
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
        expression = f"Assuming(1,positive(x{index}))" + (
            f"+a{index - 1}" if index else ""
        )
        answer(session, f"a{index}={expression}")
    assert "where" in answer(session, "a127+a127")
    result = session.evaluate("a127+Assuming(1,positive(extra))")
    assert isinstance(result, ErrorResult)
    assert result.error.message == "Too many retained assumptions; the limit is 128."


def test_assumption_diagnostics_keep_original_unicode_source_spans() -> None:
    source = "\tAssuming(θ,real(θ+1))"
    result = Session().evaluate(source, line=12)
    assert isinstance(result, ErrorResult)
    assert result.error.message == "Invalid assumption declaration."
    assert result.error.line == 12
    assert result.error.column == source.index("real") + 1
