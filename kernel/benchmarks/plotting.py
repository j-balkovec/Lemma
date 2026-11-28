"""Measure plot construction, sampling, rendering and complete cold CLI runs."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import statistics
import subprocess
import sys
from collections.abc import Callable
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from sympy.core.cache import clear_cache

from lemma_host import HostError, render_plot
from lemma_math import PlotData, PlotValue, Session, ValueResult, sample_plot

CASES = (
    "plot(x^2)",
    "plot(sin(x),x,-pi,pi)",
    "plot([sin(x),cos(x)],x,-pi,pi)",
    "plot(1/x,x,-1,1)",
    "plot(tan(x),x,-pi,pi)",
    "plot(sin(200x),x,0,2pi)",
)


def _summary(samples: list[float]) -> dict[str, object]:
    return {
        "samples_ms": samples,
        "p50_ms": statistics.median(samples),
        "p95_ms": statistics.quantiles(samples, n=100, method="inclusive")[94],
    }


def _measure(
    action: Callable[[], object], warmups: int, count: int
) -> dict[str, object]:
    for _ in range(warmups):
        action()
    times = []
    for _ in range(count):
        start = perf_counter()
        action()
        times.append((perf_counter() - start) * 1000)
    return _summary(times)


def _capture(source: str) -> PlotValue:
    result = Session().evaluate(source)
    if not isinstance(result, ValueResult) or not isinstance(result.value, PlotValue):
        raise RuntimeError(f"Plot capture failed: {result!r}")
    return result.value


def _sample(value: PlotValue) -> PlotData:
    data = sample_plot(value)
    if not isinstance(data, PlotData):
        raise RuntimeError(f"Plot sampling failed: {data!r}")
    return data


def _case(source: str, warmups: int, count: int) -> dict[str, object]:
    construction = []
    sampling = []
    observed = []
    for index in range(warmups + count):
        clear_cache()
        start = perf_counter()
        value = _capture(source)
        captured = perf_counter()
        data = _sample(value)
        sampled = perf_counter()
        if index >= warmups:
            construction.append((captured - start) * 1000)
            sampling.append((sampled - captured) * 1000)
            observed.append(
                {
                    "evaluations": data.evaluations,
                    "vertices": sum(
                        len(segment)
                        for series in data.series
                        for segment in series.segments
                    ),
                    "coverage": data.coverage,
                }
            )
    return {
        "source": source,
        "construction": _summary(construction),
        "sampling": _summary(sampling),
        "observed": observed,
        "warnings": data.warnings,
    }


def main() -> None:
    """Write full timings and environment metadata to the requested JSON path."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--samples", type=int, default=20)
    parser.add_argument("--warmups", type=int, default=5)
    parser.add_argument("--cold-samples", type=int, default=5)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.samples < 2 or args.cold_samples < 2 or args.warmups < 0:
        parser.error("Use at least two samples per mode and nonnegative warmups.")
    kernel = Path(__file__).resolve().parents[1]
    cases = [_case(source, args.warmups, args.samples) for source in CASES]
    data = _sample(_capture(CASES[0]))
    rendering = {}
    for image_format in ("png", "svg"):

        def render(image_format: str = image_format) -> bytes:
            result = render_plot(data, image_format)
            if isinstance(result, HostError):
                raise RuntimeError(result.message)
            return result

        rendering[image_format] = {
            **_measure(render, args.warmups, args.samples),
            "image_bytes": len(render()),
        }
    with TemporaryDirectory(prefix="lemma-benchmark-") as temporary:
        target = Path(temporary) / "plot.svg"
        environment = os.environ.copy()
        environment["LEMMA_PLOT_CACHE"] = str(Path(temporary) / "font-cache")

        def cold_cli() -> None:
            completed = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "lemma_host",
                    "--expr",
                    CASES[0],
                    "--output",
                    str(target),
                ],
                cwd=kernel,
                env=environment,
                capture_output=True,
                timeout=45,
                check=False,
            )
            if completed.returncode:
                raise RuntimeError(completed.stderr.decode("utf-8", errors="replace"))

        initialization = perf_counter()
        cold_cli()
        initial_font_cache_ms = (perf_counter() - initialization) * 1000
        cold = _measure(cold_cli, 0, args.cold_samples)
    fingerprints = {
        str(path.relative_to(kernel)): hashlib.sha256(path.read_bytes()).hexdigest()
        for folder in (kernel / "lemma_math", kernel / "lemma_host")
        for path in sorted(folder.glob("*.py"))
    }
    evidence = {
        "measured_utc": datetime.now(UTC).isoformat(),
        "python": sys.version,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "dependencies": {
            name: version(name) for name in ("sympy", "matplotlib", "numpy")
        },
        "source_sha256": fingerprints,
        "policy": "Default SamplingPolicy; clear SymPy cache before each capture/sample pair.",
        "warmups_per_case": args.warmups,
        "samples_per_case": args.samples,
        "construction_scope": "New Session, parsing, exact capture and summary rendering.",
        "rendering_scope": "Warm renderer on precomputed default x^2 data; no sampling or file I/O.",
        "cold_cli_scope": "Fresh CLI interpreter plus owned worker, sampling, SVG and export; host font cache primed by a separately timed first run.",
        "initial_empty_cache_cli_ms": initial_font_cache_ms,
        "cases": cases,
        "rendering": rendering,
        "cold_cli": cold,
        "limits": "Local measurements; finite sampling is not certified; cold n is small; concurrent local work may affect timings.",
    }
    args.output.write_text(json.dumps(evidence, indent=2, allow_nan=False) + "\n")
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
