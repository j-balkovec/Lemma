"""Run complete Lemma programs in an owned, killable, JSON-only worker."""

import json
import os
import subprocess
import sys
from base64 import b64decode
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from hashlib import sha256
from math import isfinite
from pathlib import Path
from threading import Event, Thread
from time import monotonic
from typing import Any

from lemma_math.plot_data import SamplingPolicy

from .errors import HostError

MAX_SOURCE_BYTES = 1024 * 1024
MAX_RESPONSE_BYTES = 24 * 1024 * 1024
MAX_TOTAL_IMAGE_BYTES = 16 * 1024 * 1024
MAX_PLOTS = 16


@contextmanager
def _renderer_cache() -> Iterator[Path]:
    configured = os.environ.get("LEMMA_PLOT_CACHE")
    if configured:
        cache = Path(configured).expanduser()
    elif sys.platform == "darwin":
        cache = Path.home() / "Library" / "Caches" / "Lemma" / "matplotlib"
    elif sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
        cache = base / "Lemma" / "Cache" / "matplotlib"
    else:
        base = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache"))
        cache = base / "lemma" / "matplotlib"
    cache.mkdir(parents=True, exist_ok=True, mode=0o700)
    yield cache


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
    document_id: str | None = None
    revision: str | None = None


def _worker_command() -> list[str]:
    return [sys.executable, "-m", "lemma_host._worker"]


def _read_bounded(
    stream: Any, chunks: list[bytes], limit: int, overflow: Event, stopped: Event
) -> None:
    total = 0
    while not stopped.is_set():
        try:
            block = os.read(stream.fileno(), 65536)
        except BlockingIOError:
            stopped.wait(0.01)
            continue
        except (OSError, ValueError):
            return
        if not block:
            return
        total += len(block)
        chunks.append(block)
        if total > limit:
            overflow.set()
            return


def _write_request(stream: Any, payload: bytes, stopped: Event) -> None:
    try:
        remaining = memoryview(payload)
        while remaining and not stopped.is_set():
            try:
                count = os.write(stream.fileno(), remaining)
                remaining = remaining[count:]
            except BlockingIOError:
                stopped.wait(0.01)
    except (OSError, ValueError):
        pass
    finally:
        stream.close()


def _request_worker(payload: bytes, timeout: float) -> bytes | HostError:
    process: subprocess.Popen[bytes] | None = None
    readers: list[Thread] = []
    stopped = Event()
    started = monotonic()
    try:
        with _renderer_cache() as cache:
            environment = os.environ.copy()
            environment["MPLCONFIGDIR"] = str(cache)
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
            for active_pipe in (process.stdin, process.stdout, process.stderr):
                os.set_blocking(active_pipe.fileno(), False)
            output: list[bytes] = []
            errors: list[bytes] = []
            overflow = Event()
            for stream, destination, limit in (
                (process.stdout, output, MAX_RESPONSE_BYTES),
                (process.stderr, errors, 65536),
            ):
                reader = Thread(
                    target=_read_bounded,
                    args=(stream, destination, limit, overflow, stopped),
                    daemon=True,
                )
                reader.start()
                readers.append(reader)
            writer = Thread(
                target=_write_request,
                args=(process.stdin, payload, stopped),
                daemon=True,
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
                reader.join(max(0, timeout - (monotonic() - started)))
                if reader.is_alive():
                    return HostError(
                        "The plotting deadline expired; coverage is unknown.",
                        "Use a simpler program, a smaller interval, or a larger --timeout.",
                    )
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
            "The plotting worker could not start.",
            "Check the Python installation and set LEMMA_PLOT_CACHE to a writable directory.",
        )
    finally:
        stopped.set()
        if process is not None:
            if process.poll() is None:
                process.kill()
            process.wait()
            for reader in readers:
                reader.join(timeout=0.1)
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
    if len(source) > MAX_SOURCE_BYTES:
        return HostError(
            "The program exceeds the source limit.", "Use at most 1 MiB of source."
        )
    try:
        encoded = source.encode("utf-8")
    except UnicodeError:
        return HostError(
            "The program is not valid UTF-8 text.", "Use valid Unicode text."
        )
    if len(encoded) > MAX_SOURCE_BYTES:
        return HostError(
            "The program exceeds the source limit.", "Use at most 1 MiB of source."
        )
    revision = sha256(encoded).hexdigest()
    try:
        request = json.dumps(
            {
                "source": source,
                "format": image_format,
                "policy": asdict(policy if policy is not None else SamplingPolicy()),
                "document_id": document_id,
                "revision": revision,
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
        return ProgramOutput(lines, plots, document_id, revision)
    except (ValueError, KeyError, TypeError):
        return HostError(
            "The plotting worker returned invalid data.",
            "Check the plotting installation.",
        )
