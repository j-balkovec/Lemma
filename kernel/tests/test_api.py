"""The public contract for a future dispatcher, independent of any transport."""

from typing import assert_never

import pytest
import sympy as sp

from lemma_math import ErrorResult, MathResult, Result, Session, TextResult


def _display(result: Result) -> str:
    if result.kind == "math":
        return result.latex
    if result.kind == "text":
        return result.text
    if result.kind == "error":
        return result.error.suggestion
    assert_never(result)


def test_result_union_can_be_narrowed_by_kind() -> None:
    session = Session()
    assert _display(session.eval_line("x^2")) == "x^{2}"
    assert _display(session.eval_line("# note")) == ""
    assert _display(session.eval_line("x^"))


@pytest.mark.parametrize(
    ("source", "column", "suggestion"),
    [
        ("\tmissing(2)", 2, "define"),
        ("θ + $", 5, "ASCII"),
        ("2 + 1/0", 6, "zero"),
        ("# note\n2", 7, "one line"),
        ("x\ry", 2, "one line"),
        ("1.2.3", 4, "decimal"),
        ("2 3", 3, "*"),
        ("a = Approx 1/3", 5, "command"),
        ("d/dx Simplify x", 6, "command"),
        ("Approx", 7, "operand"),
        ("Tan(pi/2)", 1, "undefined"),
        ("Diff(x,2)", 8, "right after its variable"),
        ("At(x,x=1,x=2)", 10, "distinct"),
    ],
)
def test_errors_keep_positions_and_ascii_suggestions(
    source: str, column: int, suggestion: str
) -> None:
    result = Session().eval_line(source, line=17)
    assert isinstance(result, ErrorResult), result
    assert (result.error.line, result.error.column) == (17, column)
    assert suggestion in result.error.suggestion
    assert result.error.suggestion.isascii()


def test_invalid_origin_still_returns_one_based_error() -> None:
    result = Session().eval_line("x", line=0)
    assert isinstance(result, ErrorResult)
    assert (result.error.line, result.error.column) == (1, 1)


@pytest.mark.parametrize("bad", ["a = missing(2)", "a = 1/0", "a = x^"])
def test_failed_definition_preserves_previous_value(bad: str) -> None:
    session = Session()
    session.eval_line("a = 3")
    assert isinstance(session.eval_line(bad), ErrorResult)
    result = session.eval_line("a")
    assert isinstance(result, MathResult)
    assert result.text == "3"


def test_failed_function_definition_preserves_previous_function() -> None:
    session = Session()
    session.eval_line("f(x) = x^2")
    assert isinstance(session.eval_line("f(x) = missing(x)"), ErrorResult)
    result = session.eval_line("f'(x)")
    assert isinstance(result, MathResult)
    assert result.text == "2*x"


def test_backend_failure_is_an_error_value_and_does_not_commit_a_definition(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def unavailable_latex(value: object) -> str:
        raise ValueError("backend internals should not reach the caller")

    session = Session()
    session.eval_line("a = 3")
    with monkeypatch.context() as patch:
        patch.setattr(sp, "latex", unavailable_latex)
        result = session.eval_line("a = 5", line=8)
    assert isinstance(result, ErrorResult)
    assert (result.error.line, result.error.column) == (8, 1)
    assert "backend internals" not in result.error.message
    value = session.eval_line("a")
    assert isinstance(value, MathResult)
    assert value.text == "3"


def test_deep_invalid_input_is_an_error_value() -> None:
    result = Session().eval_line("(" * 2000 + "x")
    assert isinstance(result, ErrorResult)
    assert result.error.suggestion


def test_document_preserves_blank_lines_and_crlf_coordinates() -> None:
    results = Session().run("a = 3\r\n\r\nx^\r\na+1\r\n")
    assert len(results) == 5
    assert isinstance(results[1], TextResult)
    error = results[2]
    assert isinstance(error, ErrorResult)
    assert (error.error.line, error.error.column) == (3, 3)
    value = results[3]
    assert isinstance(value, MathResult)
    assert value.text == "4"
    assert isinstance(results[4], TextResult)


def test_every_operation_and_user_errors_are_silent(
    capsys: pytest.CaptureFixture[str],
) -> None:
    results = Session().run(
        "a = 3\nf(x) = x^2\nf'(x)\nd/dx x^3\nIntegrate x dx from 0 to 1\nLimit x->0 Sin(x)/x\nSolve x^2 = 4 for x\nSimplify Sin(x)^2 + Cos(x)^2\nExpand (x+1)^2\nFactor x^2-1\nApprox pi\nApprox(1/3)\nSum k, k = 1..n\nmissing(x)\nx^\n# comment\ngradient = Diff(f(x),x)\nAt(gradient,x=2)\ng = f'\ng(2)"
    )
    assert any(isinstance(result, ErrorResult) for result in results)
    assert isinstance(results[0], MathResult)
    assert capsys.readouterr().out == ""
