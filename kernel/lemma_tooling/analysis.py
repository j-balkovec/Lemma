"""Bounded parse-only source snapshots; never evaluate while editing."""

import re
from dataclasses import asdict
from typing import Any

from lemma_math.ast import FunctionDefinition, FunctionReference, Name, ValueDefinition
from lemma_math.errors import InputError
from lemma_math.evaluator import builtin, validate_variable
from lemma_math.parser import parse_line

from .catalog import load_catalog

MAX_SOURCE_BYTES = 512 * 1024
MAX_DOCUMENTS = 128
MAX_LINES = 10000


def analyze(documents: list[dict[str, str]]) -> dict[str, Any]:
    """Return original code-point spans, source definitions and parser diagnostics."""
    if (
        len(documents) > MAX_DOCUMENTS
        or sum(len(item["text"].encode("utf-8")) for item in documents)
        > MAX_SOURCE_BYTES
    ):
        raise ValueError("Source snapshot exceeds the analysis limit.")
    symbols: list[dict[str, Any]] = []
    diagnostics: list[dict[str, Any]] = []
    known: dict[str, dict[str, Any]] = {
        entry.name: {"kind": "function", "parameters": ["x"]}
        for entry in load_catalog()
        if builtin(entry.name) is not None
    }
    line_count = 0
    for document in documents:
        uri, text = document["uri"], document["text"]
        for line, source in enumerate(text.split("\n"), 1):
            line_count += 1
            if line_count > MAX_LINES:
                raise ValueError("Source snapshot exceeds the line limit.")
            source = source.removesuffix("\r")
            try:
                statement = parse_line(source, line)
                if not isinstance(statement, (FunctionDefinition, ValueDefinition)):
                    continue
                validate_variable(statement.target)
                if isinstance(statement, FunctionDefinition):
                    for parameter in statement.parameters:
                        validate_variable(parameter)
                    parameters = [parameter.name for parameter in statement.parameters]
                    parameter_spans = [
                        {
                            "name": parameter.name,
                            "column": parameter.position.column,
                            "endColumn": parameter.span.end.column
                            if parameter.span
                            else parameter.position.column + len(parameter.name),
                        }
                        for parameter in statement.parameters
                    ]
                    kind = "function"
                else:
                    parameters, parameter_spans = [], []
                    kind = "variable"
                    expression = statement.expression
                    if (
                        isinstance(expression, (Name, FunctionReference))
                        and expression.name in known
                    ):
                        inherited = known[expression.name]
                        if inherited["kind"] == "function":
                            kind, parameters = "function", inherited["parameters"]
                target = statement.target
                symbol = {
                    "uri": uri,
                    "name": target.name,
                    "kind": kind,
                    "parameters": parameters,
                    "parameterSpans": parameter_spans,
                    "line": line,
                    "column": target.position.column,
                    "endColumn": target.span.end.column
                    if target.span
                    else target.position.column + len(target.name),
                    "source": source.strip(),
                    "endLineColumn": len(source) + 1,
                }
                symbols.append(symbol)
                known[target.name] = symbol
            except InputError as error:
                diagnostics.append({"uri": uri, **asdict(error.error)})
                partial = _partial_function(source, line, uri)
                if partial is not None:
                    symbols.append(partial)
            except RecursionError:
                diagnostics.append(
                    {
                        "uri": uri,
                        "message": "This line is too deeply nested.",
                        "line": line,
                        "column": 1,
                        "suggestion": "Split it into smaller expressions.",
                        "end_line": line,
                        "end_column": len(source) + 1,
                        "related": [],
                    }
                )
    return {"symbols": symbols, "diagnostics": diagnostics}


def _partial_function(source: str, line: int, uri: str) -> dict[str, Any] | None:
    """Recover only a reference-parser-validated head for local editing scope."""
    head = re.match(
        r"^(\s*(?:[A-Za-z_][A-Za-z_0-9]*|[πθ∞√])\([^()\n]*\)\s*)=(?!=)", source
    )
    if head is None:
        return None
    try:
        statement = parse_line(head.group(1) + "=0", line)
        if not isinstance(statement, FunctionDefinition):
            return None
        validate_variable(statement.target)
        for parameter in statement.parameters:
            validate_variable(parameter)
        target = statement.target
        return {
            "uri": uri,
            "name": target.name,
            "kind": "function",
            "parameters": [parameter.name for parameter in statement.parameters],
            "parameterSpans": [
                {
                    "name": parameter.name,
                    "column": parameter.position.column,
                    "endColumn": parameter.span.end.column
                    if parameter.span
                    else parameter.position.column + len(parameter.name),
                }
                for parameter in statement.parameters
            ],
            "line": line,
            "column": target.position.column,
            "endColumn": target.span.end.column
            if target.span
            else target.position.column + len(target.name),
            "endLineColumn": len(source) + 1,
            "source": source.strip(),
            "partial": True,
        }
    except InputError:
        return None
