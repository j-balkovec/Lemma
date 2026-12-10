"""Tokenize one input line while preserving original source coordinates."""

import re
from dataclasses import dataclass
from typing import Literal

from .ast import Position
from .errors import fail

_NUMBER = re.compile(
    r"(?:[0-9]+(?:\.(?![.+*/^-])[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?"
)
_NAME = re.compile(r"[A-Za-z_][A-Za-z_0-9₀-₉]*")
# Subscript digits are pasted spellings of ASCII digits: C₁ is the name C1.
_SUBSCRIPTS = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")
_OPERATORS = (
    "->",
    "==",
    "!=",
    "<=",
    ">=",
    "<",
    ">",
    "..",
    ".+",
    ".-",
    ".*",
    "./",
    ".^",
    "+",
    "-",
    "*",
    "/",
    "^",
    "@",
    "(",
    ")",
    "[",
    "]",
    ",",
    "=",
    "'",
    ":",
)
KEYWORDS = frozenset(
    {
        "for",
        "from",
        "to",
        "Integrate",
        "Solve",
        "DSolve",
        "Sum",
        "Simplify",
        "Expand",
        "Factor",
        "Approx",
        "Diff",
        "Gradient",
        "Hessian",
        "Jacobian",
        "Limit",
        "RootBracket",
        "At",
        "true",
        "false",
        "not",
        "and",
        "or",
        "Piecewise",
        "Assuming",
    }
)


@dataclass(frozen=True, slots=True)
class Token:
    """An ASCII token with offsets into the unchanged original source."""

    kind: Literal["number", "name", "operator", "end"]
    text: str
    position: Position
    start: int
    end: int
    space_before: bool = False


def tokenize(source: str, line: int = 1) -> tuple[Token, ...]:
    """Lex a line; pasted aliases keep their original code-point positions."""
    if line < 1:
        fail(
            "Invalid source line.",
            Position(1, 1),
            "Use a one-based line number, starting at 1.",
        )
    for index, character in enumerate(source):
        if character in "\r\n":
            fail(
                "Expected a single input line.",
                Position(line, index + 1),
                "Pass one line to eval_line; use Session.run for a complete document.",
            )
    tokens: list[Token] = []
    offset = 0
    spaced = False
    while offset < len(source):
        character = source[offset]
        if character in " \t":
            spaced = True
            offset += 1
            continue
        if character == "#":
            break
        token = _token(source, offset, line, spaced)
        tokens.append(token)
        offset = token.end
        spaced = False
    end = len(source.split("#", 1)[0].rstrip(" \t"))
    tokens.append(Token("end", "", Position(line, end + 1), end, end, spaced))
    return tuple(tokens)


def _token(source: str, offset: int, line: int, spaced: bool) -> Token:
    position = Position(line, offset + 1)
    for pattern, kind in ((_NUMBER, "number"), (_NAME, "name")):
        match = pattern.match(source, offset)
        if match is not None:
            return Token(
                "number" if kind == "number" else "name",
                match.group().translate(_SUBSCRIPTS),
                position,
                offset,
                match.end(),
                spaced,
            )
    if source.startswith("**", offset):
        fail(
            "'**' is not an operator.",
            position,
            "Use ^ for powers, such as x^2.",
        )
    alias = _pasted_alias(source[offset])
    if alias is not None:
        return Token("name", alias, position, offset, offset + 1, spaced)
    for operator in _OPERATORS:
        if source.startswith(operator, offset):
            return Token(
                "operator", operator, position, offset, offset + len(operator), spaced
            )
    suggestion = (
        "Use ASCII names, numbers, and operators such as x, pi, Sqrt(x), and *."
    )
    if source[offset] == "\\":
        suggestion = _latex_suggestion(source[offset:])
    fail(f"Unexpected character {source[offset]!r}.", position, suggestion)


def _pasted_alias(character: str) -> str | None:
    match character:
        case "π":
            return "pi"
        case "θ":
            return "theta"
        case "∞":
            return "infinity"
        case "√":
            return "Sqrt"
    return None


def _latex_suggestion(source: str) -> str:
    command = re.match(r"\\[A-Za-z]+", source)
    name = command.group() if command else ""
    match name:
        case r"\int":
            return "Use Integrate expr dx."
        case r"\frac":
            return "Use (a)/(b); LaTeX input aliases are planned for M1."
        case r"\sum":
            return "Use Sum expr, k = a..b."
        case r"\lim":
            return "Use Limit x->a expr."
        case r"\sqrt":
            return "Use Sqrt(expr)."
    return "Use ASCII Lemma syntax; LaTeX input aliases are planned for M1."
