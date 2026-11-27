"""Tiny REPL: python -m lemma_math. One session; definitions persist across lines."""

from __future__ import annotations

import time

from .session import Session


def main() -> None:
    try:
        import readline  # noqa: F401  (line editing + history where available)
    except ImportError:
        pass
    session = Session()
    print("Lemma Math S3 spike. One statement per line. :q or Ctrl-D to quit.")
    line = 0
    while True:
        try:
            src = input("lemma> ")
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if src.strip() in {":q", ":quit"}:
            return
        line += 1
        t0 = time.perf_counter()
        result = session.eval_line(src, line)
        ms = (time.perf_counter() - t0) * 1000
        if not result.ok:
            print(f"  error: {result.error}")
        elif result.text:
            print(f"  {result.text}")
            print(f"  latex: {result.latex}   ({ms:.1f} ms)")


if __name__ == "__main__":
    main()
