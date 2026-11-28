"""Export plots from a Lemma file or --expr without opening windows or browsers."""

import argparse
import os
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

from .errors import HostError
from .process import MAX_SOURCE_BYTES, ProgramOutput, run_program


def _write_images(output: ProgramOutput, target: Path) -> tuple[Path, ...] | HostError:
    paths = tuple(
        target
        if len(output.plots) == 1
        else target.with_name(f"{target.stem}-{index}{target.suffix}")
        for index in range(1, len(output.plots) + 1)
    )
    temporary: list[tuple[Path, Path]] = []
    try:
        for plot, path in zip(output.plots, paths, strict=True):
            with NamedTemporaryFile(
                dir=path.parent, prefix=".lemma-", delete=False
            ) as stream:
                temporary_path = Path(stream.name)
                temporary.append((temporary_path, path))
                stream.write(plot.image)
        for temporary_path, path in temporary:
            os.replace(temporary_path, path)
        return paths
    except OSError:
        return HostError(
            "The plot images could not be written.",
            "Check the output directory and its permissions.",
        )
    finally:
        for temporary_path, _ in temporary:
            try:
                temporary_path.unlink(missing_ok=True)
            except OSError:
                pass


def main(argv: list[str] | None = None) -> int:
    """Return a conventional exit code and concise located diagnostics."""
    parser = argparse.ArgumentParser(
        description="Evaluate a Lemma program and export its plots."
    )
    source_group = parser.add_mutually_exclusive_group(required=True)
    source_group.add_argument("file", nargs="?", type=Path, help="UTF-8 Lemma program")
    source_group.add_argument(
        "--expr", help="Lemma source; newlines separate program lines"
    )
    parser.add_argument(
        "--output",
        required=True,
        type=Path,
        help="PNG/SVG path; multiple plots receive -1, -2, ...",
    )
    parser.add_argument(
        "--timeout",
        default=30.0,
        type=float,
        help="deadline for evaluation, sampling and rendering in seconds",
    )
    arguments = parser.parse_args(argv)
    image_format = arguments.output.suffix.lower().removeprefix(".")
    try:
        if arguments.expr is not None:
            source = arguments.expr
        else:
            with arguments.file.open("rb") as stream:
                raw = stream.read(MAX_SOURCE_BYTES + 1)
            if len(raw) > MAX_SOURCE_BYTES:
                print(
                    "Error: The program exceeds the 1 MiB source limit.",
                    file=sys.stderr,
                )
                return 1
            source = raw.decode("utf-8")
    except (OSError, UnicodeError):
        print("Error: The source file could not be read as UTF-8.", file=sys.stderr)
        return 1
    result = run_program(
        source,
        image_format=image_format,
        timeout=arguments.timeout,
        document_id=str(arguments.file) if arguments.file else None,
    )
    if isinstance(result, ProgramOutput):
        if not result.plots:
            result = HostError(
                "The program produced no plots.",
                "Add plot(x^2) or a plot with an explicit variable and interval.",
            )
        else:
            paths = _write_images(result, arguments.output)
            if isinstance(paths, HostError):
                result = paths
            else:
                for line, text in result.lines:
                    if text:
                        print(f"{line}: {text}")
                for plot, path in zip(result.plots, paths, strict=True):
                    print(f"Exported line {plot.line}: {path}")
                    for warning in plot.warnings:
                        print(f"Warning (line {plot.line}): {warning}", file=sys.stderr)
                return 0
    location = f" at {result.line}:{result.column}" if result.line is not None else ""
    print(f"Error{location}: {result.message}\n{result.suggestion}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
