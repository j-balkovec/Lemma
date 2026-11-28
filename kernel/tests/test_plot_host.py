"""Host exports, isolation and optional rendering do not change the pure core."""

import builtins
import importlib.util
import os
import subprocess
import sys
from dataclasses import replace
from pathlib import Path
from time import monotonic
from typing import Any

import pytest

from lemma_host import HostError, ProgramOutput, process, render_plot, run_program
from lemma_host.__main__ import main
from lemma_math.ast import Position, Span
from lemma_math.plot_data import PlotData, PlotSeries, SamplingPolicy


def _data() -> PlotData:
    return PlotData(
        variable="x",
        domain=(-1.0, 1.0),
        series=(PlotSeries("x^2", (((-1.0, 1.0), (0.0, 0.0), (1.0, 1.0)),)),),
        gaps=(),
        warnings=(),
        evaluations=3,
        policy=SamplingPolicy(),
        coverage="sampled",
        source_span=Span(Position(2, 3), Position(2, 12)),
    )


def _renderer_available() -> None:
    if importlib.util.find_spec("matplotlib") is None:
        pytest.skip("optional Matplotlib renderer is not installed")


@pytest.mark.parametrize(
    "image_format, signature", [("png", b"\x89PNG\r\n\x1a\n"), ("svg", b"<?xml")]
)
def test_renderer_produces_real_headless_images(
    image_format: str, signature: bytes
) -> None:
    _renderer_available()
    rendered = render_plot(_data(), image_format)
    assert isinstance(rendered, bytes)
    assert rendered.startswith(signature)
    assert len(rendered) > 1000


