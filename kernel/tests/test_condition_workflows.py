"""Independent scientific branch oracles and captured-value substitution limits."""

from pathlib import Path

import pytest

from lemma_math import (
    BooleanValue,
    ErrorResult,
    MathResult,
    Session,
    ValueResult,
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
    source = (Path(__file__).parent / "fixtures/programs/conditions.txt").read_text()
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
    answer(session, "velocity(t)=Piecewise(0,t<0,a*t,t<=stop,a*stop)")
    answer(session, "a=9")
    expected = 0 if time < 0 else 3 * min(time, 2)
    assert answer(session, f"velocity({time})") == str(expected)


def test_captured_substitution_does_not_replay_source_branch_order() -> None:
    session = Session()
    answer(session, "p=Piecewise(1,x>0,2,y>0,3)")
    answer(session, "f(x,y)=Piecewise(1,x>0,2,y>0,3)")
    assert answer(session, "f(1,i)") == "1"
    result = session.evaluate("At(p,x=1,y=i)")
    assert isinstance(result, ErrorResult)
    assert result.error.message == "Ordered comparisons require real operands."
    answer(session, "q=x!=0 and y>0")
    assert isinstance(session.evaluate("At(q,x=0,y=i)"), ErrorResult)


def test_simplified_values_do_not_retain_erased_domain_obligations() -> None:
    session = Session()
    # Simplification erases x entirely, so strict At (v0.12) rejects the binding.
    for erased in ("At(x<0 or x>=0,x=i)", "At(Piecewise(1,x<0,1),x=i)"):
        result = session.evaluate(erased)
        assert isinstance(result, ErrorResult)
        assert result.error.message == "At binding x does not occur in the expression."
    answer(session, "f(x)=x<0 or x>=0")
    assert isinstance(session.evaluate("f(i)"), ErrorResult)


def test_predicate_functions_keep_argument_symbols_out_of_local_binders() -> None:
    session = Session()
    answer(session, "p(t)=Integrate(t+y,y,0,1)>0")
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
        "Diff(Piecewise(x,x>0,0),x)",
        "Integrate(Piecewise(x,x>0,0),x)",
        "Limit(Piecewise(x,x>0,0),x,0)",
        "Sum(Piecewise(x,x>0,0),x,-1,1)",
        "g'(0)",
        "Diff(saved,x)",
    ],
)
def test_piecewise_calculus_never_claims_a_classical_boundary_result(
    operation: str,
) -> None:
    session = Session()
    answer(session, "g(x)=Piecewise(x,x>0,0)")
    answer(session, "saved=Piecewise(x,x>0,0)")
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
    assert answer(session, "Diff(Piecewise(x^2,true,0),x)") == "2*x"
    answer(session, "g(x)=Piecewise(Diff(x^2,x),x>0,0)")
    assert answer(session, "g(2)") == "4"


def test_known_inactive_conditions_and_branches_are_skipped_in_concrete_calls() -> None:
    session = Session()
    answer(session, "f(x,y)=Piecewise(1,x>0,1/0,y>0,2)")
    assert answer(session, "f(1,i)") == "1"
    answer(session, "g(x)=x>0 or i<0")
    assert answer(session, "g(1)") == "true"
    assert isinstance(session.evaluate("g(-1)"), ErrorResult)
