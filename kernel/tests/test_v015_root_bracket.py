"""Exact polynomial bisection returns a certified bracket and residual."""

import pytest
import sympy as sp

from lemma_math import ErrorResult, Session, ValueResult


def text(session: Session, source: str) -> str:
    result = session.evaluate(source)
    assert isinstance(result, ValueResult), result
    return result.presentation.text


def test_bisection_has_exact_residual_and_certified_bracket() -> None:
    session = Session()
    assert text(session, "RootBracket(x^2-2,x,1,2,2)") == "[11/8, 7/64, 5/4, 3/2]"
    assert text(session, "RootBracket(x-1,x,0,2,5)") == "[1, 0, 1, 1]"
    assert text(session, "RootBracket(x-1,x,1,2,5)") == "[1, 0, 1, 1]"


def test_variable_is_local_and_binding_bounds_are_rejected() -> None:
    session = Session()
    text(session, "x=7")
    text(session, "a=1")
    assert isinstance(session.evaluate("RootBracket(x^2-2,x,a,2,2)"), ErrorResult)
    assert text(session, "RootBracket(x^2-2,x,1,2,2)") == "[11/8, 7/64, 5/4, 3/2]"
    assert text(session, "x") == "7"


@pytest.mark.parametrize(
    "source",
    [
        "RootBracket(x^2+1,x,-1,1,4)",
        "RootBracket(1/x,x,-1,1,4)",
        "RootBracket(Sin(x),x,-1,1,4)",
        "RootBracket(x+y,x,-1,1,4)",
        "RootBracket(x^33,x,-1,1,4)",
        "RootBracket(x,x,1,1,4)",
        "RootBracket(x,x,-1,1,0)",
        "RootBracket(x,x,-1,1,129)",
        "RootBracket(x,x,-1,1,1+1)",
        "RootBracket(x,2,-1,1,4)",
        "RootBracket(x,x,Approx(-1),1,4)",
        "RootBracket(x/(1-1),x,-1,1,4)",
        "RootBracket((2^32)^32+x,x,-1,1,4)",
        "RootBracket(x+1e1000000,x,-1,1,4)",
        "RootBracket(x+1e128^32,x,-1,1,4)",
        "RootBracket(x,x,-1e128,1e128,4)",
    ],
)
def test_rejects_unsupported_or_invalid_inputs(source: str) -> None:
    result = Session().evaluate(source)
    assert isinstance(result, ErrorResult), result
    assert result.error.suggestion


def test_multiple_roots_do_not_imply_uniqueness() -> None:
    session = Session()
    assert text(session, "RootBracket(x*(x-1)*(x+1),x,-2,2,5)") == "[0, 0, 0, 0]"


def test_root_bracket_works_in_a_function_and_can_be_indexed() -> None:
    session = Session()
    result = session.evaluate("f(t)=RootBracket(x^2-2,x,1,2,2)")
    assert isinstance(result, ValueResult), result
    assert text(session, "f(0)[1]") == "11/8"


def test_refinement_preserves_opposite_signs_and_exact_residual() -> None:
    session = Session()
    for steps in (1, 4, 20):
        result = session.evaluate(f"RootBracket(x^3-2,x,1,2,{steps})")
        assert isinstance(result, ValueResult)
        from lemma_math.values import ListValue, ScalarValue

        assert isinstance(result.value, ListValue)
        assert all(isinstance(item, ScalarValue) for item in result.value.items)
        estimate, residual, lower, upper = [
            item._expression
            for item in result.value.items
            if isinstance(item, ScalarValue)
        ]
        assert estimate == (lower + upper) / 2
        assert residual == abs(estimate**3 - 2)
        assert (lower**3 - 2) * (upper**3 - 2) < 0
        assert upper - lower == sp.Rational(1, 2**steps)
