"""Persistent cells, explicit errors and rich output use the unchanged core API."""

import base64
from pathlib import Path

import pytest

from lemma_jupyter.runtime import CellExecutor
from lemma_tooling.intelligence import completion_matches, declaration_context


def texts(executor: CellExecutor, source: str) -> list[str]:
    result = executor.execute(source)
    assert result.error is None, result.error
    return [
        output["data"]["text/plain"] for output in result.outputs if "data" in output
    ]


def test_cells_preserve_capture_and_independent_kernels() -> None:
    first, second = CellExecutor(), CellExecutor()
    texts(first, "a=3\nf(x)=x^2+a*x")
    assert texts(first, "f(2)") == ["10"]
    texts(first, "a=9")
    assert texts(first, "f(2)") == ["10"]
    assert texts(second, "a") == ["a"]


def test_cell_stops_at_first_error_and_keeps_completed_definitions() -> None:
    executor = CellExecutor()
    result = executor.execute("a=3\nx^\na=9")
    assert result.error is not None
    assert (result.error.line, result.error.column) == (2, 3)
    assert texts(executor, "a") == ["3"]
    assert "a" in executor.symbols


def test_silent_cells_keep_state_without_rendering(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def forbidden(*args: object, **kwargs: object) -> None:
        raise AssertionError("Silent execution must not sample/render plots.")

    monkeypatch.setattr("lemma_jupyter.runtime.render_plot", forbidden)
    executor = CellExecutor()
    result = executor.execute("a=3\np=plot(x^2)", silent=True)
    assert not result.outputs and result.error is None
    assert texts(executor, "a") == ["3"]


def test_rich_latex_and_requirement_metadata_are_preserved() -> None:
    result = CellExecutor().execute("assuming(x/x,positive(x))", cell_id="cell-1")
    assert result.error is None
    assert result.outputs[0]["data"]["text/plain"] == "1 where positive(x)"
    assert result.outputs[0]["data"]["text/latex"].startswith("$$")
    assert result.outputs[0]["metadata"]["lemma"]["document_id"] == "cell-1"
    assert result.outputs[0]["metadata"]["lemma"]["kind"] == "conditional"


def test_source_limit_and_blank_cells_are_bounded() -> None:
    executor = CellExecutor()
    assert executor.execute("# note\n\n").outputs == ()
    assert executor.execute("x" * (1024 * 1024 + 1)).error is not None


def test_completion_uses_executed_state_and_contextual_declarations() -> None:
    executor = CellExecutor()
    texts(executor, "f(x,y)=x+y")
    assert "f" in completion_matches("f", 1, executor.entries())[0]
    assert "positive" not in completion_matches("pos", 3, executor.entries())[0]
    code = "assuming(x, pos"
    assert declaration_context(code, len(code))
    assert "positive" in completion_matches(code, len(code), executor.entries())[0]
    assert not completion_matches("# f", 3, executor.entries())[0]


def test_notebook_example_is_valid_and_executes_all_cells() -> None:
    nbformat = pytest.importorskip("nbformat")
    pytest.importorskip("matplotlib")
    path = Path(__file__).parents[1] / "examples/notebooks/getting-started.ipynb"
    document = nbformat.read(path, as_version=4)
    nbformat.validate(document)
    executor = CellExecutor()
    for cell in document.cells:
        if cell.cell_type == "code":
            assert executor.execute(cell.source).error is None


def test_plot_output_is_real_png_with_warnings() -> None:
    pytest.importorskip("matplotlib")
    result = CellExecutor().execute("plot(x^2,x,-1,1)")
    assert result.error is None
    image = next(
        output["data"]["image/png"]
        for output in result.outputs
        if "data" in output and "image/png" in output["data"]
    )
    assert base64.b64decode(image).startswith(b"\x89PNG\r\n\x1a\n")
    assert any("stream" in output for output in result.outputs)
