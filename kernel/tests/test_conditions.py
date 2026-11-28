"""Public v0.5 conditions, capture and independent branch-boundary contracts."""

import pytest

from lemma_math import ErrorResult, MathResult, Session, ValueResult


def text(session: Session, source: str) -> str:
    """Require a successful display result without inspecting backend objects."""
    result = session.eval_line(source)
    assert isinstance(result, MathResult), result
    return result.text


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("true", "true"),
        ("false", "false"),
        ("1==1", "true"),
        ("1!=1", "false"),
        ("i==sqrt(-1)", "true"),
        ("1/3<1/2", "true"),
        ("2<=2", "true"),
        ("2>3", "false"),
        ("inf>1", "true"),
        ("not 1<2", "false"),
        ("true or false and false", "true"),
        ("false and 1/0==0", "false"),
        ("true or 1/0==0", "true"),
        ("piecewise(1/0,false,3)", "3"),
        ("piecewise(3,true,1/0)", "3"),
        ("piecewise(2,true,3,1/0==0,4)", "2"),
        ("piecewise(-1,0<0,0,0==0,1)", "0"),
        ("at(x>0,x=2)", "true"),
        ("at(x<y,x=y,y=1)", "y < 1"),
        ("at(piecewise(1/x,x!=0,0),x=0)", "0"),
        ("at(piecewise(-x,x<0,x),x=-3)", "3"),
    ],
)
def test_condition_acceptance(source: str, expected: str) -> None:
    assert text(Session(), source) == expected


@pytest.mark.parametrize("left", ["true", "false", "x>0"])
@pytest.mark.parametrize("right", ["true", "false", "y>0"])
@pytest.mark.parametrize("operator", ["and", "or"])
def test_three_valued_truth_table(left: str, right: str, operator: str) -> None:
    from lemma_math import BooleanValue

    truth: dict[str, bool | None] = {
        "true": True,
        "false": False,
        "x>0": None,
        "y>0": None,
    }
    a, b = truth[left], truth[right]
    expected = (
        (
            False
            if a is False or b is False
            else True
            if a is True and b is True
            else None
        )
        if operator == "and"
        else (
            True
            if a is True or b is True
            else False
            if a is False and b is False
            else None
        )
    )
    result = Session().evaluate(f"({left}) {operator} ({right})")
    assert isinstance(result, ValueResult), result
    assert isinstance(result.value, BooleanValue)
    assert result.value.truth is expected


@pytest.mark.parametrize(
    "source",
    [
        "true+1",
        "sin(true)",
        "[true]",
        "vector([true])",
        "[1][true]",
        "plot(true,x,0,1)",
        "plot(x,x,false,1)",
        "not 1",
        "1 and true",
        "piecewise(1,2,0)",
        "i<0",
        "at(x<0,x=i)",
        "0<x<1",
        "piecewise(1,true)",
        "piecewise'(1,true,0)",
        "piecewise(1/0,x>0,0)",
        "diff(piecewise(x,x>0,0),x)",
    ],
)
def test_invalid_condition_programs_are_located_errors(source: str) -> None:
    result = Session().evaluate(source, line=7)
    assert isinstance(result, ErrorResult), result
    assert result.error.line == 7
    assert result.error.column >= 1
    assert result.error.suggestion


def test_predicate_value_has_unknown_truth_and_stable_presentation() -> None:
    from lemma_math import BooleanValue

    session = Session()
    result = session.evaluate("p=x<0")
    assert isinstance(result, ValueResult)
    assert isinstance(result.value, BooleanValue)
    assert result.value.kind == "boolean"
    assert result.value.truth is None
    assert result.value.free_symbols == frozenset({"x"})
    assert result.presentation.text == "p = x < 0"
    assert result.presentation.latex == "p = x < 0"
    assert text(session, "at(p,x=1)") == "false"
    assert text(session, "at(p,x=-1)") == "true"


def test_functions_choose_branches_before_evaluating_values() -> None:
    session = Session()
    text(session, "safe(x)=piecewise(1/x,x!=0,0)")
    assert text(session, "safe(0)") == "0"
    assert text(session, "safe(2)") == "1/2"
    text(session, "choose(p,x)=piecewise(x,p,0)")
    assert text(session, "choose(true,7)") == "7"
    assert text(session, "choose(false,7)") == "0"
    text(session, "positive(x)=x>0")
    text(session, "invert(p)=not p")
    assert text(session, "invert(positive(3))") == "false"


def test_conditional_functions_capture_bindings_and_callees() -> None:
    session = Session()
    text(session, "a=2")
    text(session, "positive(t)=t>a")
    text(session, "f(x)=piecewise(a*x,positive(x),a)")
    text(session, "g=f")
    text(session, "a=9")
    text(session, "positive(t)=false")
    assert text(session, "g(3)") == "6"
    assert text(session, "f(1)") == "2"


def test_failed_predicate_definition_is_atomic_and_sessions_are_isolated() -> None:
    session = Session()
    text(session, "p=true")
    assert isinstance(session.evaluate("p=i<0"), ErrorResult)
    assert text(session, "p") == "true"
    assert text(Session(), "p") == "p"


def test_boolean_literal_rendering_is_owned_by_lemma() -> None:
    session = Session()
    for source, latex in (("true", r"\mathrm{true}"), ("false", r"\mathrm{false}")):
        result = session.eval_line(source)
        assert isinstance(result, MathResult)
        assert result.latex == latex


def test_legacy_equations_and_complex_defaults_remain() -> None:
    session = Session()
    assert text(session, "solve x^2=4 for x") == "x = -2, x = 2"
    assert text(session, "sqrt(x^2)") == "sqrt(x**2)"
