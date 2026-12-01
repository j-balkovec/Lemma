"""Pratt expression parser and shared token cursor for statement parsing."""

from typing import Literal, cast

from .ast import (
    Binary,
    BinaryOperator,
    Binding,
    BooleanLiteral,
    Call,
    Comparison,
    ComparisonOperator,
    Expr,
    FunctionReference,
    Group,
    Index,
    ListLiteral,
    Logical,
    LogicalNot,
    Name,
    Negative,
    Number,
    Position,
    Span,
    Substitute,
)
from .errors import fail
from .forms import lower_call
from .lexer import KEYWORDS, Token
from .vocabulary import COMMAND_SPELLINGS, DECLARATION_WORDS, LOOKALIKES

_DELIMITERS = frozenset({"for", "from", "to"})


class PrattParser:
    """Parse expressions against a local token cursor, extended by statement grammar."""

    def __init__(self, source: str, tokens: tuple[Token, ...]) -> None:
        self._source = source
        self._tokens = tokens
        self._index = 0
        self._stop = len(tokens) - 1

    def _peek(self) -> Token:
        return self._tokens[min(self._index, self._stop)]

    def _ended(self) -> bool:
        return self._index >= self._stop

    def _at(self, text: str) -> bool:
        return not self._ended() and self._peek().text == text

    def _take(self) -> Token:
        token = self._peek()
        self._index += 1
        return token

    def _span(self, start: Position, end: Token | None = None) -> Span:
        last = self._tokens[self._index - 1] if end is None else end
        return Span(start, Position(last.position.line, last.end + 1))

    def _expect(self, text: str, suggestion: str) -> Token:
        if not self._at(text):
            fail(f"Expected {text!r}.", self._peek().position, suggestion)
        return self._take()

    def _finish(self) -> None:
        if not self._ended():
            fail(
                "Unexpected input after expression.",
                self._peek().position,
                "Write one statement per line; check parentheses and operators.",
            )

    def _starts_derivative(self, index: int) -> bool:
        if self._tokens[index].text != "d" or index + 2 >= len(self._tokens):
            return False
        slash = index + 1
        if self._tokens[slash].text == "^":
            depth = 0
            for slash in range(index + 2, self._stop):
                text = self._tokens[slash].text
                if text == "(":
                    depth += 1
                elif text == ")":
                    depth -= 1
                elif depth == 0 and text in {"+", "-", "*", "=", ","}:
                    return False
                elif depth == 0 and text == "/":
                    break
            else:
                return False
        if self._tokens[slash].text != "/" or slash + 1 >= self._stop:
            return False
        denominator = self._tokens[slash + 1]
        return denominator.kind == "name" and denominator.text.startswith("d")

    def _name(self, suggestion: str) -> Name:
        token = self._peek()
        if self._ended() or token.kind != "name" or token.text in _DELIMITERS:
            fail("Expected a variable name.", token.position, suggestion)
        _reject_reserved(token)
        if token.text in DECLARATION_WORDS and not self._call_ahead(self._index + 1):
            fail(
                f"'{token.text}' is a declaration word.",
                token.position,
                f"Write {token.text}(x) as a declaration, or choose another variable name.",
            )
        self._take()
        return Name(token.text, token.position, self._span(token.position))

    def _expression(self, minimum: int = 0) -> Expr:
        left = self._prefix()
        while not self._ended():
            token = self._peek()
            binding = _binding_power(token.text)
            if token.text == "[":
                if minimum >= 50:
                    break
                left = self._index_expression(left)
            elif binding and (token.kind == "operator" or token.text in {"and", "or"}):
                if binding <= minimum:
                    break
                if binding == 5 and isinstance(left, Comparison):
                    fail(
                        "Chained comparisons are not supported.",
                        token.position,
                        "Combine comparisons with and, such as 0<x and x<1.",
                        span=Span(
                            token.position, Position(token.position.line, token.end + 1)
                        ),
                    )
                self._take()
                right = self._expression(
                    binding - 1 if token.text in {"^", ".^"} else binding
                )
                span = self._span(left.span.start if left.span else left.position)
                if binding == 5:
                    left = Comparison(
                        cast(ComparisonOperator, token.text),
                        left,
                        right,
                        token.position,
                        span,
                    )
                elif token.text in {"and", "or"}:
                    left = Logical(
                        cast(Literal["and", "or"], token.text),
                        left,
                        right,
                        token.position,
                        span,
                    )
                else:
                    left = Binary(
                        cast(BinaryOperator, token.text),
                        left,
                        right,
                        token.position,
                        span,
                    )
            elif self._starts_operand() and minimum < 20 and not _literal_list(left):
                if isinstance(left, Name) and left.name in COMMAND_SPELLINGS:
                    command = COMMAND_SPELLINGS[left.name]
                    fail(
                        f"'{left.name}' is not a command.",
                        left.position,
                        f"Did you mean {command}? Built-in commands are capitalized; use * for a product with a variable named {left.name}.",
                        span=left.span,
                    )
                if (
                    token.kind == "number"
                    and self._tokens[self._index - 1].kind == "number"
                ):
                    fail(
                        "Adjacent numbers are ambiguous.",
                        token.position,
                        "Check the decimal spelling, or separate numeric factors with an explicit *.",
                    )
                if (
                    isinstance(left, Binary)
                    and left.operator == "/"
                    and not isinstance(left.right, Group)
                ):
                    fail(
                        "Ambiguous multiplication after division.",
                        token.position,
                        "Use parentheses or an explicit *: (1/2)*x or 1/(2*x).",
                    )
                right = self._expression(20)
                if _literal_list(right):
                    fail(
                        "List literals are not implicit multiplication operands.",
                        token.position,
                        "Use an explicit operator and convert scalar lists with Vector(...) or Matrix(...).",
                        span=right.span,
                    )
                left = Binary(
                    "*",
                    left,
                    right,
                    token.position,
                    self._span(left.span.start if left.span else left.position),
                )
            else:
                break
        return left

    def _starts_operand(self) -> bool:
        token = self._peek()
        return (
            token.kind == "number"
            or token.text == "("
            or (
                token.kind == "name"
                and token.text not in _DELIMITERS | {"not", "and", "or"}
            )
        )

    def _prefix(self) -> Expr:
        token = self._peek()
        if self._ended():
            fail(
                "Expected an expression.",
                token.position,
                "Add the missing operand, for example x^2.",
            )
        self._take()
        match token.kind, token.text:
            case "name", "true" | "false":
                return BooleanLiteral(
                    token.text == "true", token.position, self._span(token.position)
                )
            case "name", "not":
                operand = self._expression(3)
                return LogicalNot(operand, token.position, self._span(token.position))
            case "number", _:
                return Number(token.text, token.position, self._span(token.position))
            case "operator", "-":
                operand = self._expression(30)
                return Negative(operand, token.position, self._span(token.position))
            case "operator", "(":
                operand = self._expression()
                self._expect(
                    ")",
                    f"Close the parentheses opened at column {token.position.column}.",
                )
                return Group(operand, token.position, self._span(token.position))
            case "operator", "[":
                return self._list_literal(token)
            case "name", name if name not in _DELIMITERS:
                if name in KEYWORDS and not self._call_ahead():
                    fail(
                        "A command cannot be used as an expression.",
                        token.position,
                        "Write each command on its own line, or use forms such as Diff(expr,x) and Approx(expr).",
                    )
                if self._starts_derivative(self._index - 1):
                    fail(
                        "Nested derivative syntax is not specified.",
                        token.position,
                        "Use one d/dx command, or Diff(expr, x, 2) and Diff(expr, x, y) for higher-order and mixed derivatives.",
                    )
                return self._name_or_call(token)
        fail(
            "Expected an expression.",
            token.position,
            "Add an operand; unary + is unsupported, so write x^2 rather than x^+2.",
        )

    def _name_or_call(self, token: Token) -> Expr:
        _reject_reserved(token)
        if token.text in DECLARATION_WORDS and not self._call_ahead():
            fail(
                f"'{token.text}' is a declaration word.",
                token.position,
                f"Write {token.text}(x) inside Assuming(...) or a variable list; choose another name for a variable.",
                span=self._span(token.position, token),
            )
        primes = 0
        while self._at("'"):
            self._take()
            primes += 1
        if self._at("(") and not self._peek().space_before:
            opening = self._take()
            if token.text == "At":
                if primes:
                    fail(
                        "Substitution cannot be differentiated with primes.",
                        token.position,
                        "Use Diff(At(expr,x=value),x) around the completed expression.",
                    )
                return self._substitution(token, opening)
            arguments: list[Expr] = []
            if not self._at(")"):
                arguments.append(self._call_argument())
                while self._at(","):
                    self._take()
                    arguments.append(self._call_argument())
            closing = self._expect(
                ")", f"Close the call opened at column {opening.position.column}."
            )
            return lower_call(
                Call(
                    token.text,
                    tuple(arguments),
                    primes,
                    self._source[opening.start : closing.end],
                    token.position,
                    self._span(token.position),
                )
            )
        if primes:
            return FunctionReference(
                token.text, primes, token.position, self._span(token.position)
            )
        return Name(token.text, token.position, self._span(token.position))

    def _call_argument(self) -> Expr:
        argument = self._expression()
        if self._at("="):
            fail(
                "Inside a call, an equation is written with ==.",
                self._peek().position,
                "Write lhs == rhs, as in Solve(x^2 == 4, x); = only binds names in definitions and At.",
            )
        return argument

    def _list_literal(self, opening: Token) -> ListLiteral:
        elements: list[Expr] = []
        while not self._at("]"):
            elements.append(self._expression())
            if not self._at(","):
                break
            self._take()
        self._expect("]", f"Close the list opened at column {opening.position.column}.")
        return ListLiteral(
            tuple(elements), opening.position, self._span(opening.position)
        )

    def _index_expression(self, base: Expr) -> Index:
        opening = self._take()
        self._reject_index_ranges()
        indices: list[Expr] = []
        if not self._at("]"):
            indices.append(self._expression())
            while self._at(","):
                self._take()
                indices.append(self._expression())
        self._expect(
            "]", f"Close the index opened at column {opening.position.column}."
        )
        return Index(
            base,
            tuple(indices),
            opening.position,
            self._span(base.span.start if base.span else base.position),
        )

    def _reject_index_ranges(self) -> None:
        depth = 1
        for index in range(self._index, self._stop):
            token = self._tokens[index]
            if token.text == "[":
                depth += 1
            elif token.text == "]":
                depth -= 1
                if depth == 0:
                    return
            elif token.text in {":", ".."}:
                fail(
                    "Index ranges are not supported in v0.3.",
                    token.position,
                    "Use individual 1-based indices, Row(A,i), or Column(A,j).",
                    span=self._span(token.position, token),
                )

    def _call_ahead(self, index: int | None = None) -> bool:
        index = self._index if index is None else index
        while index < self._stop and self._tokens[index].text == "'":
            index += 1
        token = self._tokens[min(index, self._stop)]
        return token.text == "(" and not token.space_before

    def _substitution(self, token: Token, opening: Token) -> Substitute:
        expression = self._expression()
        self._expect(",", "Add at least one binding: At(expr,x=value).")
        bindings: list[Binding] = []
        sources: list[Expr] = []
        targets: set[str] = set()
        while True:
            following = self._tokens[min(self._index + 1, self._stop)]
            if not (self._peek().kind == "name" and following.text == "="):
                source = self._expression()
                if self._at("="):
                    fail(
                        "Expected a variable name.",
                        source.position,
                        "Write a target name in each binding: At(expr,x=value).",
                    )
                sources.append(source)
                if not self._at(","):
                    break
                self._take()
                continue
            target = self._name(
                "Write a target name in each binding: At(expr,x=value)."
            )
            if target.name in targets:
                fail(
                    "Repeated substitution target.",
                    target.position,
                    "Use distinct target names; replacements are simultaneous.",
                )
            targets.add(target.name)
            self._expect("=", "Write each binding with =, such as x=2.")
            bindings.append(Binding(target, self._expression()))
            if not self._at(","):
                break
            self._take()
        self._expect(
            ")", f"Close the substitution opened at column {opening.position.column}."
        )
        return Substitute(
            expression,
            tuple(bindings),
            token.position,
            self._span(token.position),
            tuple(sources),
        )


def _binding_power(operator: str) -> int:
    match operator:
        case "or":
            return 1
        case "and":
            return 2
        case "==" | "!=" | "<" | "<=" | ">" | ">=":
            return 5
        case "+" | "-" | ".+" | ".-":
            return 10
        case "*" | "/" | "@" | ".*" | "./":
            return 20
        case "^" | ".^":
            return 40
    return 0


def _literal_list(expression: Expr) -> bool:
    while isinstance(expression, Group):
        expression = expression.operand
    return isinstance(expression, ListLiteral)


def _reject_reserved(token: Token) -> None:
    """Report reserved words and lookalikes instead of reading them as names."""
    span = Span(token.position, Position(token.position.line, token.end + 1))
    if token.text == "where":
        fail(
            "'where' is not input syntax.",
            token.position,
            "Results print where; to state a condition use Assuming(expr, positive(x)) or Piecewise(value, condition, fallback).",
            span=span,
        )
    if token.text in LOOKALIKES:
        fail(
            f"'{token.text}' is not a Lemma name.",
            token.position,
            f"Did you mean {LOOKALIKES[token.text]}?",
            span=span,
        )
