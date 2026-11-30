"""Scoped domain facts remain visible through composition and substitution."""

import pytest

from lemma_math import ErrorResult, MathResult, Session, ValueResult


def answer(session: Session, source: str) -> str:
    """Require a successful public display result."""
    result = session.eval_line(source)
    assert isinstance(result, MathResult), result
    return result.text


@pytest.mark.parametrize(
    "source,expected",
    [
        ("Assuming(Sqrt(x^2),real(x))", "Abs(x) where real(x)"),
        ("Assuming(Sqrt(x^2),positive(x))", "x where positive(x)"),
        ("Assuming(Sqrt(x^2),negative(x))", "-x where negative(x)"),
        ("Assuming(Sqrt(x^2),integer(x))", "Abs(x) where integer(x)"),
        ("Assuming(x/x,positive(x))", "1 where positive(x)"),
        ("Assuming(x>0,positive(x))", "true where positive(x)"),
        ("Assuming(x<0,positive(x))", "false where positive(x)"),
        ("Assuming(Piecewise(x,x>0,1/0),positive(x))", "x where positive(x)"),
        ("At(Assuming(Sqrt(x^2),real(x)),x=-3)", "3"),
        ("At(Assuming(Sqrt(x^2),positive(x)),x=3)", "3"),
        ("At(Assuming(Sqrt(x^2),negative(x)),x=-3)", "3"),
        ("At(Assuming(Sqrt(x^2),integer(x)),x=-3)", "3"),
        ("At(Assuming(x/x,positive(x)),x=y)", "1 where positive(y)"),
        ("Assuming(At(Sqrt(x^2),x=-2),positive(x))", "2 where positive(x)"),
    ],
)
def test_assumption_acceptance(source: str, expected: str) -> None:
    assert answer(Session(), source) == expected


def test_public_conditional_value_keeps_guard_only_free_names() -> None:
    from lemma_math import ConditionalValue, DomainAssumption, ScalarValue

    result = Session().evaluate("Assuming(x/x,positive(x))")
    assert isinstance(result, ValueResult), result
    assert isinstance(result.value, ConditionalValue)
    assert result.value.kind == "conditional"
    assert isinstance(result.value.value, ScalarValue)
    assert result.value.value.free_symbols == frozenset()
    assert result.value.free_symbols == frozenset({"x"})
    fact = result.value.assumptions[0]
    assert isinstance(fact, DomainAssumption)
    assert fact.property == "positive"
    assert fact.text == "positive(x)"
    assert fact.free_symbols == frozenset({"x"})


@pytest.mark.parametrize(
    "expression",
    [
        "a-a",
        "0*a",
        "a/a",
        "Sin(a)",
        "Cos(a)",
        "Sqrt(a)",
        "Approx(a)",
        "Approx(a)",
        "Simplify(a)",
        "Expand(a)",
        "Factor(a)",
        "a==a",
        "a>0",
    ],
)
def test_scalar_composition_cannot_drop_requirements(expression: str) -> None:
    session = Session()
    answer(session, "a=Assuming(x,positive(x))")
    result = session.evaluate(expression)
    assert isinstance(result, ValueResult), result
    assert result.value.kind == "conditional"
    assert "positive(x)" in result.presentation.text
    assert isinstance(session.evaluate(f"At({expression},x=-1)"), ErrorResult)


@pytest.mark.parametrize(
    "source",
    [
        "Assuming(x,positive(x),negative(x))",
        "Assuming(Assuming(x,negative(x)),positive(x))",
        "At(Assuming(1,positive(x)),x=0)",
        "At(Assuming(1,negative(x)),x=0)",
        "At(Assuming(1,real(x)),x=i)",
        "At(Assuming(1,real(x)),x=inf)",
        "At(Assuming(1,positive(x)),x=inf)",
        "At(Assuming(1,integer(x)),x=1/2)",
        "At(Assuming(1,integer(x)),x=i)",
        "Assuming(x,x>0)",
        "Assuming(x,positive(x+1))",
        "Assuming(x)",
        "Assuming(x,unknown(x))",
        "Assuming'(x,real(x))",
        "Assuming(Vector([x]),positive(x))",
    ],
)
def test_invalid_assumptions_are_located_values(source: str) -> None:
    result = Session().evaluate(source, line=8)
    assert isinstance(result, ErrorResult), result
    assert result.error.line == 8
    assert result.error.column >= 1
    assert result.error.suggestion


def test_assumption_scope_does_not_change_later_lines_or_bound_values() -> None:
    session = Session()
    answer(session, "Assuming(Sqrt(x^2),positive(x))")
    assert answer(session, "Sqrt(x^2)") == "sqrt(x**2)"
    answer(session, "x=-3")
    assert isinstance(session.evaluate("Assuming(x,positive(x))"), ErrorResult)
    assert answer(session, "x") == "-3"
    assert answer(session, "Assuming(Sqrt(x^2),real(x))") == "3"


def test_functions_capture_guards_and_discharge_numeric_arguments() -> None:
    session = Session()
    answer(session, "f(t)=Assuming(Sqrt(t^2),positive(t))")
    answer(session, "g=f")
    assert answer(session, "g(3)") == "3"
    assert isinstance(session.evaluate("g(-3)"), ErrorResult)
    assert answer(session, "g(y)") == "y where positive(y)"
    answer(session, "a=Assuming(x,positive(x))")
    answer(session, "h(t)=a+t")
    answer(session, "a=9")
    assert answer(session, "h(2)") == "x + 2 where positive(x)"
    assert isinstance(session.evaluate("At(h(2),x=-1)"), ErrorResult)


def test_scoped_property_names_preserve_existing_user_functions() -> None:
    session = Session()
    answer(session, "positive(x)=x>0")
    assert answer(session, "positive(3)") == "true"
    assert answer(session, "Assuming(Sqrt(x^2),positive(x))") == "x where positive(x)"


def test_failed_conditional_definition_preserves_previous_binding() -> None:
    session = Session()
    answer(session, "a=7")
    assert isinstance(
        session.evaluate("a=Assuming(x,positive(x),negative(x))"), ErrorResult
    )
    assert answer(session, "a") == "7"


@pytest.mark.parametrize(
    "expression",
    [
        "Vector([a])",
        "[a]",
        "Diff(a,x)",
        "Integrate(a,x)",
        "Sum(a,x,1,3)",
        "Solve a=4 for x",
        "Dot(Vector([1]),a)",
        "[1][a]",
    ],
)
def test_unsupported_conditional_consumers_never_silently_unwrap(
    expression: str,
) -> None:
    session = Session()
    answer(session, "a=Assuming(x^2,positive(x))")
    assert isinstance(session.evaluate(expression), ErrorResult)
