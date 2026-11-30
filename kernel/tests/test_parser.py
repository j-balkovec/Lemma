"""Golden AST cases verify grouping, precedence, and original coordinates."""

import pytest

from lemma_math.ast import (
    Binary,
    Binding,
    Derivative,
    Evaluate,
    Expr,
    FunctionReference,
    Group,
    Name,
    Negative,
    Number,
    OperationExpr,
    Position,
    Substitute,
)
from lemma_math.parser import parse_line


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (
            "2x",
            Binary(
                "*",
                Number("2", Position(1, 1)),
                Name("x", Position(1, 2)),
                Position(1, 2),
            ),
        ),
        (
            "-x^2",
            Negative(
                Binary(
                    "^",
                    Name("x", Position(1, 2)),
                    Number("2", Position(1, 4)),
                    Position(1, 3),
                ),
                Position(1, 1),
            ),
        ),
        (
            "2^3^2",
            Binary(
                "^",
                Number("2", Position(1, 1)),
                Binary(
                    "^",
                    Number("3", Position(1, 3)),
                    Number("2", Position(1, 5)),
                    Position(1, 4),
                ),
                Position(1, 2),
            ),
        ),
        (
            "(x)",
            Group(Name("x", Position(1, 2)), Position(1, 1)),
        ),
        (
            "Diff(x,x)",
            OperationExpr(
                Derivative(Name("x", Position(1, 6)), Name("x", Position(1, 8))),
                Position(1, 1),
            ),
        ),
        (
            "At(x,x=2)",
            Substitute(
                Name("x", Position(1, 4)),
                (Binding(Name("x", Position(1, 6)), Number("2", Position(1, 8))),),
                Position(1, 1),
            ),
        ),
        ("f'", FunctionReference("f", 1, Position(1, 1))),
    ],
)
def test_parser_builds_backend_independent_ast(source: str, expected: Expr) -> None:
    statement = parse_line(source)
    assert statement == Evaluate(expected)


def test_pasted_alias_preserves_source_position() -> None:
    assert parse_line("θ", 7) == Evaluate(Name("theta", Position(7, 1)))
