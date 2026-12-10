"""Keep the language reference's inventory and examples aligned with the kernel."""

import json
import re
from pathlib import Path

import pytest

from lemma_math import ErrorResult, Session, TextResult, ValueResult

ROOT = Path(__file__).resolve().parents[2]
REFERENCE = ROOT / "docs/reference"
CATALOG = ROOT / "kernel/lemma_tooling/catalog.json"
BLOCK = re.compile(r"^```lemma\s*\n(.*?)^```\s*$", re.MULTILINE | re.DOTALL)
MARKER = re.compile(r"<!-- catalog: ([A-Za-z_][A-Za-z_0-9]*) -->")
SECTION = re.compile(
    r"^## `([^`]+)`\s*\n\s*<!-- catalog: ([A-Za-z_][A-Za-z_0-9]*) -->\s*\n(.*?)(?=^## |\Z)",
    re.MULTILINE | re.DOTALL,
)


def test_reference_covers_the_catalog_once_without_unknown_entries() -> None:
    catalog = {entry["name"]: entry for entry in json.loads(CATALOG.read_text())}
    markers = [
        name
        for path in REFERENCE.glob("*.md")
        for name in MARKER.findall(path.read_text())
    ]
    assert len(markers) == len(set(markers)), "duplicate catalog reference entries"
    assert set(markers) == set(catalog)
    headings = [
        name
        for path in REFERENCE.glob("*.md")
        for name in re.findall(r"^## `([^`]+)`\s*$", path.read_text(), re.MULTILINE)
    ]
    assert len(headings) == len(set(headings))
    assert set(headings) == set(catalog)
    sections = [
        section
        for path in REFERENCE.glob("*.md")
        for section in SECTION.findall(path.read_text())
    ]
    assert len(sections) == len(markers)
    for heading, name, body in sections:
        assert heading == name
        assert f"**Signature:** `{catalog[name]['signature']}`" in body
        assert "**Backing:**" in body and "**Related errors:**" in body
        assert BLOCK.search(body), name


RENAMED_IN_V012 = {"LinSolve": "Linsolve", "AsRow": "Asrow", "AsColumn": "Ascolumn"}


def test_migration_table_covers_capitalized_catalog_entries() -> None:
    catalog = json.loads(CATALOG.read_text())
    guide = (ROOT / "docs/guides/migrating-to-v0.9.md").read_text()
    v012 = (ROOT / "docs/guides/migrating-to-v0.12.md").read_text()
    for entry in catalog:
        name = entry["name"]
        if name in {"RootBracket", "Trapz", "Quantity", "InUnit"}:
            continue  # Introduced after the v0.9 and v0.12 migration guides.
        if name in RENAMED_IN_V012:
            row = rf"\|\s*`{RENAMED_IN_V012[name]}`\s*\|\s*`{name}`\s*\|"
            assert re.search(row, v012), name
            continue
        if name in {
            "Det",
            "Trace",
            "Inverse",
            "Rank",
            "NullSpace",
            "ColumnSpace",
            "Eigenvalues",
            "Eigenvectors",
            "Adjugate",
            "Gradient",
            "Hessian",
            "Jacobian",
            "DSolve",
        }:
            assert f"| — | `{name}` |" in guide
        elif name[0].isupper():
            assert f"| `{name.lower()}` | `{name}` |" in guide


def test_reference_contains_no_untested_fenced_examples() -> None:
    for path in REFERENCE.glob("*.md"):
        fences = re.findall(r"^```([^\n]*)$", path.read_text(), re.MULTILINE)
        assert len(fences) % 2 == 0, path
        assert all(
            fences[index] == "lemma" and fences[index + 1] == ""
            for index in range(0, len(fences), 2)
        ), path


def examples() -> list[tuple[str, str]]:
    paths = [
        ROOT / "README.md",
        *REFERENCE.glob("*.md"),
        *(ROOT / "docs/guides").glob("*.md"),
        ROOT / "docs/specs/v0.12.md",
    ]
    return [
        (f"{path.relative_to(ROOT)}:{number}", block)
        for path in sorted(paths)
        if not path.read_text().startswith("Historical record. Superseded by ")
        for number, block in enumerate(BLOCK.findall(path.read_text()), 1)
    ]


@pytest.mark.parametrize(("location", "source"), examples())
def test_reference_example_results(location: str, source: str) -> None:
    session = Session()
    for number, line in enumerate(source.splitlines(), 1):
        if not line.strip():
            continue
        assert "# => " in line, f"{location}:{number}: example result is not pinned"
        program, expected = line.split("# => ", 1)
        result = session.evaluate(program.rstrip(), number)
        assert not isinstance(result, ErrorResult), (location, program, result)
        actual = (
            result.presentation.text
            if isinstance(result, ValueResult)
            else result.text
            if isinstance(result, TextResult)
            else None
        )
        assert actual == expected, (location, program)
