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
        ("assuming(sqrt(x^2),real(x))", "Abs(x) where real(x)"),
        ("assuming(sqrt(x^2),positive(x))", "x where positive(x)"),
        ("assuming(sqrt(x^2),negative(x))", "-x where negative(x)"),
        ("assuming(sqrt(x^2),integer(x))", "Abs(x) where integer(x)"),
        ("assuming(x/x,positive(x))", "1 where positive(x)"),
        ("assuming(x>0,positive(x))", "true where positive(x)"),
        ("assuming(x<0,positive(x))", "false where positive(x)"),
        ("assuming(piecewise(x,x>0,1/0),positive(x))", "x where positive(x)"),
        ("at(assuming(sqrt(x^2),real(x)),x=-3)", "3"),
        ("at(assuming(sqrt(x^2),positive(x)),x=3)", "3"),
        ("at(assuming(sqrt(x^2),negative(x)),x=-3)", "3"),
        ("at(assuming(sqrt(x^2),integer(x)),x=-3)", "3"),
        ("at(assuming(x/x,positive(x)),x=y)", "1 where positive(y)"),
        ("assuming(at(sqrt(x^2),x=-2),positive(x))", "2 where positive(x)"),
    ],
)
def test_assumption_acceptance(source: str, expected: str) -> None:
    assert answer(Session(), source) == expected


def test_public_conditional_value_keeps_guard_only_free_names() -> None:
    from lemma_math import ConditionalValue, DomainAssumption, ScalarValue

    result = Session().evaluate("assuming(x/x,positive(x))")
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
        "sin(a)",
        "cos(a)",
        "sqrt(a)",
        "N(a)",
        "approx(a)",
        "simplify(a)",
        "expand(a)",
        "factor(a)",
        "a==a",
        "a>0",
    ],
)
def test_scalar_composition_cannot_drop_requirements(expression: str) -> None:
    session = Session()
    answer(session, "a=assuming(x,positive(x))")
    result = session.evaluate(expression)
    assert isinstance(result, ValueResult), result
    assert result.value.kind == "conditional"
    assert "positive(x)" in result.presentation.text
    assert isinstance(session.evaluate(f"at({expression},x=-1)"), ErrorResult)


@pytest.mark.parametrize(
    "source",
    [
        "assuming(x,positive(x),negative(x))",
        "assuming(assuming(x,negative(x)),positive(x))",
        "at(assuming(1,positive(x)),x=0)",
        "at(assuming(1,negative(x)),x=0)",
        "at(assuming(1,real(x)),x=i)",
        "at(assuming(1,real(x)),x=inf)",
        "at(assuming(1,positive(x)),x=inf)",
        "at(assuming(1,integer(x)),x=1/2)",
        "at(assuming(1,integer(x)),x=i)",
        "assuming(x,x>0)",
        "assuming(x,positive(x+1))",
        "assuming(x)",
        "assuming(x,unknown(x))",
        "assuming'(x,real(x))",
        "assuming(vector([x]),positive(x))",
        "assuming(plot(x),positive(x))",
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
    answer(session, "assuming(sqrt(x^2),positive(x))")
    assert answer(session, "sqrt(x^2)") == "sqrt(x**2)"
    answer(session, "x=-3")
    assert isinstance(session.evaluate("assuming(x,positive(x))"), ErrorResult)
    assert answer(session, "x") == "-3"
    assert answer(session, "assuming(sqrt(x^2),real(x))") == "3"


def test_functions_capture_guards_and_discharge_numeric_arguments() -> None:
    session = Session()
    answer(session, "f(t)=assuming(sqrt(t^2),positive(t))")
    answer(session, "g=f")
    assert answer(session, "g(3)") == "3"
    assert isinstance(session.evaluate("g(-3)"), ErrorResult)
    assert answer(session, "g(y)") == "y where positive(y)"
    answer(session, "a=assuming(x,positive(x))")
    answer(session, "h(t)=a+t")
    answer(session, "a=9")
    assert answer(session, "h(2)") == "x + 2 where positive(x)"
    assert isinstance(session.evaluate("at(h(2),x=-1)"), ErrorResult)


def test_scoped_property_names_preserve_existing_user_functions() -> None:
    session = Session()
    answer(session, "positive(x)=x>0")
    assert answer(session, "positive(3)") == "true"
    assert answer(session, "assuming(sqrt(x^2),positive(x))") == "x where positive(x)"


def test_failed_conditional_definition_preserves_previous_binding() -> None:
    session = Session()
    answer(session, "a=7")
    assert isinstance(
        session.evaluate("a=assuming(x,positive(x),negative(x))"), ErrorResult
    )
    assert answer(session, "a") == "7"


@pytest.mark.parametrize(
    "expression",
    [
        "vector([a])",
        "[a]",
        "diff(a,x)",
        "integrate(a,x)",
        "sum(a,x,1,3)",
        "solve a=4 for x",
        "dot(vector([1]),a)",
        "[1][a]",
    ],
)
def test_unsupported_conditional_consumers_never_silently_unwrap(
    expression: str,
) -> None:
    session = Session()
    answer(session, "a=assuming(x^2,positive(x))")
    assert isinstance(session.evaluate(expression), ErrorResult)
