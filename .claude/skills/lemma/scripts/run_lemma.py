"""Run a Lemma program line by line and print each result or located error.

Usage, from the repository's kernel/ directory:

    uv run python ../.claude/skills/lemma/scripts/run_lemma.py PROGRAM.lemma
    printf 'f(x) = x^2\nf(3)\n' | uv run python ../.claude/skills/lemma/scripts/run_lemma.py -

Each run is a fresh Session, exactly as the VS Code host evaluates a file.
The exit status is 1 if any line produced an error, otherwise 0.
"""

import sys
from pathlib import Path

KERNEL = Path(__file__).resolve().parents[4] / "kernel"
sys.path.insert(0, str(KERNEL))

from lemma_math import ErrorResult, Session, ValueResult  # noqa: E402


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    source = sys.stdin.read() if argv[1] == "-" else Path(argv[1]).read_text()
    session = Session()
    failed = False
    for number, line in enumerate(source.splitlines(), 1):
        result = session.evaluate(line, number)
        if isinstance(result, ValueResult):
            print(f"{number:>4} | {line}\n     => {result.presentation.text}")
        elif isinstance(result, ErrorResult):
            failed = True
            error = result.error
            print(
                f"{number:>4} | {line}\n"
                f"     !! {error.message} (col {error.column})\n"
                f"        hint: {error.suggestion}"
            )
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
