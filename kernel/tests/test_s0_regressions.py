"""S0 capture, presentation and diagnostic regression contracts."""

import pytest

from lemma_math import ErrorResult, FunctionValue, MathResult, Session, ValueResult


@pytest.mark.parametrize(
    ("expression", "symbols"),
    [
        ("diff(vector([t*x^2]),x)", {"x"}),
        ("integrate(vector([t*x^2]),x)", {"x"}),
        ("integrate(diff(vector([t*x^2]),x),x,0,1)", set()),
        ("at(diff(vector([t*x^2]),x),x=2)", set()),
        ("diff(vector([t*x^2]),x)+x", {"x"}),
        ("integrate(vector([t*x]),x,0,y)", {"y"}),
    ],
)
def test_calculus_metadata_separates_local_symbols_from_captured_values(
    expression: str, symbols: set[str]
) -> None:
    session = Session()
    session.evaluate("x=2")
    result = session.evaluate(f"f(t)={expression}")
    assert isinstance(result, ValueResult), result
    assert isinstance(result.value, FunctionValue)
    assert result.value.free_symbols == frozenset(symbols)


def test_calculus_metadata_does_not_capture_a_later_global_assignment() -> None:
    session = Session()
    session.evaluate("x=2")
    session.evaluate("f(t)=diff(vector([t*x^2]),x)+x")
    session.evaluate("x=99")
    result = session.eval_line("f(3)")
    assert isinstance(result, MathResult), result
    assert result.text == "vector([6*x + 2])"


def test_repeated_structured_derivative_aliases_show_captured_derivative_source() -> (
    None
):
    session = Session()
    session.evaluate("f(t)=vector([t,t^3])")
    first = session.eval_line("g=f'")
    session.evaluate("f(t)=vector([9])")
    second = session.eval_line("h=g'")
    assert isinstance(first, MathResult), first
    assert isinstance(second, MathResult), second
    assert first.text == "g(t) = diff(vector([t,t^3]),t)"
    assert second.text == "h(t) = diff(diff(vector([t,t^3]),t),t)"
    result = session.eval_line("h(2)")
    assert isinstance(result, MathResult), result
    assert result.text == "vector([0, 12])"


@pytest.mark.parametrize(
    ("body", "argument", "display"),
    [
        ("v[k]", "x", "x"),
        ("v[k]", "_x", "_x"),
        ("v[k]", "x+1", "x + 1"),
        ("row(v,k)", "x", "x"),
        ("column(v,k)", "x+1", "x + 1"),
        ("at(v[k],x=1)", "x", "x"),
    ],
)
def test_hygienic_index_errors_keep_original_argument_names(
    body: str, argument: str, display: str
) -> None:
    session = Session()
    session.evaluate(f"f(v,k)={body}", line=4)
    container = "matrix([[1]])" if body.startswith(("row", "column")) else "vector([1])"
    result = session.evaluate(f"  f({container},{argument})", line=9)
    assert isinstance(result, ErrorResult), result
    assert result.error.message == (
        f"Index must be a concrete exact integer; got {display}."
    )
    assert (result.error.line, result.error.column, result.error.end_column) == (
        9,
        3,
        4,
    )
    assert any(
        related.label == "Function body" and related.span.start.line == 4
        for related in result.error.related
    )


@pytest.mark.parametrize("source", ["tan(vector([0,pi/2]))", "tan(matrix([[pi/2]]))"])
def test_invalid_lifted_builtin_leaves_use_the_callee_range(source: str) -> None:
    result = Session().evaluate("\t" + source, line=7)
    assert isinstance(result, ErrorResult), result
    assert result.error.message == "The expression is undefined."
    assert (result.error.line, result.error.column, result.error.end_column) == (
        7,
        2,
        2 + len(source.split("(", 1)[0]),
    )


@pytest.mark.parametrize("binding", ["[9]", "vector([9])", "matrix([[9]])"])
def test_substitution_binders_shadow_outer_collections_without_mutation(
    binding: str,
) -> None:
    session = Session()
    session.eval_line(f"x={binding}")
    original = session.eval_line("x")
    result = session.eval_line("at(vector([x^2]),x=2)")
    assert isinstance(result, MathResult), result
    assert result.text == "vector([4])"
    assert session.eval_line("x") == original


def test_structured_substitution_replacements_still_require_scalars() -> None:
    result = Session().evaluate("at(vector([x]),x=vector([1]))")
    assert isinstance(result, ErrorResult), result
    assert result.error.message == "A scalar expression is required."


@pytest.mark.parametrize("depth", [2, 3])
@pytest.mark.parametrize(
    ("argument", "display"), [("x", "x"), ("_x", "_x"), ("x+1", "x + 1")]
)
def test_nested_function_index_diagnostics_preserve_original_symbol_names(
    depth: int, argument: str, display: str
) -> None:
    session = Session()
    session.evaluate("f(v,k)=v[k]")
    session.evaluate("g(v,k)=f(v,k)")
    if depth == 3:
        session.evaluate("h(v,k)=g(v,k)")
    name = "g" if depth == 2 else "h"
    result = session.evaluate(f"{name}(vector([1]),{argument})")
    assert isinstance(result, ErrorResult), result
    assert result.error.message == (
        f"Index must be a concrete exact integer; got {display}."
    )


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        ("diff(vector([a*x]),x)", "vector([x])"),
        ("integrate(vector([a+x]),x,0,1)", "vector([x + 1/2])"),
        ("sum(vector([a+x]),x,1,2)", "vector([2*x + 3])"),
    ],
)
def test_nested_function_argument_symbols_remain_free_under_binders(
    body: str, expected: str
) -> None:
    results = Session().run(f"f(a)={body}\ng(a)=f(a)\nh(a)=g(a)\nh(x)")
    assert all(not isinstance(result, ErrorResult) for result in results), results
    result = results[-1]
    assert isinstance(result, MathResult), result
    assert result.text == expected
