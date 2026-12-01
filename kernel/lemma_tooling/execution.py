"""Explicit, source-bounded execution snapshots for editor hosts."""

from dataclasses import asdict
from hashlib import sha256
from typing import Any

from lemma_math import ErrorResult, Session, TextResult, ValueResult
from lemma_math.ast import (
    AssumingExpr,
    Call,
    Derivative,
    DSolve,
    Evaluate,
    FunctionDefinition,
    FunctionReference,
    Group,
    Integral,
    Limit,
    OperationExpr,
    Solve,
    SolveSystem,
    Statement,
    Substitute,
    Summation,
    Transform,
    ValueDefinition,
    VectorDerivative,
)
from lemma_math.errors import InputError
from lemma_math.parser import parse_line
from lemma_math.rendering import render_value
from lemma_math.values import FunctionValue, ODESolutionValue

from .analysis import MAX_LINES, MAX_SOURCE_BYTES


def operation_label(statement: Statement | None) -> str:
    """Classify the outermost parsed operation for an editor presentation."""
    target = None
    node: object
    if isinstance(statement, FunctionDefinition):
        target, node = statement.target.name, statement.body
    elif isinstance(statement, ValueDefinition):
        target, node = statement.target.name, statement.expression
    elif isinstance(statement, DSolve):
        return f"DSOLVE → {statement.function.name}"
    elif isinstance(statement, Evaluate):
        node = statement.expression
    else:
        node = statement
    while isinstance(node, (Group, OperationExpr)):
        node = node.operand if isinstance(node, Group) else node.operation
    label = None
    if isinstance(node, (FunctionReference, Call)) and node.primes:
        label = "DERIVATIVE"
    elif isinstance(node, Call):
        label = {
            "Linsolve": "LINEAR SOLVE",
            "Eigenvalues": "EIGENVALUES",
            "Eigenvectors": "EIGENVECTORS",
        }.get(node.name)
    elif isinstance(node, VectorDerivative):
        label = node.kind.upper()
    elif isinstance(node, Transform):
        label = {
            "simplify": "SIMPLIFY",
            "expand": "EXPAND",
            "factor": "FACTOR",
            "approx": "APPROXIMATE",
        }[node.operation]
    else:
        label = next(
            (
                value
                for kind, value in (
                    (Derivative, "DERIVATIVE"),
                    (Integral, "INTEGRAL"),
                    (Limit, "LIMIT"),
                    (Summation, "SUM"),
                    (Solve, "SOLVE"),
                    (SolveSystem, "SOLVE"),
                    (Substitute, "SUBSTITUTE"),
                    (AssumingExpr, "ASSUMING"),
                )
                if isinstance(node, kind)
            ),
            None,
        )
    if label and target:
        return f"{label} → {target}"
    return label or (
        "FUNCTION"
        if isinstance(statement, FunctionDefinition)
        else "DEFINITION"
        if target
        else "EVALUATE"
    )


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
    results = [
        item
        for line, raw in enumerate(source_lines, 1)
        if (item := execute_line(session, line, raw)) is not None
    ]
    return {"revision": sha256(source_bytes).hexdigest(), "lines": results}


def execute_line(session: Session, line: int, raw_source: str) -> dict[str, Any] | None:
    """Evaluate a physical source line using the supplied document session."""
    text = raw_source.removesuffix("\r")
    if not text.strip() or text.lstrip().startswith("#"):
        return None

    name: str | None = None
    try:
        statement = parse_line(text, line)
    except (InputError, RecursionError):
        statement = None
    if isinstance(statement, (FunctionDefinition, ValueDefinition)):
        name = statement.target.name
    elif isinstance(statement, DSolve):
        name = statement.function.name
    label = operation_label(statement)
    result = session.evaluate(text, line)
    if isinstance(result, ErrorResult):
        return {
            "line": line,
            "source": text,
            "kind": "error",
            "label": label,
            "binding": None,
            "error": asdict(result.error),
        }
    if isinstance(result, ValueResult):
        binding = None
        if isinstance(statement, DSolve) and isinstance(result.value, ODESolutionValue):
            presentation = render_value(
                result.value.solution, statement.function.position
            )
            binding = {
                "name": statement.function.name,
                "kind": "function",
                "text": presentation.text,
                "latex": presentation.latex,
                "line": line,
            }
        elif name is not None and isinstance(
            statement, (FunctionDefinition, ValueDefinition)
        ):
            presentation = render_value(result.value, statement.target.position)
            binding = {
                "name": name,
                "kind": "function"
                if isinstance(result.value, FunctionValue)
                else "value",
                "text": presentation.text,
                "latex": presentation.latex,
                "line": line,
            }
        return {
            "line": line,
            "source": text,
            "kind": "value",
            "label": label,
            "binding": binding,
            "name": name,
            "text": result.presentation.text,
            "latex": result.presentation.latex,
        }
    if isinstance(result, TextResult) and result.text:
        return {
            "line": line,
            "source": text,
            "kind": "text",
            "label": label,
            "binding": None,
            "text": result.text,
        }
    return None
