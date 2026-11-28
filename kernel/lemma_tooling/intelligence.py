"""Lightweight cursor context shared by notebook completion and inspection."""

import re

from .catalog import HelpEntry


def word_at(code: str, cursor: int) -> tuple[str, int, int]:
    """Return an ASCII identifier around a Jupyter code-point cursor."""
    cursor = max(0, min(cursor, len(code)))
    left = re.search(r"[A-Za-z_][A-Za-z_0-9]*$", code[:cursor])
    right = re.match(r"[A-Za-z_0-9]*", code[cursor:])
    start = left.start() if left else cursor
    end = cursor + (right.end() if right else 0)
    return code[start:end], start, end


def declaration_context(code: str, cursor: int) -> bool:
    """Detect declaration arguments of an open assuming call without evaluating it."""
    source = "\n".join(line.split("#", 1)[0] for line in code[:cursor].split("\n"))
    stack: list[tuple[str, int]] = []
    previous = ""
    previous_end = -1
    for token in re.finditer(r"[A-Za-z_][A-Za-z_0-9]*|[(),\[\]]", source):
        text = token.group()
        if text in {"(", "["}:
            stack.append(
                (previous if text == "(" and previous_end == token.start() else "", 0)
            )
        elif text in {")", "]"}:
            if stack:
                stack.pop()
        elif text == ",":
            if stack:
                name, index = stack[-1]
                stack[-1] = (name, index + 1)
        else:
            previous, previous_end = text, token.end()
    return any(name == "assuming" and index >= 1 for name, index in stack)


def completion_matches(
    code: str, cursor: int, entries: tuple[HelpEntry, ...]
) -> tuple[list[str], int]:
    """Complete supported names or executed definitions without evaluating code."""
    before = code[: max(0, min(cursor, len(code)))]
    if "#" in before.rsplit("\n", 1)[-1]:
        return [], cursor
    match = re.search(r"[A-Za-z_][A-Za-z_0-9]*$", before)
    prefix = match.group() if match else ""
    declarations = declaration_context(code, cursor)
    names = {
        entry.name
        for entry in entries
        if (entry.kind != "declaration" or declarations)
        and entry.name.startswith(prefix)
    }
    return sorted(names), cursor - len(prefix)