def test_renderer_missing_dependency_is_a_typed_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    original = builtins.__import__

    def missing(name: str, *args: Any, **kwargs: Any) -> Any:
        if name.startswith("matplotlib"):
            raise ModuleNotFoundError(name)
        return original(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", missing)
    result = render_plot(_data())
    assert isinstance(result, HostError)
    assert "not installed" in result.message
    assert "--extra plotting" in result.suggestion


def test_empty_unknown_sampling_is_not_a_successful_blank_graph() -> None:
    result = render_plot(replace(_data(), series=(), coverage="unknown"))
    assert isinstance(result, HostError)
    assert "coverage is unknown" in result.message
    assert (result.line, result.column) == (2, 3)


def test_renderer_rejects_nonfinite_points_and_unsupported_formats() -> None:
    bad = replace(_data(), series=(PlotSeries("bad", (((0.0, float("nan")),),)),))
    assert isinstance(render_plot(bad), HostError)
    assert isinstance(render_plot(_data(), "html"), HostError)


def test_singleton_segments_remain_visible_markers() -> None:
    _renderer_available()
    data = replace(_data(), series=(PlotSeries("one point", (((0.0, 0.0),),)),))
    result = render_plot(data)
    assert isinstance(result, bytes)
    assert b"<use" in result


def test_renderer_escapes_labels_without_pyplot_or_tex(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _renderer_available()
    import matplotlib

    monkeypatch.setitem(matplotlib.rcParams, "text.usetex", True)
    before = matplotlib.rcParams.copy()
    pyplot_loaded = "matplotlib.pyplot" in sys.modules
    data = replace(_data(), variable="<script>$x$</script>")
    result = render_plot(data)
    assert isinstance(result, bytes)
    assert b"<script>" not in result
    assert ("matplotlib.pyplot" in sys.modules) == pyplot_loaded
    assert matplotlib.rcParams.copy() == before


@pytest.mark.parametrize("timeout", [0.0, -1.0, float("nan"), float("inf"), 3601.0])
def test_invalid_deadlines_return_host_errors(timeout: float) -> None:
    assert isinstance(run_program("plot(x)", timeout=timeout), HostError)


def test_source_and_nonfinite_policy_are_bounded() -> None:
    assert isinstance(run_program("x" * (process.MAX_SOURCE_BYTES + 1)), HostError)
    result = run_program(
        "plot(x)", policy=SamplingPolicy(relative_tolerance=float("nan"))
    )
    assert isinstance(result, HostError)
    assert "policy" in result.message


def test_deadline_kills_and_reaps_only_its_owned_worker(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    owned: list[subprocess.Popen[bytes]] = []
    original = subprocess.Popen

    def start(*args: Any, **kwargs: Any) -> subprocess.Popen[bytes]:
        child = original(*args, **kwargs)
        owned.append(child)
        return child

    monkeypatch.setattr(
        process,
        "_worker_command",
        lambda: [sys.executable, "-c", "import time; time.sleep(60)"],
    )
    monkeypatch.setattr(subprocess, "Popen", start)
    started = monotonic()
    result = run_program("plot(x)", timeout=0.15)
    assert isinstance(result, HostError)
    assert "deadline" in result.message
    assert monotonic() - started < 5
    assert len(owned) == 1
    assert owned[0].returncode is not None
    assert owned[0].poll() is not None


def test_worker_output_limit_is_enforced_without_waiting_for_deadline(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(process, "MAX_RESPONSE_BYTES", 1024)
    program = "import sys,time; sys.stdout.write('x'*131072); sys.stdout.flush(); time.sleep(60)"
    monkeypatch.setattr(
        process, "_worker_command", lambda: [sys.executable, "-c", program]
    )
    started = monotonic()
    result = run_program("plot(x)", timeout=10)
    assert isinstance(result, HostError)
    assert "output limit" in result.message
    assert monotonic() - started < 5


def test_cli_does_not_write_an_output_after_timeout(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(
        process,
        "_worker_command",
        lambda: [sys.executable, "-c", "import time; time.sleep(60)"],
    )
    target = tmp_path / "deadline.svg"
    assert main(["--expr", "plot(x)", "--output", str(target), "--timeout", "0.1"]) == 1
    assert not target.exists()
    assert not list(tmp_path.glob(".lemma-*"))
    assert "Traceback" not in capsys.readouterr().err


def test_cli_invalid_extension_is_a_clean_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["--expr", "plot(x)", "--output", str(tmp_path / "plot.html")]) == 1
    captured = capsys.readouterr()
    assert "Unsupported plot format" in captured.err
    assert "Traceback" not in captured.err


def test_complete_program_exports_direct_and_function_plots(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _renderer_available()
    target = tmp_path / "curves.svg"
    source = "f(x)=x^2\nplot(f(x),x,-2,2)\nplot(1/x,x,-1,1)"
    assert main(["--expr", source, "--output", str(target), "--timeout", "60"]) == 0
    assert not target.exists()
    assert (tmp_path / "curves-1.svg").read_bytes().startswith(b"<?xml")
    assert (tmp_path / "curves-2.svg").read_bytes().startswith(b"<?xml")
    captured = capsys.readouterr()
    assert "Exported line 2" in captured.out


def test_file_program_exports_png_and_reports_original_error_locations(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _renderer_available()
    source = tmp_path / "source.lemma"
    target = tmp_path / "curve.png"
    source.write_text("f(x)=x^2\nplot(f(x))", encoding="utf-8")
    assert main([str(source), "--output", str(target), "--timeout", "60"]) == 0
    assert target.read_bytes().startswith(b"\x89PNG")
    capsys.readouterr()
    source.write_text("a=2\nplot(x+y)", encoding="utf-8")
    error_target = tmp_path / "failure.png"
    assert main([str(source), "--output", str(error_target), "--timeout", "60"]) == 1
    captured = capsys.readouterr()
    assert "Error at 2:" in captured.err
    assert "Traceback" not in captured.err
    assert not error_target.exists()


def test_worker_preserves_partial_sampling_warnings() -> None:
    _renderer_available()
    result = run_program("plot(sqrt(x),x,-1,1)", timeout=60)
    assert isinstance(result, ProgramOutput)
    assert result.plots[0].warnings
    assert all(isinstance(warning, str) for warning in result.plots[0].warnings)


def test_core_import_does_not_import_host_or_renderer() -> None:
    code = "import sys; import lemma_math; assert 'lemma_host' not in sys.modules; assert 'matplotlib' not in sys.modules"
    completed = subprocess.run(
        [sys.executable, "-c", code],
        check=False,
        capture_output=True,
        env=os.environ.copy(),
    )
    assert completed.returncode == 0
    assert completed.stdout == b""
    assert completed.stderr == b""
