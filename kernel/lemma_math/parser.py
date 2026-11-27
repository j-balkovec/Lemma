"""A Pratt parser that builds Lemma syntax values, never SymPy expressions."""

from typing import cast

from .ast import (
    Binary,
    BinaryOperator,
    Bounds,
    Call,
    Derivative,
    Empty,
    Evaluate,
    Expr,
    FunctionDefinition,
    Group,
    Integral,
    Limit,
    Name,
    Negative,
    Number,
    Solve,
    Statement,
    Summation,
    Transform,
    TransformOperator,
    ValueDefinition,
)
from .errors import fail
from .lexer import KEYWORDS, Token, tokenize

_DELIMITERS = frozenset({"for", "from", "to"})


def parse_line(source: str, line: int = 1) -> Statement:
    """Parse one statement, raising InputError for internal diagnostic handling."""
    return _Parser(source, tokenize(source, line)).statement()


class _Parser:
    """Keep token cursor state local to a single Pratt/command parse."""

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

    def statement(self) -> Statement:
        if self._ended():
            return Empty()
        if self._at("integrate"):
            return self._integral()
        if self._at("solve"):
            return self._solve()
        if self._starts_derivative(self._index):
            return self._derivative()
        if self._at("lim"):
            return self._limit()
        if self._at("sum"):
            return self._summation()
        if self._peek().text in {"simplify", "expand", "factor", "approx"}:
            operation = Transform(
                cast(TransformOperator, self._take().text), self._expression()
            )
            self._finish()
            return operation
        left = self._expression()
        if self._at("="):
            self._take()
            right = self._expression()
            self._finish()
            return self._definition(left, right)
        self._finish()
        return Evaluate(left)

    def _definition(self, left: Expr, right: Expr) -> Statement:
        if isinstance(left, Name):
            return ValueDefinition(left, right)
        if isinstance(left, Call) and not left.primes:
            params = tuple(arg for arg in left.arguments if isinstance(arg, Name))
            if not params or len(params) != len(left.arguments):
                fail(
                    "Invalid function parameters.",
                    left.position,
                    "Use a function head such as f(x,y) with distinct parameter names.",
                )
            if len({param.name for param in params}) != len(params):
                fail(
                    "Repeated function parameter.",
                    left.position,
                    "Give every parameter a distinct name, such as f(x,y).",
                )
            return FunctionDefinition(Name(left.name, left.position), params, right)
        fail(
            "Invalid left side of definition.",
            left.position,
            "Use a = expr or f(x) = expr; for equations use solve lhs = rhs for x.",
        )

    def _integral(self) -> Integral:
        self._take()
        end = next(
            (
                index
                for index in range(self._index, self._stop)
                if self._tokens[index].text == "from"
            ),
            self._stop,
        )
        start = self._differential_start(end)
        if start is None or start == self._index:
            fail(
                "Missing integration differential.",
                self._tokens[end].position,
                "Write an expression followed by dx or d variable.",
            )
        variable_token = self._tokens[end - 1]
        variable = variable_token.text if end - start == 2 else variable_token.text[1:]
        expression = self._expression_until(start)
        self._index = end
        bounds = None
        if self._at("from"):
            self._take()
            lower = self._expression()
            self._expect("to", "Write both bounds: from a to b.")
            bounds = Bounds(lower, self._expression())
        self._finish()
        return Integral(expression, Name(variable, variable_token.position), bounds)

    def _expression_until(self, end: int) -> Expr:
        original_stop = self._stop
        self._stop = end
        expression = self._expression()
        self._finish()
        self._stop = original_stop
        return expression

    def _derivative(self) -> Derivative:
        self._take()
        self._reject_derivative_order()
        self._expect("/", "Write d/dx expr for a first derivative.")
        differential = self._take()
        if differential.text == "d":
            variable = self._name(
                "Write d/d velocity expr for a multi-letter variable."
            )
        elif (
            differential.kind == "name"
            and len(differential.text) == 2
            and differential.text.startswith("d")
            and differential.text[1].isalpha()
        ):
            variable = Name(differential.text[1:], differential.position)
        else:
            fail(
                "Invalid derivative variable.",
                differential.position,
                "Use a variable: d/dx expr, or d/d velocity expr for a multi-letter name.",
            )
        self._reject_derivative_order()
        expression = self._expression()
        self._finish()
        return Derivative(expression, variable)

    def _reject_derivative_order(self) -> None:
        if self._at("^"):
            fail(
                "Derivative order syntax is not specified.",
                self._peek().position,
                "Use d/dx expr for now; higher-order and mixed derivative syntax needs a spec decision.",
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

    def _limit(self) -> Limit:
        self._take()
        variable = self._name("Write lim x->a expr.")
        self._expect("->", "Write the approach as x->a.")
        negative = self._take() if self._at("-") else None
        point = self._prefix()
        if negative is not None:
            point = Negative(point, negative.position)
        grouped = isinstance(point, Group) or (
            isinstance(point, Negative) and isinstance(point.operand, Group)
        )
        if not grouped and self._peek().text in {"+", "-", "*", "/", "^"}:
            fail(
                "Ambiguous limit bound.",
                self._peek().position,
                "Put compound bounds in parentheses: lim x->(a+1) expr; one-sided syntax is not specified.",
            )
        if not self._ended() and not self._peek().space_before:
            fail(
                "The limit bound and body run together.",
                self._peek().position,
                "Separate the bound and body with a space: lim x->0 sin(x).",
            )
        expression = self._expression()
        self._finish()
        return Limit(expression, variable, point)

    def _summation(self) -> Summation:
        self._take()
        expression = self._expression()
        self._expect(
            ",", "Separate the summand and index with a comma: sum expr, k = a..b."
        )
        variable = self._name("Write an index name after the comma, such as k.")
        self._expect("=", "Write the index bounds as k = a..b.")
        lower = self._expression()
        self._expect("..", "Write inclusive bounds separated by .., such as 1..n.")
        bounds = Bounds(lower, self._expression())
        self._finish()
        return Summation(expression, variable, bounds)

    def _differential_start(self, end: int) -> int | None:
        last = self._tokens[end - 1]
        if last.kind != "name":
            return None
        if end - self._index >= 2 and self._tokens[end - 2].text == "d":
            return end - 2
        if (
            len(last.text) == 2
            and last.text[0] == "d"
            and last.text[1].isascii()
            and last.text[1].isalpha()
        ):
            return end - 1
        if last.text.startswith("d") and len(last.text) > 2:
            fail(
                "Ambiguous differential name.",
                last.position,
                f"Write d {last.text} for that name, or d {last.text[1:]} with a space.",
            )
        return None

    def _solve(self) -> Solve:
        keyword = self._take()
        left = self._expression()
        self._expect("=", "Write solve lhs = rhs for x.")
        right = self._expression()
        variable = None
        if self._at("for"):
            self._take()
            variable = self._name("Write a variable name after for, such as for x.")
        self._finish()
        return Solve(left, right, variable, keyword.position)

    def _name(self, suggestion: str) -> Name:
        token = self._peek()
        if self._ended() or token.kind != "name" or token.text in _DELIMITERS:
            fail("Expected a variable name.", token.position, suggestion)
        self._take()
        return Name(token.text, token.position)

    def _expression(self, minimum: int = 0) -> Expr:
        left = self._prefix()
        while not self._ended():
            token = self._peek()
            binding = _binding_power(token.text)
            if token.kind == "operator" and binding:
                if binding <= minimum:
                    break
                self._take()
                right = self._expression(binding - 1 if token.text == "^" else binding)
                left = Binary(
                    cast(BinaryOperator, token.text), left, right, token.position
                )
            elif self._starts_operand() and minimum < 20:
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
                left = Binary("*", left, self._expression(20), token.position)
            else:
                break
        return left

    def _starts_operand(self) -> bool:
        token = self._peek()
        return (
            token.kind == "number"
            or token.text == "("
            or (token.kind == "name" and token.text not in _DELIMITERS)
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
            case "number", _:
                return Number(token.text, token.position)
            case "operator", "-":
                return Negative(self._expression(30), token.position)
            case "operator", "(":
                operand = self._expression()
                self._expect(
                    ")",
                    f"Close the parentheses opened at column {token.position.column}.",
                )
                return Group(operand, token.position)
            case "name", name if name not in _DELIMITERS:
                if name in KEYWORDS:
                    fail(
                        "A command cannot be used as an expression.",
                        token.position,
                        "Write each command on its own line; use N(expr) within expressions.",
                    )
                if self._starts_derivative(self._index - 1):
                    fail(
                        "Nested derivative syntax is not specified.",
                        token.position,
                        "Use one d/dx command; higher-order and mixed derivatives need a spec decision.",
                    )
                return self._name_or_call(token)
        fail(
            "Expected an expression.",
            token.position,
            "Add an operand; unary + is unsupported, so write x^2 rather than x^+2.",
        )

    def _name_or_call(self, token: Token) -> Expr:
        primes = 0
        while self._at("'"):
            self._take()
            primes += 1
        if self._at("(") and not self._peek().space_before:
            opening = self._take()
            arguments: list[Expr] = []
            if not self._at(")"):
                arguments.append(self._expression())
                while self._at(","):
                    self._take()
                    arguments.append(self._expression())
            closing = self._expect(
                ")", f"Close the call opened at column {opening.position.column}."
            )
            return Call(
                token.text,
                tuple(arguments),
                primes,
                self._source[opening.start : closing.end],
                token.position,
            )
        if primes:
            fail(
                "A derivative needs arguments.",
                token.position,
                f"Write {token.text}'(x); derivative function values are not specified yet.",
            )
        return Name(token.text, token.position)


def _binding_power(operator: str) -> int:
    match operator:
        case "+" | "-":
            return 10
        case "*" | "/":
            return 20
        case "^":
            return 40
    return 0
