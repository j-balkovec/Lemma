"""Explicit, source-bounded execution snapshots for editor hosts."""

from dataclasses import asdict
from typing import Any

from lemma_math import ErrorResult, Session, TextResult, ValueResult
from lemma_math.ast import FunctionDefinition, ValueDefinition
from lemma_math.errors import InputError
from lemma_math.parser import parse_line

from .analysis import MAX_LINES, MAX_SOURCE_BYTES


def execute(source: str) -> dict[str, Any]:
    """Evaluate one document from the top and return rendered line snapshots."""
    try:
        source_bytes = source.encode("utf-8")
    except UnicodeError as error:
        raise ValueError("Source is not valid UTF-8 text.") from error
    if len(source_bytes) > MAX_SOURCE_BYTES:
        raise ValueError("Source snapshot exceeds the execution limit.")

    source_lines = source.split("\n")
    if len(source_lines) > MAX_LINES:
        raise ValueError("Source snapshot exceeds the line limit.")

    session = Session()
    results: list[dict[str, Any]] = []
    for line, raw_source in enumerate(source_lines, 1):
        text = raw_source.removesuffix("\r")
        if not text.strip() or text.lstrip().startswith("#"):
            continue

        name: str | None = None
        try:
            statement = parse_line(text, line)
        except (InputError, RecursionError):
            statement = None
        if isinstance(statement, (FunctionDefinition, ValueDefinition)):
            name = statement.target.name

        result = session.evaluate(text, line)
        if isinstance(result, ErrorResult):
            results.append(
                {
                    "line": line,
                    "source": text,
                    "kind": "error",
                    "error": asdict(result.error),
                }
            )
        elif isinstance(result, ValueResult):
            results.append(
                {
                    "line": line,
                    "source": text,
                    "kind": "value",
                    "name": name,
                    "text": result.presentation.text,
                    "latex": result.presentation.latex,
                }
            )
        elif isinstance(result, TextResult) and result.text:
            results.append(
                {
                    "line": line,
                    "source": text,
                    "kind": "text",
                    "text": result.text,
                }
            )
    return {"lines": results}
