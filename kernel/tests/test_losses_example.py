"""End-to-end check of the documented machine-learning losses example."""

import math
from pathlib import Path

from lemma_math import ErrorResult, Session, ValueResult

EXAMPLE = Path(__file__).resolve().parents[2] / "docs/examples/losses.lemma"


def run() -> dict[int, str]:
    session = Session()
    values = {}
    for number, line in enumerate(EXAMPLE.read_text().splitlines(), 1):
        result = session.evaluate(line, number)
        assert not isinstance(result, ErrorResult), (number, line, result)
        if isinstance(result, ValueResult):
            values[number] = result.presentation.text
    return values


def by_source(values: dict[int, str]) -> dict[str, str]:
    lines = EXAMPLE.read_text().splitlines()
    return {lines[number - 1]: text for number, text in values.items()}


def test_losses_example_runs_without_errors_and_matches_oracles() -> None:
    out = by_source(run())

    assert out["bce(1, 9/10)"] == "-Ln(9/10)"
    single = out["Approx(bce(1, 9/10))"]
    assert math.isclose(float(single[7:-1]), -math.log(0.9), rel_tol=1e-14)
    assert out["Simplify(Diff(bce(y, p), p))"] == "(-p + y)/(p*(p - 1))"
    assert out["Simplify(Diff(bce_logit(y, z), z) - (sigma(z) - y))"] == "0"

    labels, probs = [1, 0, 1, 1], [0.9, 0.2, 0.7, 0.6]
    oracle = -sum(
        y * math.log(p) + (1 - y) * math.log(1 - p)
        for y, p in zip(labels, probs, strict=True)
    ) / len(labels)
    approx = out["Approx(batch_bce)"]
    assert approx.startswith("Approx(")
    assert math.isclose(float(approx[7:-1]), oracle, rel_tol=1e-14)

    # Logistic loss at w = b = 0 is Ln(2); its gradient is mean((1/2 - y) * [x, 1]).
    assert out["loss(0, 0)"] == "Ln(2)"
    assert out["At(grad, w=0, b=0)"] == "Vector([-1/2, -1/6])"

    assert (
        out["Simplify(Ln(Total(Exp(logits))) - logits[3])"] == "-2 + Ln(1 + e + Exp(2))"
    )
    assert out["Simplify(Total(P .* Ln(P ./ Q)))"] == "-Ln(3)/2 + Ln(2)"
    assert out["-Total(P .* Log(P, 2))"] == "1"
    assert out["Mean((t .- yhat) .^ 2)"] == "1/4"
