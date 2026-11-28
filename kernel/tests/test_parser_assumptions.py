"""Backend-independent scoped declaration grammar and original source ranges."""

from lemma_math import ErrorResult, Session
from lemma_math.ast import (
    AssumingExpr,
    AssumptionDeclaration,
    Call,
    Evaluate,
    Name,
    Position,
)
from lemma_math.parser import parse_line


def test_assuming_ast_preserves_contextual_declarations() -> None:
    statement = parse_line("assuming(x,real(x))", line=7)
    expected = AssumingExpr(
        Name("x", Position(7, 10)),
        (AssumptionDeclaration("real", Name("x", Position(7, 17))),),
        Position(7, 1),
    )
    assert statement == Evaluate(expected)
    assert isinstance(statement, Evaluate)
    assert statement.expression.span is not None
    assert statement.expression.span.end == Position(7, 20)


def test_property_spellings_remain_ordinary_calls_outside_declarations() -> None:
    for name in ("real", "positive", "negative", "integer"):
        statement = parse_line(f"{name}(x)")
        assert isinstance(statement, Evaluate)
        assert isinstance(statement.expression, Call)
        assert statement.expression.name == name


def test_scope_declaration_limit_is_checked_before_body_evaluation() -> None:
    source = "assuming(missing(x)," + ",".join(f"real(x{i})" for i in range(33)) + ")"
    result = Session().evaluate(source)
    assert isinstance(result, ErrorResult)
    assert result.error.message == "Invalid assuming form."


def test_assuming_is_reserved_in_definition_and_local_binder_positions() -> None:
    for source in ("assuming=3", "f(assuming)=assuming", "diff(x,assuming)"):
        assert isinstance(Session().evaluate(source), ErrorResult)
