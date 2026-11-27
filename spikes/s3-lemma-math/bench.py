"""Measure S3 timings: kernel import, cold first call, warm p50/p95.

Run: uv run python bench.py
"""

from __future__ import annotations

import statistics
import subprocess
import sys
import time

CASES = {
    "f(x) = x^2; f'(x)": "f(x) = x^2\nf'(x)",
    "f(x) = x^2 sin(x); f'(x)": "f(x) = x^2 sin(x)\nf'(x)",
    "integrate x^2 dx": "integrate x^2 dx",
    "solve x^2 - 4 = 0 for x": "solve x^2 - 4 = 0 for x",
}
ITERATIONS = 500


def import_time_ms() -> float:
    code = "import time; t=time.perf_counter(); import lemma_math; print((time.perf_counter()-t)*1000)"
    samples = [float(subprocess.check_output([sys.executable, "-c", code], text=True)) for _ in range(5)]
    return statistics.median(samples)


def cold_first_call_ms(doc: str) -> float:
    code = (
        "import sys, time; from lemma_math import Session; t=time.perf_counter(); "
        "Session().run(sys.argv[1]); print((time.perf_counter()-t)*1000)"
    )
    return float(subprocess.check_output([sys.executable, "-c", code, doc], text=True))


def main() -> None:
    from lemma_math import Session

    print(f"python {sys.version.split()[0]}, import lemma_math (incl. SymPy): {import_time_ms():.0f} ms median of 5\n")
    print("cold = first call in a fresh process; warm = process warmed up, fresh Session each run.")
    print("'cleared' empties SymPy's global memo cache before every run (honest worst case);")
    print("'cached' leaves it, so repeats of the same input are mostly cache hits.\n")
    hdr = f"{'case':28} {'cold':>7} | {'p50':>7} {'p95':>7} {'max':>7} cleared | {'p50':>6} {'p95':>6} cached"
    print(hdr + f"   (ms, n={ITERATIONS})")
    for name, doc in CASES.items():
        cold = cold_first_call_ms(doc)
        cleared = measure(Session, doc, clear=True)
        cached = measure(Session, doc, clear=False)
        print(
            f"{name:28} {cold:7.1f} | {statistics.median(cleared):7.2f} {p95(cleared):7.2f} {max(cleared):7.2f}"
            f"         | {statistics.median(cached):6.2f} {p95(cached):6.2f}"
        )


def p95(samples: list[float]) -> float:
    return statistics.quantiles(samples, n=100, method="inclusive")[94]


def measure(Session, doc: str, clear: bool) -> list[float]:
    from sympy.core.cache import clear_cache

    for _ in range(10):
        Session().run(doc)
    samples = []
    for _ in range(ITERATIONS):
        if clear:
            clear_cache()
        t0 = time.perf_counter()
        results = Session().run(doc)
        samples.append((time.perf_counter() - t0) * 1000)
        assert all(r.ok for r in results), results
    return samples


if __name__ == "__main__":
    main()
