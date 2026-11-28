"""Structured functions evaluate shapes and captured values without CAS array substitution."""

import pytest

from lemma_math import (
    ErrorResult,
    FunctionValue,
    MathResult,
    Session,
    ValueResult,
    VectorValue,
)


@pytest.mark.parametrize(
    ("source", "text"),
    [
        ("squared(v)=dot(v,v)\nsquared(vector([2,3]))", "13"),
        (
            "offset=vector([1,2])\nf(v)=dot(v,offset)\noffset=vector([9,9])\nf(vector([3,4]))",
            "11",
        ),
        ("g(v)=dot(v,v)\nf(v)=g(v)\ng(v)=total(v)\nf(vector([2,3]))", "13"),
        ("g(t,v)=diff(dot(v,vector([t,t^2])),t)\ng(2,vector([3,4]))", "19"),
        ("g(t,v)=diff(dot(v,vector([t,t^2])),t)\ng(2,vector([t,1]))", "t + 4"),
        ("f(v,k)=v[k]\nf(vector([4,8]),2)", "8"),
    ],
)
def test_structured_functions_preserve_values_and_scalar_calculus(
    source: str, text: str
) -> None:
    results = Session().run(source)
    assert all(not isinstance(result, ErrorResult) for result in results), results
    result = results[-1]
    assert isinstance(result, MathResult)
    assert result.text == text


def test_structured_function_with_scalar_parameter_returns_a_vector_derivative() -> (
    None
):
    session = Session()
    session.eval_line("f(t)=vector([t,t^2])")
    session.eval_line("g=f'")
    result = session.evaluate("g(3)")
    assert isinstance(result, ValueResult), result
    assert isinstance(result.value, VectorValue)
    assert result.value.shape == (2,)
    assert result.value.free_symbols == frozenset()
    assert result.presentation.text == "vector([1, 6])"


def test_function_error_points_to_current_call_with_original_body_as_related() -> None:
    session = Session()
    assert not isinstance(session.eval_line("f(v)=dot(v,v)", line=2), ErrorResult)
    result = session.eval_line("f(3)", line=9)
    assert isinstance(result, ErrorResult)
    assert (result.error.line, result.error.column) == (9, 1)
    assert any(
        item.label == "Function body" and item.span.start.line == 2
        for item in result.error.related
    )


def test_undefined_callee_does_not_replace_a_structured_function() -> None:
    session = Session()
    session.eval_line("f(v)=dot(v,v)")
    assert isinstance(session.eval_line("f(v)=missing(vector([1]))"), ErrorResult)
    result = session.eval_line("f(vector([2,3]))")
    assert isinstance(result, MathResult)
    assert result.text == "13"


@pytest.mark.parametrize(
    "source", ["vector'([1,2])", "dot'(vector([1]),vector([2]))", "map'(sin,[1])"]
)
def test_primes_on_structured_builtins_do_not_silently_ignore_differentiation(
    source: str,
) -> None:
    result = Session().evaluate(source)
    assert isinstance(result, ErrorResult)
    assert result.error.message == "Primes on structured built-ins are not supported."
    assert result.error.suggestion == (
        "Define f(t) with a scalar parameter, then use f'(t)."
    )


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("f(a)=diff(vector([a*x]),x)\nf(x)", "vector([x])"),
        ("f(a)=integrate(vector([a+x]),x,0,1)\nf(x)", "vector([x + 1/2])"),
        ("f(a)=sum(vector([a+k]),k,1,2)\nf(k)", "vector([2*k + 3])"),
        ("f(a)=limit(vector([a+x]),x,0)\nf(x)", "vector([x])"),
        ("f(a)=at(vector([a+y]),y=1)\nf(y)", "vector([y + 1])"),
        (
            "f(v)=integrate(vector([v[1]+x]),x,0,1)\nf(vector([x]))",
            "vector([x + 1/2])",
        ),
    ],
)
def test_argument_symbols_stay_free_under_structured_function_binders(
    source: str, expected: str
) -> None:
    results = Session().run(source)
    assert all(not isinstance(result, ErrorResult) for result in results), results
    assert isinstance(results[-1], MathResult)
    assert results[-1].text == expected


def test_map_requires_a_container() -> None:
    result = Session().evaluate("map(sin,1)")
    assert isinstance(result, ErrorResult)
    assert result.error.message == "Invalid arguments for map."


@pytest.mark.parametrize("prefix", ["", "x=vector([1])\n"])
def test_outer_bindings_do_not_change_scalar_parameter_classification(
    prefix: str,
) -> None:
    results = Session().run(prefix + "f(x)=sin(x)\nf(vector([0,pi]))")
    assert isinstance(results[-1], ErrorResult)


def test_shadowed_noncallable_builtin_is_rejected_when_defining_structured_function() -> (
    None
):
    session = Session()
    session.evaluate("sin=2")
    result = session.evaluate("f(v)=sin(v)+vector([0])")
    assert isinstance(result, ErrorResult)
    assert result.error.message == "'sin' is not a defined function."


@pytest.mark.parametrize("operation", ["diff", "integrate"])
def test_calculus_output_symbols_are_in_structured_function_metadata(
    operation: str,
) -> None:
    session = Session()
    session.evaluate("x=2")
    result = session.evaluate(f"f(t)={operation}(vector([t*x^2]),x)")
    assert isinstance(result, ValueResult)
    assert isinstance(result.value, FunctionValue)
    assert result.value.free_symbols == frozenset({"x"})


def test_structured_derivative_presentation_shows_the_derivative_body() -> None:
    session = Session()
    session.evaluate("f(t)=vector([t,t^2])")
    result = session.eval_line("g=f'")
    assert isinstance(result, MathResult)
    assert result.text == "g(t) = diff(vector([t,t^2]),t)"


def test_index_diagnostic_does_not_expose_hygiene_slots() -> None:
    session = Session()
    session.evaluate("f(v,k)=v[k]")
    result = session.evaluate("f(vector([1]),x)")
    assert isinstance(result, ErrorResult)
    assert result.error.message == "Index must be a concrete exact integer; got x."


def test_lifted_builtin_domain_error_has_callee_span() -> None:
    result = Session().evaluate("tan(vector([0,pi/2]))")
    assert isinstance(result, ErrorResult)
    assert (result.error.column, result.error.end_column) == (1, 4)
