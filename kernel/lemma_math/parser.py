"""Parse Lemma statements and commands over the shared Pratt expression grammar."""

from typing import NoReturn, cast

from .ast import (
    AssumptionProperty,
    Bounds,
    Call,
    Comparison,
    Derivative,
    DSolve,
    Empty,
    Evaluate,
    Expr,
    FunctionDefinition,
    Group,
    Integral,
    Limit,
    Name,
    Negative,
    OperationExpr,
    Position,
    Solve,
    SolveVariable,
    Statement,
    Summation,
    Transform,
    TransformOperator,
    ValueDefinition,
)
from .errors import fail
from .lexer import tokenize
from .pratt import PrattParser


def parse_line(source: str, line: int = 1) -> Statement:
    """Parse one statement, raising InputError for internal diagnostic handling."""
    return _Parser(source, tokenize(source, line)).statement()


class _Parser(PrattParser):
    """Parse definitions and commands using the expression parser's local cursor."""

    def statement(self) -> Statement:
        if self._ended():
            return Empty()
        if self._grouped_legacy_command():
            integral = self._at("Integrate")
            fail(
                "This hybrid form was removed in v0.12.",
                self._peek().position,
                "Write Integrate(f, x) or Integrate f dx."
                if integral
                else "Write Sum(f, k, 1, 3) or Sum f, k = 1..3.",
            )
        if self._call_ahead(self._index + 1) and self._peek().text in {
            "Integrate",
            "Limit",
            "Sum",
            "Simplify",
            "Expand",
            "Factor",
            "Approx",
        }:
            expression = self._expression()
            self._finish()
            return Evaluate(expression)
        if self._at("Integrate"):
            return self._integral()
        if self._at("Solve") and not self._call_ahead(self._index + 1):
            return self._solve()
        if self._at("DSolve") and not self._call_ahead(self._index + 1):
            return self._dsolve()
        if self._starts_derivative(self._index):
            return self._derivative()
        if self._at("Limit"):
            return self._limit()
        if self._at("Sum"):
            return self._summation()
        if self._peek().text in {"Simplify", "Expand", "Factor", "Approx"}:
            operation = Transform(
                cast(TransformOperator, self._take().text.lower()), self._expression()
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

    def _grouped_legacy_command(self) -> bool:
        if self._peek().text not in {"Integrate", "Sum"} or not self._call_ahead(
            self._index + 1
        ):
            return False
        depth = 0
        brackets = 0
        for index in range(self._index + 1, self._stop):
            token = self._tokens[index]
            if token.text == "[":
                brackets += 1
            elif token.text == "]":
                brackets -= 1
            elif token.text == "(":
                depth += 1
            elif token.text == ")":
                depth -= 1
                if depth == 0:
                    return index + 1 < self._stop
            elif token.text == "," and depth == 1 and brackets == 0:
                return False
        return False

    def _definition(self, left: Expr, right: Expr) -> Statement:
        if isinstance(left, Name):
            return ValueDefinition(left, right)
        if isinstance(left, Call) and not left.primes:
            params = tuple(arg for arg in left.arguments if isinstance(arg, Name))
            if not params or len(params) != len(left.arguments):
                _equation(left)
            if len({param.name for param in params}) != len(params):
                fail(
                    "Repeated function parameter.",
                    left.position,
                    "Give every parameter a distinct name, such as f(x,y).",
                )
            target = Name(
                left.name,
                left.position,
                self._span(left.position, self._tokens[0]),
            )
            return FunctionDefinition(target, params, right)
        _equation(left)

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
        column = variable_token.position.column + (end - start == 1)
        variable_span = self._span(
            Position(variable_token.position.line, column), variable_token
        )
        return Integral(
            expression, Name(variable, variable_token.position, variable_span), bounds
        )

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
            variable = Name(
                differential.text[1:],
                differential.position,
                self._span(
                    Position(
                        differential.position.line, differential.position.column + 1
                    ),
                    differential,
                ),
            )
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
                "Use d/dx expr for a first derivative, or Diff(expr, x, 2) and Diff(expr, x, y) for higher-order and mixed derivatives.",
            )

    def _limit(self) -> Limit:
        self._take()
        variable = self._name("Write Limit x->a expr.")
        self._expect("->", "Write the approach as x->a.")
        negative = self._take() if self._at("-") else None
        point = self._prefix()
        if negative is not None:
            point = Negative(point, negative.position, self._span(negative.position))
        grouped = isinstance(point, Group) or (
            isinstance(point, Negative) and isinstance(point.operand, Group)
        )
        if not grouped and self._peek().text in {
            "+",
            "-",
            "*",
            "/",
            "^",
            "@",
            ".+",
            ".-",
            ".*",
            "./",
            ".^",
        }:
            fail(
                "Ambiguous limit bound.",
                self._peek().position,
                "Put compound bounds in parentheses: Limit x->(a+1) expr; one-sided syntax is not specified.",
            )
        if not self._ended() and not self._peek().space_before:
            fail(
                "The limit bound and body run together.",
                self._peek().position,
                "Separate the bound and body with a space: Limit x->0 Sin(x).",
            )
        expression = self._expression()
        self._finish()
        return Limit(expression, variable, point)

    def _summation(self) -> Summation:
        self._take()
        expression = self._expression()
        self._expect(
            ",", "Separate the summand and index with a comma: Sum expr, k = a..b."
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

    def _solve(self) -> Evaluate:
        """Desugar Solve eq, ... for v into exactly one Solve(...) operation."""
        keyword = self._take()
        equations: list[tuple[Expr, Expr]] = []
        while True:
            equations.append(self._equation_sides("Write Solve lhs = rhs for x."))
            if not self._at(","):
                break
            self._take()
        variables: list[SolveVariable] = []
        if self._at("for"):
            self._take()
            if self._at("["):
                opening = self._take()
                variables.append(self._solve_variable())
                while self._at(","):
                    self._take()
                    variables.append(self._solve_variable())
                self._expect(
                    "]",
                    f"Close the variable list opened at column {opening.position.column}.",
                )
            else:
                variables.append(self._solve_variable())
                if self._at(","):
                    fail(
                        "Several variables are written as a list.",
                        self._peek().position,
                        "Write for [x, y].",
                    )
        self._finish()
        operation = Solve(tuple(equations), tuple(variables), keyword.position)
        return Evaluate(
            OperationExpr(operation, keyword.position, self._span(keyword.position))
        )

    def _equation_sides(self, suggestion: str) -> tuple[Expr, Expr]:
        """Read one sugar equation written with = or, equivalently, ==."""
        left = self._expression()
        if isinstance(left, Comparison) and not self._at("="):
            if left.operator != "==":
                fail(
                    "An equation needs = or ==.",
                    left.position,
                    "Solve equations, not inequalities: write lhs = rhs or lhs == rhs.",
                )
            return left.left, left.right
        self._expect("=", suggestion)
        return left, self._expression()

    def _solve_variable(self) -> SolveVariable:
        suggestion = "Write a variable such as x, or a declaration such as real(x)."
        token = self._peek()
        if token.text in {"real", "positive", "negative", "integer"} and (
            self._call_ahead(self._index + 1)
        ):
            self._take()
            self._take()
            name = self._name(suggestion)
            self._expect(")", "Close the declaration, as in real(x).")
            return SolveVariable(name, cast(AssumptionProperty, token.text))
        return SolveVariable(self._name(suggestion))

    def _dsolve(self) -> Evaluate:
        keyword = self._take()
        equations: list[tuple[Expr, Expr]] = []
        while True:
            equations.append(
                self._equation_sides(
                    "Write DSolve y' = k*y, y(0) = 1 for y(t) with = in each equation."
                )
            )
            if not self._at(","):
                break
            self._take()
        self._expect("for", "Name the unknown function: ... for y(t).")
        function = self._name("Name the unknown function: ... for y(t).")
        self._expect("(", "Write the unknown with its variable: for y(t).")
        variable = self._name("Write the unknown with its variable: for y(t).")
        self._expect(")", "Close the variable: for y(t).")
        self._finish()
        operation = DSolve(tuple(equations), function, variable, keyword.position)
        return Evaluate(
            OperationExpr(operation, keyword.position, self._span(keyword.position))
        )


def _equation(left: Expr) -> NoReturn:
    fail(
        "This is an equation, not a definition.",
        left.position,
        "Use == to compare, such as Det(A) == 0, or Solve lhs = rhs for x to solve; = only defines a name a = ... or a function f(x) = ....",
    )
