"""Structured grammar and source ranges are independent of runtime evaluation."""

import pytest

from lemma_math.ast import (
    Binary,
    Call,
    Derivative,
    Evaluate,
    Expr,
    FunctionDefinition,
    FunctionReference,
    Index,
    Integral,
    ListLiteral,
    Name,
    Negative,
    Number,
    OperationExpr,
    Position,
    Span,
    Substitute,
    Summation,
)
from lemma_math.errors import InputError
from lemma_math.lexer import tokenize
from lemma_math.parser import parse_line
from lemma_math.vocabulary import STRUCTURED_NAMES


def expression(source: str, line: int = 1) -> Expr:
    statement = parse_line(source, line)
    assert isinstance(statement, Evaluate)
    return statement.expression


def span(start: int, end: int, line: int = 1) -> Span:
    return Span(Position(line, start), Position(line, end))


@pytest.mark.parametrize("source", ["[]", "[1]", "[1,2,]", "[[1],[],[2,3]]"])
def test_lists_include_empty_trailing_comma_and_ragged_literals(source: str) -> None:
    result = expression(source)
    assert isinstance(result, ListLiteral)
    assert result.span == span(1, len(source) + 1)


def test_nested_list_spans_cover_original_brackets() -> None:
    result = expression(" [[1], [], [2,3,]] # kept original", 9)
    assert isinstance(result, ListLiteral)
    assert result.span == span(2, 19, 9)
    assert [element.span for element in result.elements] == [
        span(3, 6, 9),
        span(8, 10, 9),
        span(12, 18, 9),
    ]


def test_indexing_repeats_and_ignores_whitespace() -> None:
    result = expression("v [1] [2/2]")
    assert isinstance(result, Index)
    assert result.position == Position(1, 7)
    assert result.span == span(1, 12)
    assert isinstance(result.base, Index)
    assert result.base.span == span(1, 6)
    assert isinstance(result.indices[0], Binary)
    assert result.indices[0].span == span(8, 11)


def test_indexing_binds_tighter_than_power_and_unary_minus() -> None:
    result = expression("-v[1]^2 .^ 3")
    assert isinstance(result, Negative)
    power = result.operand
    assert isinstance(power, Binary) and power.operator == "^"
    assert isinstance(power.left, Index)
    assert isinstance(power.right, Binary) and power.right.operator == ".^"


@pytest.mark.parametrize("source", ["2[1,2]", "[1,2][1]", "(u + v) [1, 2]"])
def test_brackets_after_any_expression_are_postfix_indexing(source: str) -> None:
    assert isinstance(expression(source), Index)


@pytest.mark.parametrize("source", ["[1,2]x", "[1,2](x)", "[1,2]2"])
def test_lists_are_not_implicit_multiplication_operands(source: str) -> None:
    with pytest.raises(InputError, match="Unexpected input after expression"):
        parse_line(source)


@pytest.mark.parametrize("source", ["2([1,2])", "([1,2])x"])
def test_grouped_lists_are_not_implicit_multiplication_operands(source: str) -> None:
    with pytest.raises(InputError):
        parse_line(source)


@pytest.mark.parametrize("operator", [".+", ".-", ".*", "./", ".^", "@"])
def test_structured_operator_tokens_and_spans(operator: str) -> None:
    result = expression(f"(a + b) {operator} Vector([c,d])", 4)
    assert isinstance(result, Binary)
    assert result.operator == operator
    assert result.position == Position(4, 9)
    assert result.left.span == span(1, 8, 4)
    assert result.right.span == span(10 + len(operator), 23 + len(operator), 4)
    assert result.span == span(1, 23 + len(operator), 4)


def test_dotted_operators_use_existing_arithmetic_precedence() -> None:
    result = expression("a .+ b @ c .* d .^ e .^ f")
    assert isinstance(result, Binary) and result.operator == ".+"
    assert isinstance(result.right, Binary) and result.right.operator == ".*"
    assert isinstance(result.right.left, Binary) and result.right.left.operator == "@"
    power = result.right.right
    assert isinstance(power, Binary) and power.operator == ".^"
    assert isinstance(power.right, Binary) and power.right.operator == ".^"


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("1.*v", ["1", ".*", "v"]),
        ("1.+v", ["1", ".+", "v"]),
        ("1.-v", ["1", ".-", "v"]),
        ("1./v", ["1", "./", "v"]),
        ("1.^v", ["1", ".^", "v"]),
        ("1..3", ["1", "..", "3"]),
        ("1.25.*v", ["1.25", ".*", "v"]),
        (".5.+v", [".5", ".+", "v"]),
        ("1.e2.*v", ["1.e2", ".*", "v"]),
        ("1.", ["1."]),
    ],
)
def test_decimal_lexing_preserves_dotted_operators_and_ranges(
    source: str, expected: list[str]
) -> None:
    assert [token.text for token in tokenize(source) if token.kind != "end"] == expected


