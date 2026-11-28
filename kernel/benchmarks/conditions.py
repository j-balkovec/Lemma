"""Measure warm condition/domain scenarios with a cleared SymPy memo cache."""

import argparse
import hashlib
import json
import platform
import statistics
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter

import sympy as sp
from sympy.core.cache import clear_cache

from lemma_math import ErrorResult, Session


def main() -> None:
    """Write reproducible local timings, programs and source fingerprints as JSON."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--samples", type=int, default=30)
    parser.add_argument("--warmups", type=int, default=5)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--suite", choices=("conditions", "assumptions"), default="conditions"
    )
    args = parser.parse_args()
    if args.samples < 2 or args.warmups < 0:
        parser.error("Use at least two samples and nonnegative warmups.")
    programs = (
        "x>0 and x<1",
        "positive(t)=t>0\ninvert(p)=not p\ninvert(positive(3))",
        "safe(x)=piecewise(1/x,x!=0,0)\nsafe(0)",
        "clip(x)=piecewise(-1,x < -1,1,x > 1,x)\nclip(1/2)",
        "clip(x)=piecewise(-1,x < -1,1,x > 1,x)\nplot(clip(x),x,-3,3)",
    )
    if args.suite == "assumptions":
        programs = (
            "assuming(sqrt(x^2),real(x))",
            "assuming(sqrt(x^2),positive(x))",
            "a=assuming(x/x,positive(x))\nat(a-a,x=2)",
            "f(t)=assuming(sqrt(t^2),positive(t))\nf(3)",
            "plot(assuming(sqrt(x^2),positive(x)),x,-2,2)",
        )
    cases = []
    for program in programs:
        times = []
        for index in range(args.warmups + args.samples):
            clear_cache()
            start = perf_counter()
            results = Session().run(program)
            elapsed = (perf_counter() - start) * 1000
            if any(isinstance(result, ErrorResult) for result in results):
                raise RuntimeError(f"Benchmark scenario failed: {results!r}")
            if index >= args.warmups:
                times.append(elapsed)
        cases.append(
            {
                "program": program,
                "samples_ms": times,
                "p50_ms": statistics.median(times),
                "p95_ms": statistics.quantiles(times, n=100, method="inclusive")[94],
            }
        )
    kernel = Path(__file__).resolve().parents[1]
    report = {
        "measured_utc": datetime.now(UTC).isoformat(),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "sympy": sp.__version__,
        "warmups": args.warmups,
        "samples": args.samples,
        "suite": args.suite,
        "harness_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "scope": "Warm process; clear SymPy cache before each new Session; includes all scenario lines, parsing/capture/evaluation/rendered summaries. Excludes sampling, image rendering, host startup and I/O.",
        "source_sha256": {
            str(path.relative_to(kernel)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted((kernel / "lemma_math").glob("*.py"))
        },
        "cases": cases,
        "limits": "Local measurements, not a universal latency guarantee.",
    }
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    print(
        json.dumps(
            [{"p95_ms": case["p95_ms"], "program": case["program"]} for case in cases]
        )
    )


if __name__ == "__main__":
    main()
