"""Semantic values and reusable functions, independently of display clients."""

import pytest

from lemma_math import (
    ErrorResult,
    FunctionValue,
    MathResult,
    ScalarValue,
    Session,
    SolutionSetValue,
    TextResult,
    ValueResult,
)


def test_evaluation_returns_a_typed_scalar_and_compatible_presentation() -> None:
    session = Session()
    result = session.evaluate("x^2 + 1/3")
    assert isinstance(result, ValueResult)
    assert isinstance(result.value, ScalarValue)
    assert result.value.free_symbols == frozenset({"x"})
    assert not result.value.is_numeric
    assert result.presentation == session.eval_line("x^2 + 1/3")
    assert result.presentation.text == "x^2 + 1/3"


def test_solution_values_are_structured_without_parsing_display_strings() -> None:
    result = Session().evaluate("Solve x^2 = 4 for x")
    assert isinstance(result, ValueResult)
    assert isinstance(result.value, SolutionSetValue)
    assert result.value.variables == ("x",)
    assert len(result.value.points) == 2
    assert all(point[0].is_numeric for point in result.value.points)
    assert result.presentation.text == "x = -2, x = 2"


@pytest.mark.parametrize(
    ("source", "text"),
    [
        ("f(x) = x^2\ng = f\ng(3)", "9"),
        ("f(x) = x^3\ng = f'\ng(2)", "12"),
        ("f(x) = x^3\ng = f''\ng(2)", "12"),
        ("f(x) = x^3\ng = (f')\ng(2)", "12"),
        ("f(x) = x^2\ng = f'\nf(x) = x^3\ng(2)", "4"),
        ("f(x,y) = x+y\ng = f\ng(2,3)", "5"),
        ("g = Sin\ng(pi/2)", "1"),
        ("g = Sin'\ng(0)", "1"),
        ("f(x) = x\ng = f\nf = 3\ng(2)", "2"),
    ],
)
def test_function_values_can_be_reused(source: str, text: str) -> None:
    results = Session().run(source)
    assert all(not isinstance(result, ErrorResult) for result in results), results
    result = results[-1]
    assert isinstance(result, MathResult)
    assert result.text == text


def test_function_values_report_parameters_and_free_symbols() -> None:
    session = Session()
    session.eval_line("f(x) = a*x")
    result = session.evaluate("f'")
    assert isinstance(result, ValueResult)
    assert isinstance(result.value, FunctionValue)
    assert result.value.parameters == ("x",)
    assert result.value.free_symbols == frozenset({"a"})
    assert result.presentation.text == "(x) -> a"
    assert result.presentation.latex == r"\left(x\right) \mapsto a"


@pytest.mark.parametrize(
    "source", ["f'", "a = 3\na'", "f(x,y) = x*y\nf'", "f(x)=x\nf+1"]
)
def test_invalid_function_value_use_is_an_error(source: str) -> None:
    result = Session().run(source)[-1]
    assert isinstance(result, ErrorResult)
    assert result.error.suggestion


def test_semantic_evaluation_retains_error_and_empty_result_contracts() -> None:
    session = Session()
    assert isinstance(session.evaluate("# note"), TextResult)
    result = session.evaluate("x^", line=7)
    assert isinstance(result, ErrorResult)
    assert (result.error.line, result.error.column) == (7, 3)
