"""Repair saved Lemma output presentation without executing or changing cells."""

import argparse
import json
from pathlib import Path
from tempfile import mkdtemp
from typing import Any

from lemma_math import MathError
from lemma_math.ast import FunctionDefinition, ValueDefinition
from lemma_math.errors import InputError
from lemma_math.parser import parse_line

from .presentation import display_bundle, display_options
from .version import HOST_VERSION


def _text(value: object) -> str | None:
    if isinstance(value, str):
        return value
    if isinstance(value, list) and all(isinstance(item, str) for item in value):
        return "".join(value)
    return None


def refresh_document(document: dict[str, Any]) -> int:
    """Update only Lemma-owned display bundles; preserve source and kernel state."""
    changed = 0
    for cell in document.get("cells", []):
        if not isinstance(cell, dict) or cell.get("cell_type") != "code":
            continue
        source = _text(cell.get("source"))
        if source is None:
            continue
        options = display_options(source)
        if isinstance(options, MathError):
            continue
        lines = source.split("\n")
        for output in cell.get("outputs", []):
            metadata = output.get("metadata", {}).get("lemma")
            data = output.get("data")
            if not isinstance(metadata, dict) or not isinstance(data, dict):
                continue
            text = _text(data.get("text/plain"))
            latex = _text(data.get("text/latex")) or ""
            image = _text(data.get("image/png"))
            if text is None:
                continue
            if latex.startswith("$$") and latex.endswith("$$"):
                latex = latex[2:-2]
            line = metadata.get("line", 1)
            name = None
            if isinstance(line, int) and 1 <= line <= len(lines):
                try:
                    statement = parse_line(lines[line - 1], line)
                    if isinstance(statement, (FunctionDefinition, ValueDefinition)):
                        name = statement.target.name
                except InputError:
                    pass
            bundle = display_bundle(
                text,
                latex,
                str(metadata.get("kind", "scalar")),
                options,
                name=name,
                image=image,
                function_source=lines[line - 1].split("#", 1)[0].strip()
                if name is not None
                else None,
            )
            # Preserve unrelated representations, e.g. third-party metadata exports.
            updated = {**data, **bundle}
            if image is not None or options.mode == "text":
                updated.pop("text/latex", None)
            if options.mode == "text" and image is None:
                updated.pop("text/html", None)
            if updated != data:
                output["data"] = updated
                metadata["presentation_version"] = HOST_VERSION
                changed += 1
    return changed


def main() -> None:
    """Preview by default; explicit in-place repairs keep exact original backups."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="+", type=Path)
    parser.add_argument("--in-place", action="store_true")
    args = parser.parse_args()
    backup_root: Path | None = None
    for path in args.paths:
        try:
            if path.stat().st_size > 64 * 1024 * 1024:
                raise ValueError("Notebook exceeds the 64 MiB repair limit.")
            original = path.read_bytes()
            document = json.loads(original)
            if not isinstance(document, dict) or not isinstance(
                document.get("cells"), list
            ):
                raise ValueError("Expected a notebook document with cells.")
            count = refresh_document(document)
            if args.in_place and count:
                if path.read_bytes() != original:
                    raise ValueError(
                        "Notebook changed during repair; retry after saving it."
                    )
                if backup_root is None:
                    backup_root = Path(mkdtemp(prefix="lemma-notebook-backup-"))
                backup = backup_root / f"{len(list(backup_root.iterdir()))}-{path.name}"
                backup.write_bytes(original)
                path.write_text(
                    json.dumps(document, ensure_ascii=False, indent=1) + "\n"
                )
                print(f"Repaired {count} outputs in {path}; original backup: {backup}")
            else:
                print(
                    f"{path}: {count} outputs {'would change' if not args.in_place else 'changed'}."
                )
        except (OSError, ValueError) as error:
            parser.error(str(error))


if __name__ == "__main__":
    main()
