"""Tokenizer for one line of Lemma Math. Positions are 1-based (line, column)."""

from __future__ import annotations

from dataclasses import dataclass

from .errors import LemmaError

# Unicode input aliases (spec: "Unicode accepted as input").
UNICODE_IDENTS = {"π": "pi", "∞": "inf", "θ": "theta", "√": "sqrt"}

# Longest first so "->" and ".." win over "-" and ".".
OPERATORS = ("->", "..", "+", "-", "*", "/", "^", "(", ")", ",", "=", "'", "≈")


@dataclass(frozen=True, slots=True)
class Token:
    kind: str  # "num" | "ident" | "op" | "eof"
    text: str
    line: int
    col: int
    space_before: bool  # whitespace directly before this token (call vs. implicit mul)
    end_col: int  # column just past the token


def tokenize(src: str, line: int = 1) -> list[Token]:
    tokens: list[Token] = []
    i, n = 0, len(src)
    space = False

    def add(kind: str, text: str, start: int, end: int) -> None:
        nonlocal space
        tokens.append(Token(kind, text, line, start + 1, space, end + 1))
        space = False

    while i < n:
        ch = src[i]
        if ch.isspace():
            space = True
            i += 1
        elif ch == "#":
            break  # comment to end of line
        elif ch.isdigit() or (ch == "." and i + 1 < n and src[i + 1].isdigit()):
            j = i
            while j < n and src[j].isdigit():
                j += 1
            if j < n and src[j] == "." and not src.startswith("..", j):
                j += 1
                while j < n and src[j].isdigit():
                    j += 1
            # exponent only when digits follow, so "2e" stays 2*e
            if j < n and src[j] in "eE":
                k = j + 1
                if k < n and src[k] in "+-":
                    k += 1
                if k < n and src[k].isdigit():
                    while k < n and src[k].isdigit():
                        k += 1
                    j = k
            add("num", src[i:j], i, j)
            i = j
        elif ch in UNICODE_IDENTS:
            add("ident", UNICODE_IDENTS[ch], i, i + 1)
            i += 1
        elif ch.isalpha() or ch == "_":
            j = i + 1
            while j < n and (src[j].isalnum() or src[j] == "_"):
                j += 1
            add("ident", src[i:j], i, j)
            i = j
        else:
            for op in OPERATORS:
                if src.startswith(op, i):
                    add("op", op, i, i + len(op))
                    i += len(op)
                    break
            else:
                raise LemmaError(f"unexpected character {ch!r}", line, i + 1)
    eof = _eof_col(src)
    tokens.append(Token("eof", "", line, eof, space, eof))
    return tokens


def _eof_col(src: str) -> int:
    """Column just past the last non-comment, non-space character."""
    code = src.split("#", 1)[0].rstrip()
    return len(code) + 1
