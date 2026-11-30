"""Compare stored public-output fixtures against a separately checked-out kernel."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

WORKER = """
import dataclasses, json, pathlib, sys
import lemma_math
from lemma_math import Session
request = json.load(sys.stdin)
assert pathlib.Path(lemma_math.__file__).resolve().parent.parent == pathlib.Path(request['kernel']).resolve()
def display(result):
    if result.kind == 'value':
        return {'kind':'value','value_kind':result.value.kind,'presentation':display(result.presentation)}
    if result.kind == 'math':
        return {'kind':'math','text':result.text,'latex':result.latex}
    if result.kind == 'text':
        return {'kind':'text','text':result.text}
    return {'kind':'error','error':dataclasses.asdict(result.error)}
outputs = []
for case in request['cases']:
    session = Session()
    if case['mode'] == 'run':
        results = session.run(case['source'])
    else:
        method = session.evaluate if case['mode'] == 'evaluate' else session.eval_line
        results = (method(case['source'], line=case.get('line',1)),)
    outputs.append({'id':case['id'],'results':[display(result) for result in results]})
print(json.dumps(outputs, sort_keys=True))
"""


def _run(kernel: Path, cases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    environment = os.environ.copy()
    environment["PYTHONPATH"] = str(kernel)
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    completed = subprocess.run(
        [sys.executable, "-c", WORKER],
        input=json.dumps({"kernel": str(kernel), "cases": cases}),
        text=True,
        capture_output=True,
        cwd=kernel,
        env=environment,
        timeout=60,
        check=True,
    )
    output: list[dict[str, Any]] = json.loads(completed.stdout)
    return output


def _hashes(kernel: Path) -> dict[str, str]:
    return {
        str(path.relative_to(kernel)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted((kernel / "lemma_math").glob("*.py"))
    }


def main() -> None:
    """Write sampled compatibility evidence with configurable reference paths."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--reference", type=Path, required=True, help="Reference kernel directory"
    )
    parser.add_argument(
        "--candidate", type=Path, default=Path(__file__).resolve().parents[1]
    )
    parser.add_argument(
        "--cases", type=Path, required=True, help="Recorded JSON fixtures"
    )
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    cases = json.loads(args.cases.read_text())["cases"]
    reference, candidate = args.reference.resolve(), args.candidate.resolve()
    before = {"reference": _hashes(reference), "candidate": _hashes(candidate)}
    expected, observed = _run(reference, cases), _run(candidate, cases)
    after = {"reference": _hashes(reference), "candidate": _hashes(candidate)}
    differences = [a["id"] for a, b in zip(expected, observed, strict=True) if a != b]
    report = {
        "scope": "Sampled public display/kind/error compatibility; not all programs or semantic internals.",
        "reference_kernel": str(reference),
        "candidate_kernel": str(candidate),
        "python": sys.version,
        "cases": len(cases),
        "result_lines": sum(len(case["results"]) for case in expected),
        "differences": differences,
        "source_hashes": before,
        "sources_stable_during_run": before == after,
    }
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    print(
        json.dumps(
            {key: report[key] for key in ("cases", "result_lines", "differences")}
        )
    )
    if differences or before != after:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
