"""Readable, bounded host displays preserve core values and explicit domains."""

from dataclasses import replace

import pytest

from lemma_jupyter.presentation import DisplayOptions, display_bundle, display_options
from lemma_jupyter.runtime import CellExecutor
from lemma_math import MathError


def test_options_are_cell_local_and_invalid_options_do_not_execute() -> None:
    assert display_options("#% display text\nx^2") == DisplayOptions(mode="text")
    assert display_options("#% display latex\n#% font-size 22") == DisplayOptions(
        mode="math", font_size=22
    )
    for source in (
        "#% display python",
        "#% font-size 500",
        "#% font-size NaN",
        "#% font-size " + "9" * 5000,
    ):
        assert isinstance(display_options(source), MathError)
    executor = CellExecutor()
    assert executor.execute("#% display text\na=3").outputs[0]["data"] == {
        "text/plain": "a = 3"
    }
    assert "text/html" in executor.execute("a").outputs[0]["data"]
    assert executor.execute("a=7\n#% display unknown").error is not None
    assert executor.execute("a").outputs[0]["data"]["text/plain"] == "3"


def test_math_is_left_aligned_with_text_and_latex_alternatives() -> None:
    pytest.importorskip("latex2mathml")
    data = display_bundle("1/2", r"\frac{1}{2}", "scalar")
    assert data["text/plain"] == "1/2"
    assert data["text/latex"] == r"$$\frac{1}{2}$$"
    html = data["text/html"]
    assert "<math " in html and "<mfrac>" in html
    assert "text-align:left" in html and "overflow-x:auto" in html
    assert "Text</summary>" in html
    assert "LaTeX</summary>" in html
    assert 'data-lemma-host="0.2.0"' in html


def test_auto_functions_use_readable_text_and_math_mode_is_explicit() -> None:
    pytest.importorskip("latex2mathml")
    auto = display_bundle("f(x) = x^2", r"f(x) = x^2", "function")
    assert 'class="lemma-function"' in auto["text/html"]
    assert "<math " not in auto["text/html"]
    math = display_bundle(
        "f(x) = x^2", r"f(x) = x^2", "function", DisplayOptions(mode="math")
    )
    assert "lemma-math" in math["text/html"]


def test_upright_definition_names_and_domain_requirements_remain_visible() -> None:
    pytest.importorskip("latex2mathml")
    data = display_bundle(
        "initialPosition = 1", "initialPosition = 1", "scalar", name="initialPosition"
    )
    assert 'mathvariant="normal"' in data["text/html"]
    result = CellExecutor().execute("guarded=assuming(x/x,positive(x))")
    data = result.outputs[0]["data"]
    assert "positive(x)" in data["text/plain"]
    assert "positive" in data["text/html"]


def test_html_and_conversion_failures_fall_back_safely(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    text = '<img src="https://example.invalid" onerror="bad()">'
    data = display_bundle(text, r"\unsupported{bad}", "function")
    assert "&lt;img" in data["text/html"]
    assert '<img src="https:' not in data["text/html"]
    monkeypatch.setattr("lemma_jupyter.presentation._mathml", lambda _: None)
    data = display_bundle("x^2", "x^2", "scalar")
    assert "<math " not in data["text/html"] and "x^2" in data["text/html"]


def test_extreme_latex_uses_text_without_changing_the_plain_result() -> None:
    data = display_bundle("unchanged", "x" * 20000, "scalar")
    assert data["text/plain"] == "unchanged"
    assert "<math " not in data["text/html"]
    assert "text/html" not in display_bundle(
        "x", "x", "scalar", replace(DisplayOptions(), mode="text")
    )


def test_saved_text_without_latex_is_visible_without_manufacturing_an_equation() -> (
    None
):
    data = display_bundle("exact saved value", "", "scalar")
    assert "text/latex" not in data
    assert "<math " not in data["text/html"]
    assert "exact saved value" in data["text/html"]


@pytest.mark.parametrize(
    "markup",
    [
        '<math xmlns="http://www.w3.org/1998/Math/MathML"><script>bad()</script></math>',
        '<math xmlns="http://www.w3.org/1998/Math/MathML"><mi href="https://example.invalid">x</mi></math>',
    ],
)
def test_active_converter_markup_is_rejected(
    markup: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    converter = pytest.importorskip("latex2mathml.converter")
    monkeypatch.setattr(converter, "convert", lambda *args, **kwargs: markup)
    data = display_bundle("x", "x", "scalar")
    assert "<script>" not in data["text/html"]
    assert "href=" not in data["text/html"]
    assert "<math " not in data["text/html"]