@pytest.mark.parametrize("source", ["A[1:2]", "A[:]", "A[1..2]", "A[(1:2)]"])
def test_index_ranges_have_the_specified_error_and_marker_span(source: str) -> None:
    marker = ".." if ".." in source else ":"
    start = source.index(marker) + 1
    with pytest.raises(InputError) as caught:
        parse_line(source, 6)
    error = caught.value.error
    assert error.message == "Index ranges are not supported in v0.3."
    assert error.suggestion == (
        "Use individual 1-based indices, Row(A,i), or Column(A,j)."
    )
    assert (error.line, error.column) == (6, start)
    assert (error.end_line, error.end_column) == (6, start + len(marker))


def test_existing_nodes_receive_half_open_original_code_point_spans() -> None:
    result = expression("\tθ + -f''(At((x),x=2)) # tail", 8)
    assert isinstance(result, Binary)
    assert result.span == span(2, 23, 8)
    assert isinstance(result.left, Name) and result.left.span == span(2, 3, 8)
    assert isinstance(result.right, Negative) and result.right.span == span(6, 23, 8)
    call = result.right.operand
    assert isinstance(call, Call) and call.span == span(7, 23, 8)
    substitution = call.arguments[0]
    assert isinstance(substitution, Substitute)
    assert substitution.span == span(11, 22, 8)
    assert substitution.expression.span == span(14, 17, 8)
    assert substitution.bindings[0].target.span == span(18, 19, 8)
    assert substitution.bindings[0].expression.span == span(20, 21, 8)


def test_prime_reference_span_includes_primes() -> None:
    result = expression("f''")
    assert isinstance(result, FunctionReference)
    assert result.span == span(1, 4)


def test_special_forms_retain_full_call_spans() -> None:
    result = expression("Diff([x,x^2],x)")
    assert isinstance(result, OperationExpr)
    assert result.span == span(1, 16)
    assert isinstance(result.operation, Derivative)
    assert result.operation.expression.span == span(6, 13)
    assert result.operation.variable.span == span(14, 15)


def test_definition_head_names_and_parameters_have_spans() -> None:
    result = parse_line("f(x,y) = [x,y]")
    assert isinstance(result, FunctionDefinition)
    assert result.target.span == span(1, 2)
    assert [parameter.span for parameter in result.parameters] == [
        span(3, 4),
        span(5, 6),
    ]


@pytest.mark.parametrize(
    ("source", "kind"),
    [
        ("Integrate(x + 1) dx", Integral),
        ("Sum(k + 1), k = 1..3", Summation),
        ("Integrate([x,x^2]) dx", Integral),
        ("Sum([k,k^2]), k = 1..3", Summation),
    ],
)
def test_grouped_legacy_hybrids_are_removed(
    source: str, kind: type[Integral] | type[Summation]
) -> None:
    with pytest.raises(InputError, match="hybrid form was removed"):
        parse_line(source)


@pytest.mark.parametrize("source", ["Integrate(x,x)", "Sum(x,k,1,3)"])
def test_composable_calls_remain_expression_forms(source: str) -> None:
    assert isinstance(expression(source), OperationExpr)


def test_structured_names_are_pure_reserved_vocabulary() -> None:
    assert STRUCTURED_NAMES == {
        "Vector",
        "Matrix",
        "Dot",
        "Transpose",
        "Det",
        "Trace",
        "Inverse",
        "Rank",
        "NullSpace",
        "ColumnSpace",
        "Eigenvalues",
        "Eigenvectors",
        "Adjugate",
        "Conjugate",
        "AsRow",
        "AsColumn",
        "Row",
        "Column",
        "LinSolve",
        "Total",
        "Trapz",
        "Quantity",
        "InUnit",
        "Mean",
        "Length",
        "Shape",
        "Map",
    }


def test_span_metadata_preserves_existing_ast_equality() -> None:
    assert expression("1") == Number("1", Position(1, 1))
