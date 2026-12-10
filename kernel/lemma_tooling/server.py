"""A bounded newline-JSON worker for editor analysis and explicit execution."""

from __future__ import annotations

import json
import sys
from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from .analysis import MAX_SOURCE_BYTES, analyze

if TYPE_CHECKING:
    from .snapshot_cache import SnapshotCache

MAX_REQUEST_BYTES = MAX_SOURCE_BYTES * 8
MAX_RESPONSE_BYTES = 2 * 1024 * 1024


def dispatch(
    request: object,
    cache: SnapshotCache | None = None,
    progress: Callable[[int, dict[str, Any] | None], None] | None = None,
    line_start: Callable[[int], None] | None = None,
) -> dict[str, Any]:
    """Validate a protocol request before parsing or evaluating source."""
    if not isinstance(request, dict) or request.get("protocol") != 1:
        return {"protocol": 1, "id": None, "error": "Unsupported worker request."}
    method = request.get("method")
    identifier = request.get("id")
    if (
        not isinstance(identifier, int)
        or isinstance(identifier, bool)
        or identifier < 1
    ):
        return {
            "protocol": 1,
            "id": None,
            "error": "Invalid worker request identifier.",
        }
    if method == "run":
        source = request.get("source")
        if not isinstance(source, str):
            return {"protocol": 1, "id": identifier, "error": "Invalid program."}
        try:
            document = request.get("document")
            if document is not None and (
                not isinstance(document, str) or not document or len(document) > 2048
            ):
                return {
                    "protocol": 1,
                    "id": identifier,
                    "error": "Invalid document identity.",
                }
            if progress is not None and (cache is None or document is None):
                return {
                    "protocol": 1,
                    "id": identifier,
                    "error": "Streaming requires a document identity.",
                }
            if cache is not None and document is not None:
                result = cache.run(document, source, progress, line_start)
            else:
                from .execution import execute

                result = execute(source)
            if progress is not None:
                return {
                    "protocol": 1,
                    "id": identifier,
                    "complete": True,
                    "revision": result["revision"],
                }
            return {"protocol": 1, "id": identifier, **result}
        except (ValueError, UnicodeError) as error:
            return {"protocol": 1, "id": identifier, "error": str(error)}
        except Exception:
            return {
                "protocol": 1,
                "id": identifier,
                "error": "Program execution failed.",
            }
    if method != "analyze":
        return {
            "protocol": 1,
            "id": identifier,
            "error": "Unsupported worker method.",
        }
    documents = request.get("documents")
    if not isinstance(documents, list) or any(
        not isinstance(item, dict)
        or not isinstance(item.get("uri"), str)
        or not isinstance(item.get("text"), str)
        for item in documents
    ):
        return {
            "protocol": 1,
            "id": identifier,
            "error": "Invalid source snapshot.",
        }
    try:
        return {"protocol": 1, "id": identifier, **analyze(documents)}
    except (ValueError, UnicodeError) as error:
        return {"protocol": 1, "id": identifier, "error": str(error)}
    except Exception:
        return {"protocol": 1, "id": identifier, "error": "Source analysis failed."}


def main(backend: dict[str, str] | None = None) -> None:
    """Read bounded requests and flush one bounded response for each request."""
    cache: SnapshotCache | None = None
    response: dict[str, Any]
    while True:
        raw = sys.stdin.buffer.readline(MAX_REQUEST_BYTES + 1)
        if not raw:
            return
        if len(raw) > MAX_REQUEST_BYTES:
            response = {
                "protocol": 1,
                "id": None,
                "error": "Python worker request exceeds the size limit.",
            }
        else:
            try:
                request = json.loads(raw)
                streamed = 0
                if (
                    isinstance(request, dict)
                    and request.get("method") == "run"
                    and request.get("document") is not None
                    and cache is None
                ):
                    from .snapshot_cache import SnapshotCache

                    cache = SnapshotCache()

                def send_event(event: dict[str, Any]) -> None:
                    nonlocal streamed
                    output = json.dumps(event, ensure_ascii=True)
                    streamed += len(output.encode("utf-8")) + 1
                    if streamed > MAX_RESPONSE_BYTES:
                        raise ValueError(
                            "Python worker response exceeds the size limit."
                        )
                    sys.stdout.write(output + "\n")
                    sys.stdout.flush()

                def emit(
                    line: int,
                    result: dict[str, Any] | None,
                    request_id: object = request.get("id")
                    if isinstance(request, dict)
                    else None,
                ) -> None:
                    send_event(
                        {
                            "protocol": 1,
                            "id": request_id,
                            "event": "line",
                            "line": line,
                            "result": result,
                        }
                    )

                def start_line(
                    line: int,
                    request_id: object = request.get("id")
                    if isinstance(request, dict)
                    else None,
                ) -> None:
                    send_event(
                        {
                            "protocol": 1,
                            "id": request_id,
                            "event": "line-start",
                            "line": line,
                        }
                    )

                streaming = (
                    isinstance(request, dict)
                    and request.get("method") == "run"
                    and request.get("stream") is True
                )
                response = dispatch(
                    request,
                    cache,
                    emit if streaming else None,
                    start_line if streaming else None,
                )
                if (
                    backend is not None
                    and isinstance(request, dict)
                    and request.get("method") == "run"
                ):
                    response["backend"] = backend
            except (ValueError, UnicodeError):
                response = {"protocol": 1, "id": None, "error": "Invalid JSON request."}
        output = json.dumps(response, ensure_ascii=True)
        if len(output.encode("utf-8")) > MAX_RESPONSE_BYTES:
            output = json.dumps(
                {
                    "protocol": 1,
                    "id": response.get("id"),
                    "error": "Python worker response exceeds the size limit.",
                }
            )
        sys.stdout.write(output + "\n")
        sys.stdout.flush()
        if len(raw) > MAX_REQUEST_BYTES:
            return
