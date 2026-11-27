"""Hand-written Pratt parser for the Lemma Math v0 subset needed by spike S3.

Produces our own AST (not SymPy objects) so the CAS backend stays swappable (ADR 0003).

Precedence, loosest to tightest (specs/lemma-math.md, "Grammar sketch"):
    + -   <   * / implicit-mul   <   unary -   <   ^ (right assoc)   <   postfix '
"""

from __future__ import annotations

from dataclasses import dataclass

from .errors import LemmaError
from .lexer import Token, tokenize

# ---------------------------------------------------------------- AST


@dataclass(frozen=True, slots=True)
class Num:
    text: str
    pos: tuple[int, int]


@dataclass(frozen=True, slots=True)
class Name:
    name: str
    pos: tuple[int, int]


@dataclass(frozen=True, slots=True)
class Call:
    name: str
    primes: int  # f'(x) -> 1, f''(x) -> 2
    args: tuple[Expr, ...]
    pos: tuple[int, int]
    args_src: str  # source text of "(...)", for error suggestions


@dataclass(frozen=True, slots=True)
class BinOp:
    op: str  # + - * / ^
    left: Expr
    right: Expr
    pos: tuple[int, int]


@dataclass(frozen=True, slots=True)
class Neg:
    operand: Expr
    pos: tuple[int, int]


Expr = Num | Name | Call | BinOp | Neg


@dataclass(frozen=True, slots=True)
class Empty:
    pass


@dataclass(frozen=True, slots=True)
class Evaluate:
    expr: Expr


@dataclass(frozen=True, slots=True)
class ValueDef:
    name: str
    expr: Expr


@dataclass(frozen=True, slots=True)
class FuncDef:
    name: str
    params: tuple[str, ...]
    body: Expr


@dataclass(frozen=True, slots=True)
class Integrate:
    expr: Expr
    var: str


@dataclass(frozen=True, slots=True)
class Solve:
    lhs: Expr
    rhs: Expr
    var: str | None
    pos: tuple[int, int]


Statement = Empty | Evaluate | ValueDef | FuncDef | Integrate | Solve

# ---------------------------------------------------------------- parser

KEYWORDS = {"for", "from", "to"}  # never operands; they end an expression
BP_ADD = 10
BP_MUL = 20  # also implicit multiplication
BP_UNARY = 30
BP_POW = 40
INFIX_BP = {"+": BP_ADD, "-": BP_ADD, "*": BP_MUL, "/": BP_MUL, "^": BP_POW}


def parse_line(src: str, line: int = 1) -> Statement:
    tokens = tokenize(src, line)
    return _Parser(src, tokens).statement()


