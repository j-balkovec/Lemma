"""Executable reference programs and independent numeric checks across fields."""

import math
from pathlib import Path

import pytest

from lemma_math import ErrorResult, MathResult, ScalarValue, Session, ValueResult

EXAMPLES = Path(__file__).parent / "fixtures/programs"


def _load(name: str) -> Session:
    session = Session()
    results = session.run((EXAMPLES / name).read_text())
    assert all(not isinstance(result, ErrorResult) for result in results), results
    return session


def _number(session: Session, expression: str) -> float:
    result = session.evaluate(f"Approx({expression})")
    assert isinstance(result, ValueResult), result
    assert isinstance(result.value, ScalarValue)
    return float(result.value._expression)


def _loss(w: float, b: float, x: float, y: float, cross_entropy: bool) -> float:
    prediction = 1 / (1 + math.exp(-(w * x + b)))
    if cross_entropy:
        return -y * math.log(prediction) - (1 - y) * math.log1p(-prediction)
    return (prediction - y) ** 2 / 2


@pytest.mark.parametrize("example", ["neuron.txt", "physics.txt", "statistics.txt"])
def test_reference_programs_execute_without_stdout(
    example: str, capsys: pytest.CaptureFixture[str]
) -> None:
    _load(example)
    assert capsys.readouterr().out == ""


@pytest.mark.parametrize("cross_entropy", [False, True])
@pytest.mark.parametrize(
    ("w", "b", "x", "y"),
    [(0.5, 0.1, 2.0, 1.0), (-0.7, 0.4, -1.3, 0.0), (0.0, 0.0, 0.0, 1.0)],
)
def test_neuron_gradients_match_independent_finite_differences(
    w: float, b: float, x: float, y: float, cross_entropy: bool
) -> None:
    session = _load("neuron.txt")
    weight_name, bias_name = (
        ("ce_weight", "ce_bias") if cross_entropy else ("dweight", "dbias")
    )
    arguments = f"{w},{b},{x},{y}"
    step = 1e-6
    expected_weight = (
        _loss(w + step, b, x, y, cross_entropy)
        - _loss(w - step, b, x, y, cross_entropy)
    ) / (2 * step)
    expected_bias = (
        _loss(w, b + step, x, y, cross_entropy)
        - _loss(w, b - step, x, y, cross_entropy)
    ) / (2 * step)
    assert _number(session, f"{weight_name}({arguments})") == pytest.approx(
        expected_weight, rel=1e-7, abs=1e-9
    )
    assert _number(session, f"{bias_name}({arguments})") == pytest.approx(
        expected_bias, rel=1e-7, abs=1e-9
    )


def test_neuron_update_matches_independent_chain_rule_and_lowers_loss() -> None:
    session = _load("neuron.txt")
    prediction = 1 / (1 + math.exp(-1.1))
    bias_gradient = (prediction - 1) * prediction * (1 - prediction)
    expected_w = 0.5 - 0.1 * (2 * bias_gradient)
    expected_b = 0.1 - 0.1 * bias_gradient
    assert _number(session, "loss_before") == pytest.approx(0.0311850074286809)
    assert _number(session, "cross_entropy(w0,b0,input_value,target)") == pytest.approx(
        0.287335325115431
    )
    assert _number(session, "w1") == pytest.approx(expected_w, abs=1e-14)
    assert _number(session, "b1") == pytest.approx(expected_b, abs=1e-14)
    after = _number(session, "loss_after")
    assert after == pytest.approx(_loss(expected_w, expected_b, 2, 1, False), abs=1e-14)
    assert after < _number(session, "loss_before")


def test_physics_uses_symbolic_and_numeric_sensitivities() -> None:
    session = _load("physics.txt")
    assert _number(session, "momentum(3,4)") == 12
    assert _number(session, "sensitivity(3,4)") == 3
    assert _number(session, "work") == 9
    assert _number(session, "rate_sensitivity(0.5,2)") == pytest.approx(-2 / math.e)
    result = session.evaluate("momentum(mass,velocity)")
    assert isinstance(result, ValueResult)
    assert isinstance(result.value, ScalarValue)
    assert result.value.free_symbols == frozenset({"mass", "velocity"})
    assert result.presentation.text == "mass*velocity"


def test_statistics_uses_likelihood_gradients_curvature_and_normalization() -> None:
    session = _load("statistics.txt")
    assert _number(session, "dmean(0,2,3)") == -0.75
    assert _number(session, "dscale(0,2,3)") == -0.625
    assert _number(session, "curvature(0,2,3)") == 0.25
    assert _number(session, "normalizer") == pytest.approx(math.sqrt(2 * math.pi))
    result = session.eval_line(
        "Simplify(dmean(mu,sigma,observation)-(mu-observation)/sigma^2)"
    )
    assert isinstance(result, MathResult)
    assert result.text == "0"
