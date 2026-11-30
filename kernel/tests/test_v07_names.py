"""The retired plotting form is available as an ordinary user name."""

from lemma_math import Session, ValueResult


def test_plot_can_be_defined_as_a_variable() -> None:
    session = Session()
    assert isinstance(session.evaluate("plot=3"), ValueResult)
    result = session.evaluate("plot+1")
    assert isinstance(result, ValueResult)
    assert result.presentation.text == "4"


def test_plot_can_be_defined_as_a_function_or_parameter() -> None:
    session = Session()
    assert isinstance(session.evaluate("plot(x)=x^2"), ValueResult)
    result = session.evaluate("plot(3)")
    assert isinstance(result, ValueResult)
    assert result.presentation.text == "9"
    assert isinstance(session.evaluate("f(plot)=plot+1"), ValueResult)
    result = session.evaluate("f(3)")
    assert isinstance(result, ValueResult)
    assert result.presentation.text == "4"


def test_undefined_plot_uses_ordinary_function_diagnostic() -> None:
    from lemma_math import ErrorResult

    result = Session().evaluate("plot(x)", document_id="example", revision="1")
    assert isinstance(result, ErrorResult)
    assert result.error.message == "'plot' is not a defined function."
