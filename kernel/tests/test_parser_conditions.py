"""Condition grammar goldens remain independent of the algebra backend."""

import random

import pytest

from lemma_math import ErrorResult, Session
from lemma_math.ast import (
    Binary,
    BooleanLiteral,
    Comparison,
    Evaluate,
    Logical,
    LogicalNot,
    Name,
    Negative,
    Number,
    PiecewiseExpr,
    Position,
)
from lemma_math.errors import InputError
from lemma_math.parser import parse_line


def test_logic_precedence_and_relation_ast() -> None:
    statement = parse_line("not x<0 or y==2 and true")
    assert statement == Evaluate(
        Logical(
            "or",
            LogicalNot(
                Comparison(
                    "<",
                    Name("x", Position(1, 5)),
                    Number("0", Position(1, 7)),
                    Position(1, 6),
                ),
                Position(1, 1),
            ),
            Logical(
                "and",
                Comparison(
                    "==",
                    Name("y", Position(1, 12)),
                    Number("2", Position(1, 15)),
                    Position(1, 13),
                ),
                BooleanLiteral(True, Position(1, 21)),
                Position(1, 17),
            ),
            Position(1, 9),
        )
    )


def test_comparisons_bind_below_unchanged_arithmetic() -> None:
    statement = parse_line("-x^2<2x")
    assert statement == Evaluate(
        Comparison(
            "<",
            Negative(
                Binary(
                    "^",
                    Name("x", Position(1, 2)),
                    Number("2", Position(1, 4)),
                    Position(1, 3),
                ),
                Position(1, 1),
            ),
            Binary(
                "*",
                Number("2", Position(1, 6)),
                Name("x", Position(1, 7)),
                Position(1, 7),
            ),
            Position(1, 5),
        )
    )


def test_piecewise_lowers_ordered_pairs_and_fallback() -> None:
    statement = parse_line("Piecewise(1,true,2)", line=8)
    assert isinstance(statement, Evaluate)
    node = statement.expression
    assert isinstance(node, PiecewiseExpr)
    assert node.branches == (
        (Number("1", Position(8, 11)), BooleanLiteral(True, Position(8, 13))),
    )
    assert node.fallback == Number("2", Position(8, 18))
    assert node.span is not None
    assert (node.span.start.column, node.span.end.column) == (1, 20)


@pytest.mark.parametrize(
    ("source", "message", "column", "end"),
    [
        ("\tθ < i", "Ordered comparisons require real operands.", 4, 5),
        ("  not 2", "A Boolean condition is required.", 7, 8),
        ("  0 < x < 1", "Chained comparisons are not supported.", 9, 10),
        ("\tθ>=i", "Ordered comparisons require real operands.", 3, 5),
    ],
)
def test_condition_diagnostics_preserve_original_code_point_spans(
    source: str,
    message: str,
    column: int,
    end: int,
) -> None:
    result = Session().evaluate(source, line=9)
    assert isinstance(result, ErrorResult)
    assert result.error.message == message
    assert (
        result.error.line,
        result.error.column,
        result.error.end_line,
        result.error.end_column,
    ) == (9, column, 9, end)


@pytest.mark.parametrize("word", ["true", "false", "and", "or", "not", "Piecewise"])
def test_new_reserved_names_are_rejected_as_parameters(word: str) -> None:
    assert isinstance(Session().evaluate(f"f({word})=1"), ErrorResult)


def test_piecewise_branch_limit_is_checked_before_evaluation() -> None:
    source = "Piecewise(" + ",".join(["missing(x),true"] * 65) + ",0)"
    result = Session().evaluate(source)
    assert isinstance(result, ErrorResult)
    assert (
        result.error.message
        == "A piecewise expression has too many branches; the limit is 64."
    )


def test_condition_parser_handles_seeded_malformed_token_streams() -> None:
    randomizer = random.Random(20261128)
    tokens = (
        "x",
        "θ",
        "1",
        "true",
        "false",
        "not",
        "and",
        "or",
        "==",
        "!=",
        "<=",
        ">=",
        "<",
        ">",
        "=",
        "-",
        "^",
        "*",
        "Piecewise",
        "At",
        "Solve",
        "(",
        ")",
        "[",
        "]",
        ",",
        " ",
        "\t",
        "💥",
    )
    for _ in range(2000):
        source = " ".join(randomizer.choices(tokens, k=randomizer.randrange(1, 35)))
        try:
            parse_line(source, line=3)
        except InputError as error:
            assert error.error.line == 3
            assert error.error.column >= 1
            assert error.error.suggestion