class _Parser:
    def __init__(self, src: str, tokens: list[Token]) -> None:
        self.src = src
        self.toks = tokens
        self.i = 0
        self.limit = len(tokens) - 1  # index of the token treated as end-of-input

    # -- token helpers

    def peek(self) -> Token:
        return self.toks[min(self.i, self.limit)]

    def at_end(self) -> bool:
        return self.i >= self.limit

    def advance(self) -> Token:
        tok = self.peek()
        self.i += 1
        return tok

    def is_op(self, text: str) -> bool:
        return not self.at_end() and self.peek().kind == "op" and self.peek().text == text

    def is_word(self, text: str) -> bool:
        return not self.at_end() and self.peek().kind == "ident" and self.peek().text == text

    def expect_op(self, text: str, what: str) -> Token:
        if not self.is_op(text):
            self.fail(f"expected {what}")
        return self.advance()

    def fail(self, message: str, tok: Token | None = None) -> None:
        tok = tok or self.peek()
        got = "end of line" if self.at_end() and tok is self.peek() else repr(tok.text)
        raise LemmaError(f"{message}, got {got}", tok.line, tok.col)

    @staticmethod
    def pos(tok: Token) -> tuple[int, int]:
        return (tok.line, tok.col)

    # -- statements

    def statement(self) -> Statement:
        if self.at_end():
            return Empty()
        if self.is_word("integrate"):
            return self.integrate()
        if self.is_word("solve"):
            return self.solve()

        first = self.peek()
        expr = self.expression(0)
        if self.is_op("="):
            eq = self.advance()
            rhs = self.expression(0)
            self.expect_eol()
            return self.definition(expr, rhs, first, eq)
        self.expect_eol()
        return Evaluate(expr)

    def expect_eol(self) -> None:
        if not self.at_end():
            self.fail("expected an operator or end of line")

    def definition(self, lhs: Expr, rhs: Expr, first: Token, eq: Token) -> Statement:
        if isinstance(lhs, Name):
            return ValueDef(lhs.name, rhs)
        if isinstance(lhs, Call) and lhs.primes == 0 and all(isinstance(a, Name) for a in lhs.args):
            params = tuple(a.name for a in lhs.args)  # type: ignore[union-attr]
            if len(set(params)) != len(params):
                raise LemmaError("function parameters must be distinct", *lhs.pos)
            return FuncDef(lhs.name, params, rhs)
        raise LemmaError(
            "left side of '=' must be a name (a = ...) or a function head (f(x) = ...); "
            "to solve an equation write 'solve ... = ... for x'",
            first.line,
            first.col,
        )

    def integrate(self) -> Statement:
        self.advance()  # 'integrate'
        # The differential is the trailing 'dx' (or 'd x'). Find it, then parse the
        # expression only up to it, so the Pratt loop never sees 'dx' as a factor.
        end = len(self.toks) - 1
        for k in range(self.i, end):
            if self.toks[k].kind == "ident" and self.toks[k].text == "from":
                raise LemmaError(
                    "definite integrals ('from ... to ...') are not in the S3 spike subset",
                    self.toks[k].line,
                    self.toks[k].col,
                )
        last = self.toks[end - 1] if end - 1 >= self.i else None
        before = self.toks[end - 2] if end - 2 >= self.i else None
        var, diff_start = None, None
        if before is not None and before.kind == "ident" and before.text == "d" and last.kind == "ident":
            var, diff_start = last.text, end - 2
        elif last is not None and last.kind == "ident" and len(last.text) > 1 and last.text[0] == "d":
            var, diff_start = last.text[1:], end - 1
        if var is None or diff_start == self.i:
            self.i = end
            self.fail("expected an expression followed by a differential like 'dx'")
        self.limit = diff_start
        expr = self.expression(0)
        self.expect_eol()
        return Integrate(expr, var)

    def solve(self) -> Statement:
        kw = self.advance()  # 'solve'
        lhs = self.expression(0)
        if not self.is_op("="):
            self.fail("expected '=' in the equation to solve")
        self.advance()
        rhs = self.expression(0)
        var = None
        if self.is_word("for"):
            self.advance()
            tok = self.peek()
            if self.at_end() or tok.kind != "ident" or tok.text in KEYWORDS:
                self.fail("expected a variable name after 'for'")
            var = self.advance().text
        self.expect_eol()
        return Solve(lhs, rhs, var, self.pos(kw))

    # -- expressions (Pratt)

    def starts_operand(self) -> bool:
        if self.at_end():
            return False
        t = self.peek()
        return t.kind == "num" or (t.kind == "ident" and t.text not in KEYWORDS) or (t.kind == "op" and t.text == "(")

    def expression(self, min_bp: int) -> Expr:
        left = self.prefix()
        while True:
            tok = self.peek()
            if not self.at_end() and tok.kind == "op" and tok.text in INFIX_BP:
                bp = INFIX_BP[tok.text]
                if bp <= min_bp:
                    break
                self.advance()
                # '^' is right associative: parse the right side at a lower bp.
                right = self.expression(bp - 1 if tok.text == "^" else bp)
                left = BinOp(tok.text, left, right, self.pos(tok))
            elif self.starts_operand():
                if BP_MUL <= min_bp:
                    break
                right = self.expression(BP_MUL)
                left = BinOp("*", left, right, self.pos(tok))
            else:
                break
        return left

    def prefix(self) -> Expr:
        if self.at_end():
            self.fail("expected an expression")
        tok = self.advance()
        if tok.kind == "num":
            return Num(tok.text, self.pos(tok))
        if tok.kind == "op" and tok.text == "-":
            return Neg(self.expression(BP_UNARY), self.pos(tok))
        if tok.kind == "op" and tok.text == "(":
            inner = self.expression(0)
            if not self.is_op(")"):
                self.fail(f"expected ')' to close '(' from column {tok.col}")
            self.advance()
            return inner
        if tok.kind == "ident" and tok.text not in KEYWORDS:
            return self.name_or_call(tok)
        self.i -= 1
        self.fail("expected an expression")
        raise AssertionError  # unreachable

    def name_or_call(self, tok: Token) -> Expr:
        primes = 0
        while self.is_op("'"):
            self.advance()
            primes += 1
        # A call needs '(' directly after the name (or its primes): f(x), f'(x).
        # 'a (x+1)' with a space is implicit multiplication.
        if self.is_op("(") and not self.peek().space_before:
            open_tok = self.advance()
            args: list[Expr] = []
            if not self.is_op(")"):
                args.append(self.expression(0))
                while self.is_op(","):
                    self.advance()
                    args.append(self.expression(0))
            if not self.is_op(")"):
                self.fail(f"expected ')' to close '(' from column {open_tok.col}")
            close = self.advance()
            args_src = self.src[open_tok.col - 1 : close.end_col - 1]
            return Call(tok.text, primes, tuple(args), self.pos(tok), args_src)
        if primes:
            self.fail("expected '(' after derivative, as in f'(x)")
        return Name(tok.text, self.pos(tok))
