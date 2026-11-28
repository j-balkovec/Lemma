"""Owned subprocess entry point: bounded JSON in and JSON/image bytes out."""

import json
import sys
from base64 import b64encode
from dataclasses import asdict
from typing import Any

from .errors import HostError
from .process import MAX_PLOTS, MAX_SOURCE_BYTES, MAX_TOTAL_IMAGE_BYTES
from .rendering import render_plot


def _error(error: HostError) -> dict[str, Any]:
    return {"ok": False, "error": asdict(error)}


def _evaluate(request: dict[str, Any]) -> dict[str, Any]:
    from lemma_math import ErrorResult, PlotValue, Session, ValueResult, sample_plot
    from lemma_math.plot_data import SamplingPolicy

    source = request["source"]
    if not isinstance(source, str) or len(source.encode("utf-8")) > MAX_SOURCE_BYTES:
        return _error(
            HostError("The program exceeds the source limit.", "Use a smaller program.")
        )
    policy = SamplingPolicy(**request["policy"])
    session = Session()
    lines: list[dict[str, Any]] = []
    plots: list[dict[str, Any]] = []
    total_image_bytes = 0
    for line, text in enumerate(source.split("\n"), 1):
        result = session.evaluate(
            text.removesuffix("\r"),
            line,
            document_id=request.get("document_id"),
            revision=request.get("revision"),
        )
        if isinstance(result, ErrorResult):
            error = result.error
            return _error(
                HostError(error.message, error.suggestion, error.line, error.column)
            )
        presentation = (
            result.presentation if isinstance(result, ValueResult) else result
        )
        lines.append({"line": line, "text": presentation.text})
        if not isinstance(result, ValueResult) or not isinstance(
            result.value, PlotValue
        ):
            continue
        if len(plots) >= MAX_PLOTS:
            return _error(
                HostError(
                    "The program contains too many plots.",
                    "Export at most 16 plots per program.",
                    line,
                    1,
                )
            )
        data = sample_plot(result.value, policy)
        if isinstance(data, ErrorResult):
            error = data.error
            return _error(
                HostError(error.message, error.suggestion, error.line, error.column)
            )
        image = render_plot(data, request["format"])
        if isinstance(image, HostError):
            return _error(image)
        total_image_bytes += len(image)
        if total_image_bytes > MAX_TOTAL_IMAGE_BYTES:
            return _error(
                HostError(
                    "Plot images exceed the output limit.",
                    "Use fewer or smaller plots.",
                    line,
                    1,
                )
            )
        plots.append(
            {
                "line": line,
                "image": b64encode(image).decode("ascii"),
                "summary": presentation.text,
                "warnings": list(data.warnings),
            }
        )
    return {"ok": True, "lines": lines, "plots": plots}


def main() -> None:
    """Keep worker/backend exceptions out of the user-facing transport."""
    try:
        raw = sys.stdin.buffer.read(MAX_SOURCE_BYTES * 8 + 1)
        if len(raw) > MAX_SOURCE_BYTES * 8:
            raise ValueError("Request exceeds the limit.")
        response = _evaluate(json.loads(raw))
    except Exception:
        response = _error(
            HostError(
                "The plotting worker could not evaluate the program.",
                "Check the program and plotting installation.",
            )
        )
    sys.stdout.write(json.dumps(response, allow_nan=False))


if __name__ == "__main__":
    main()
