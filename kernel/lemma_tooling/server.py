"""A bounded newline-JSON source-analysis worker for editor hosts."""

import json
import sys
from typing import Any

from .analysis import MAX_SOURCE_BYTES, analyze

MAX_REQUEST_BYTES = MAX_SOURCE_BYTES * 8
MAX_RESPONSE_BYTES = 2 * 1024 * 1024


def dispatch(request: object) -> dict[str, Any]:
    """Validate a protocol request without invoking arbitrary methods or source."""
    if (
        not isinstance(request, dict)
        or request.get("protocol") != 1
        or request.get("method") != "analyze"
    ):
        return {"protocol": 1, "id": None, "error": "Unsupported analysis request."}
    identifier = request.get("id")
    documents = request.get("documents")
    if (
        not isinstance(identifier, int)
        or isinstance(identifier, bool)
        or not isinstance(documents, list)
        or any(
            not isinstance(item, dict)
            or not isinstance(item.get("uri"), str)
            or not isinstance(item.get("text"), str)
            for item in documents
        )
    ):
        return {
            "protocol": 1,
            "id": identifier if isinstance(identifier, int) else None,
            "error": "Invalid source snapshot.",
        }
    try:
        return {"protocol": 1, "id": identifier, **analyze(documents)}
    except (ValueError, UnicodeError) as error:
        return {"protocol": 1, "id": identifier, "error": str(error)}
    except Exception:
        return {"protocol": 1, "id": identifier, "error": "Source analysis failed."}


def main() -> None:
    """Read bounded requests and flush one bounded response for each request."""
    while True:
        raw = sys.stdin.buffer.readline(MAX_REQUEST_BYTES + 1)
        if not raw:
            return
        if len(raw) > MAX_REQUEST_BYTES:
            response = {
                "protocol": 1,
                "id": None,
                "error": "Analysis request exceeds the size limit.",
            }
        else:
            try:
                response = dispatch(json.loads(raw))
            except (ValueError, UnicodeError):
                response = {"protocol": 1, "id": None, "error": "Invalid JSON request."}
        output = json.dumps(response, ensure_ascii=True)
        if len(output.encode("utf-8")) > MAX_RESPONSE_BYTES:
            output = json.dumps(
                {
                    "protocol": 1,
                    "id": response.get("id"),
                    "error": "Analysis response exceeds the size limit.",
                }
            )
        sys.stdout.write(output + "\n")
        sys.stdout.flush()
        if len(raw) > MAX_REQUEST_BYTES:
            return
