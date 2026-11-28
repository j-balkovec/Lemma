"""Run complete Lemma programs in an owned, killable, JSON-only worker."""

import json
import os
import subprocess
import sys
from base64 import b64decode
from dataclasses import asdict, dataclass
from math import isfinite
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event, Thread
from time import monotonic
from typing import Any

from lemma_math.plot_data import SamplingPolicy

from .errors import HostError

MAX_SOURCE_BYTES = 1024 * 1024
MAX_RESPONSE_BYTES = 24 * 1024 * 1024
MAX_TOTAL_IMAGE_BYTES = 16 * 1024 * 1024
MAX_PLOTS = 16


@dataclass(frozen=True, slots=True)
class RenderedPlot:
    """One completed exported image and its source-aware accessible summary."""

    line: int
    image_format: str
    image: bytes
    summary: str
    warnings: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ProgramOutput:
    """Completed program presentations and bounded images, ready for host I/O."""

    lines: tuple[tuple[int, str], ...]
    plots: tuple[RenderedPlot, ...]


def _worker_command() -> list[str]:
    return [sys.executable, "-m", "lemma_host._worker"]


def _read_bounded(
    stream: Any, chunks: list[bytes], limit: int, overflow: Event
) -> None:
    total = 0
    while block := stream.read(65536):
        total += len(block)
        chunks.append(block)
        if total > limit:
            overflow.set()
            return


def _write_request(stream: Any, payload: bytes) -> None:
    try:
        stream.write(payload)
        stream.close()
    except (BrokenPipeError, OSError):
        pass


def _request_worker(payload: bytes, timeout: float) -> bytes | HostError:
    process: subprocess.Popen[bytes] | None = None
    readers: list[Thread] = []
    started = monotonic()
    try:
        with TemporaryDirectory(prefix="lemma-render-") as cache:
            environment = os.environ.copy()
            environment["MPLCONFIGDIR"] = cache
            process = subprocess.Popen(
                _worker_command(),
                cwd=Path(__file__).resolve().parent.parent,
                env=environment,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            if (
                process.stdin is None
                or process.stdout is None
                or process.stderr is None
            ):
                raise OSError("Worker pipes were not created.")
            output: list[bytes] = []
            errors: list[bytes] = []
            overflow = Event()
            for stream, destination, limit in (
                (process.stdout, output, MAX_RESPONSE_BYTES),
                (process.stderr, errors, 65536),
            ):
                reader = Thread(
                    target=_read_bounded,
                    args=(stream, destination, limit, overflow),
                    daemon=True,
                )
                reader.start()
                readers.append(reader)
            writer = Thread(
                target=_write_request, args=(process.stdin, payload), daemon=True
            )
            writer.start()
            readers.append(writer)
            while process.poll() is None:
                if overflow.is_set():
                    process.kill()
                    process.wait()
                    return HostError(
                        "The plotting worker exceeded its output limit.",
                        "Use fewer or smaller plots.",
                    )
                remaining = timeout - (monotonic() - started)
                if remaining <= 0:
                    process.kill()
                    process.wait()
                    return HostError(
                        "The plotting deadline expired; coverage is unknown.",
                        "Use a simpler program, a smaller interval, or a larger --timeout.",
                    )
                try:
                    process.wait(timeout=min(0.05, remaining))
                except subprocess.TimeoutExpired:
                    continue
            for reader in readers:
                reader.join()
            if (
                process.returncode != 0
                or overflow.is_set()
                or sum(map(len, output)) > MAX_RESPONSE_BYTES
            ):
                return HostError(
                    "The plotting worker failed or exceeded its output limit.",
                    "Try a smaller plot or check the plotting installation.",
                )
            return b"".join(output)
    except (OSError, ValueError):
        return HostError(
            "The plotting worker could not start.", "Check the Python installation."
        )
    finally:
        if process is not None:
            if process.poll() is None:
                process.kill()
            process.wait()
            for reader in readers:
                reader.join()
            for pipe in (process.stdin, process.stdout, process.stderr):
                if pipe is not None:
                    pipe.close()


def run_program(
    source: str,
    *,
    image_format: str = "svg",
    timeout: float = 30.0,
    policy: SamplingPolicy | None = None,
    document_id: str | None = None,
) -> ProgramOutput | HostError:
    """Evaluate, sample and render under one deadline; no files are exported here."""
    if not isfinite(timeout) or timeout <= 0 or timeout > 3600:
        return HostError(
            "Invalid plotting timeout.", "Choose --timeout between 0 and 3600 seconds."
        )
    if image_format not in {"png", "svg"}:
        return HostError(
            "Unsupported plot format.", "Choose a .png or .svg output path."
        )
    if len(source.encode("utf-8")) > MAX_SOURCE_BYTES:
        return HostError(
            "The program exceeds the source limit.", "Use at most 1 MiB of source."
        )
    try:
        request = json.dumps(
            {
                "source": source,
                "format": image_format,
                "policy": asdict(policy if policy is not None else SamplingPolicy()),
                "document_id": document_id,
            },
            allow_nan=False,
        ).encode("utf-8")
    except (ValueError, TypeError):
        return HostError(
            "Invalid sampling policy.", "Use finite sampling limits and tolerances."
        )
    response = _request_worker(request, timeout)
    if isinstance(response, HostError):
        return response
    try:
        message = json.loads(response)
        if message["ok"] is not True:
            error = message["error"]
            return HostError(
                error["message"],
                error["suggestion"],
                error.get("line"),
                error.get("column"),
            )
        lines = tuple(
            (int(item["line"]), str(item["text"])) for item in message["lines"]
        )
        if len(message["plots"]) > MAX_PLOTS:
            raise ValueError("Too many plots.")
        plots = tuple(
            RenderedPlot(
                int(item["line"]),
                image_format,
                b64decode(item["image"], validate=True),
                str(item["summary"]),
                tuple(str(warning) for warning in item["warnings"]),
            )
            for item in message["plots"]
        )
        if sum(len(plot.image) for plot in plots) > MAX_TOTAL_IMAGE_BYTES:
            raise ValueError("Images exceed the limit.")
        return ProgramOutput(lines, plots)
    except (ValueError, KeyError, TypeError):
        return HostError(
            "The plotting worker returned invalid data.",
            "Check the plotting installation.",
        )
