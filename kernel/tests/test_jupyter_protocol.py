"""Real Jupyter messages prove persistent execution, inspection and interruption."""

import base64
import json
from collections.abc import Iterator
from pathlib import Path
from time import monotonic, sleep
from typing import Any

import pytest

jupyter = pytest.importorskip("jupyter_client")
pytest.importorskip("ipykernel")

from jupyter_client.kernelspec import KernelSpecManager  # noqa: E402

from lemma_jupyter.install import kernel_spec  # noqa: E402


@pytest.fixture
def running_kernel(tmp_path: Path) -> Iterator[tuple[Any, Any, Path]]:
    directory = tmp_path / "kernels/lemma"
    directory.mkdir(parents=True)
    spec = kernel_spec()
    # Block only a controlled test token; production execution still uses Lemma.
    launcher = tmp_path / "test_launcher.py"
    ready = tmp_path / "interrupt-ready"
    kernel_root = Path(__file__).parents[1]
    launcher.write_text(
        "import sys,time\n"
        "from pathlib import Path\n"
        f"sys.path.insert(0,{str(kernel_root)!r})\n"
        "from lemma_jupyter.runtime import CellExecutor\n"
        "from lemma_jupyter.launch import main\n"
        "original=CellExecutor.execute\n"
        "def execute(self,source,**kwargs):\n"
        '    if source=="__lemma_interrupt_probe__":\n'
        f"        Path({str(ready)!r}).touch()\n"
        "        time.sleep(60)\n"
        "    return original(self,source,**kwargs)\n"
        "CellExecutor.execute=execute\n"
        "main()\n"
    )
    spec["argv"] = [spec["argv"][0], "-I", str(launcher), "-f", "{connection_file}"]  # type: ignore[index]
    (directory / "kernel.json").write_text(json.dumps(spec))
    manager: Any = jupyter.KernelManager(
        kernel_name="lemma",
        kernel_spec_manager=KernelSpecManager(kernel_dirs=[str(directory.parent)]),
    )
    manager.start_kernel(cwd=tmp_path)
    client: Any = manager.blocking_client()
    client.start_channels()
    try:
        client.wait_for_ready(timeout=30)
        yield manager, client, ready
    finally:
        client.stop_channels()
        manager.shutdown_kernel(now=True)


def reply(client: Any, identifier: str, timeout: float = 15) -> dict[str, Any]:
    deadline = monotonic() + timeout
    while monotonic() < deadline:
        message = client.get_shell_msg(timeout=max(0.1, deadline - monotonic()))
        if message["parent_header"].get("msg_id") == identifier:
            result: dict[str, Any] = message["content"]
            return result
    raise AssertionError("No matching kernel reply.")


def execute(
    client: Any, source: str, **kwargs: object
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    identifier = client.execute(source, **kwargs)
    messages = []
    deadline = monotonic() + 30
    while monotonic() < deadline:
        message = client.get_iopub_msg(timeout=max(0.1, deadline - monotonic()))
        if message["parent_header"].get("msg_id") != identifier:
            continue
        messages.append(message)
        if (
            message["msg_type"] == "status"
            and message["content"]["execution_state"] == "idle"
        ):
            return reply(client, identifier), messages
    raise AssertionError("Kernel did not finish the cell.")


def displays(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        message["content"]["data"]
        for message in messages
        if message["msg_type"] == "display_data"
    ]


def test_real_cells_capture_inspect_and_reject_python_queries(
    running_kernel: tuple[Any, Any, Path], tmp_path: Path
) -> None:
    _, client, _ = running_kernel
    result, _ = execute(client, "a=3\nf(x)=x^2+a*x")
    assert result["status"] == "ok"
    result, messages = execute(client, "f(2)\nf'(x)")
    assert result["status"] == "ok"
    assert displays(messages)[0]["text/plain"] == "10"
    assert displays(messages)[1]["text/latex"].startswith("$$")
    _, messages = execute(client, "a=9\nf(2)")
    assert displays(messages)[-1]["text/plain"] == "10"
    identifier = client.complete("f", cursor_pos=1)
    assert "f" in reply(client, identifier)["matches"]
    identifier = client.inspect("f", cursor_pos=1)
    assert reply(client, identifier)["found"] is True
    sentinel = tmp_path / "must-not-exist"
    result, _ = execute(
        client,
        "1",
        user_expressions={
            "unsafe": f"__import__('pathlib').Path({str(sentinel)!r}).touch()"
        },
    )
    assert result["user_expressions"]["unsafe"]["status"] == "error"
    assert not sentinel.exists()


def test_real_error_stops_cell_and_silent_execution_retains_state(
    running_kernel: tuple[Any, Any, Path],
) -> None:
    _, client, _ = running_kernel
    result, messages = execute(client, "b=5\nx^\nb=9")
    assert result["status"] == "error"
    assert "Line 2, column 3" in result["evalue"]
    assert "Traceback (most recent call last)" not in result["evalue"]
    assert any(message["msg_type"] == "error" for message in messages)
    _, messages = execute(client, "b")
    assert displays(messages)[0]["text/plain"] == "5"
    result, messages = execute(client, "b=7", silent=True)
    assert result["status"] == "ok" and not displays(messages)
    _, messages = execute(client, "b")
    assert displays(messages)[0]["text/plain"] == "7"


def test_real_plot_message_contains_png(running_kernel: tuple[Any, Any, Path]) -> None:
    pytest.importorskip("matplotlib")
    _, client, _ = running_kernel
    execute(client, "f(x)=x^2+3*x")
    result, messages = execute(client, "plot(f(x),x,-3,3)")
    assert result["status"] == "ok", result
    image = next(
        item["image/png"] for item in displays(messages) if "image/png" in item
    )
    assert base64.b64decode(image).startswith(b"\x89PNG\r\n\x1a\n")
    assert set(displays(messages)[0]) == {"image/png", "text/plain", "text/html"}
    assert '<img class="lemma-plot"' in displays(messages)[0]["text/html"]


def test_controlled_interrupt_and_restart_use_standard_kernel_controls(
    running_kernel: tuple[Any, Any, Path],
) -> None:
    manager, client, ready = running_kernel
    execute(client, "a=3")
    identifier = client.execute("__lemma_interrupt_probe__")
    deadline = monotonic() + 10
    while not ready.exists():
        assert monotonic() < deadline, "Kernel did not enter the interrupt probe."
        sleep(0.01)
    manager.interrupt_kernel()
    result = reply(client, identifier)
    assert result["status"] == "error" and result["ename"] == "KeyboardInterrupt"
    _, messages = execute(client, "a")
    assert displays(messages)[0]["text/plain"] == "3"
    manager.restart_kernel(now=True)
    client.wait_for_ready(timeout=30)
    _, messages = execute(client, "a")
    assert displays(messages)[0]["text/plain"] == "a"
