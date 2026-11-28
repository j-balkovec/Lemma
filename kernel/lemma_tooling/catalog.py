"""Shared, data-driven help for editor and notebook hosts."""

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class HelpEntry:
    """One documented supported name or contextual declaration."""

    name: str
    signature: str
    parameters: tuple[str, ...]
    description: str
    snippet: str
    kind: str


def load_catalog() -> tuple[HelpEntry, ...]:
    """Read the single help source copied into the extension at build time."""
    records = json.loads(Path(__file__).with_name("catalog.json").read_text())
    return tuple(
        HelpEntry(
            item["name"],
            item["signature"],
            tuple(item["parameters"]),
            item["description"],
            item["snippet"],
            item["kind"],
        )
        for item in records
    )
