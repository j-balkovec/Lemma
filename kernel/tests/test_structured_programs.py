"""Executable v0.3 programs checked against independent Python mathematics."""

import math
from pathlib import Path

import pytest

from lemma_math import ErrorResult, ScalarValue, Session, Value, ValueResult
from lemma_math.values import MatrixValue, VectorValue

EXAMPLES = Path(__file__).parent / "fixtures/programs"


def _load(name: str) -> Session:
    session = Session()
    results = session.run((EXAMPLES / name).read_text())
    assert all(not isinstance(result, ErrorResult) for result in results), results
    return session


def _value(session: Session, source: str) -> Value:
    result = session.evaluate(source)
    assert isinstance(result, ValueResult), result
    return result.value


def _number(session: Session, source: str) -> float:
    value = _value(session, source)
    assert isinstance(value, ScalarValue), value
    return float(value._expression.evalf())


def _numbers(session: Session, source: str) -> tuple[float, ...]:
    value = _value(session, source)
    assert isinstance(value, VectorValue), value
    return tuple(float(entry._expression.evalf()) for entry in value.entries)


def _sigmoid(value: float) -> float:
    return 1 / (1 + math.exp(-value))


def _prediction(
    weights: tuple[float, ...], bias: float, inputs: tuple[float, ...]
) -> float:
    return _sigmoid(
        sum(weight * value for weight, value in zip(weights, inputs, strict=True))
        + bias
    )


def _loss(
    weights: tuple[float, ...], bias: float, inputs: tuple[float, ...], target: float
) -> float:
    return (_prediction(weights, bias, inputs) - target) ** 2 / 2


@pytest.mark.parametrize(
    "name",
    [
        "multi_input_neuron.txt",
        "batch_loss.txt",
        "linear_system.txt",
        "neuron.txt",
        "physics.txt",
        "statistics.txt",
    ],
)
def test_all_reference_programs_run_without_errors_or_stdout(
    name: str, capsys: pytest.CaptureFixture[str]
) -> None:
    _load(name)
    assert capsys.readouterr().out == ""


def test_multi_input_neuron_matches_independent_values_gradients_and_update() -> None:
    session = _load("multi_input_neuron.txt")
    weights, inputs = (0.2, -0.1, 0.3), (1.0, 2.0, -1.0)
    prediction = _prediction(weights, 0.1, inputs)
    scale = (prediction - 1) * prediction * (1 - prediction)
    gradient = tuple(scale * value for value in inputs)
    next_weights = tuple(
        weight - 0.1 * change for weight, change in zip(weights, gradient, strict=True)
    )
    assert _number(session, "prediction") == pytest.approx(prediction, abs=1e-14)
    assert _number(session, "loss_before") == pytest.approx(
        _loss(weights, 0.1, inputs, 1), abs=1e-14
    )
    assert _numbers(session, "gradient") == pytest.approx(gradient, abs=1e-14)
    assert _numbers(session, "w_next") == pytest.approx(next_weights, abs=1e-14)
    step = 1e-6
    for index, actual in enumerate(gradient):
        plus, minus = list(weights), list(weights)
        plus[index] += step
        minus[index] -= step
        difference = (
            _loss(tuple(plus), 0.1, inputs, 1) - _loss(tuple(minus), 0.1, inputs, 1)
        ) / (2 * step)
        assert actual == pytest.approx(difference, rel=1e-7, abs=1e-9)
    after = _number(session, "loss_after")
    assert after == pytest.approx(_loss(next_weights, 0.1, inputs, 1), abs=1e-14)
    assert after < _number(session, "loss_before")


def test_batch_program_matches_independent_values_gradients_and_update() -> None:
    session = _load("batch_loss.txt")
    features = ((1.0, 2.0), (0.0, -1.0), (2.0, 1.0))
    weights, targets = (0.2, -0.1), (1.0, 0.0, 1.0)
    predictions = tuple(_prediction(weights, 0.1, row) for row in features)
    residuals = tuple(
        prediction - target
        for prediction, target in zip(predictions, targets, strict=True)
    )
    errors = tuple(
        residual * prediction * (1 - prediction)
        for residual, prediction in zip(residuals, predictions, strict=True)
    )
    gradient = tuple(
        sum(row[column] * error for row, error in zip(features, errors, strict=True))
        / len(features)
        for column in range(2)
    )
    next_weights = tuple(
        weight - 0.1 * change for weight, change in zip(weights, gradient, strict=True)
    )

    def objective(candidate: tuple[float, ...]) -> float:
        return sum(
            _loss(candidate, 0.1, row, target)
            for row, target in zip(features, targets, strict=True)
        ) / len(features)

    assert _numbers(session, "predictions") == pytest.approx(predictions, abs=1e-14)
    assert _numbers(session, "residuals") == pytest.approx(residuals, abs=1e-14)
    assert _numbers(session, "gradient") == pytest.approx(gradient, abs=1e-14)
    assert _numbers(session, "weights_next") == pytest.approx(next_weights, abs=1e-14)
    assert _number(session, "objective") == pytest.approx(objective(weights), abs=1e-14)
    step = 1e-6
    for index, actual in enumerate(gradient):
        plus, minus = list(weights), list(weights)
        plus[index] += step
        minus[index] -= step
        assert actual == pytest.approx(
            (objective(tuple(plus)) - objective(tuple(minus))) / (2 * step),
            rel=1e-7,
            abs=1e-9,
        )
    after = _number(session, "objective_next")
    assert after == pytest.approx(objective(next_weights), abs=1e-14)
    assert after < _number(session, "objective")
    assert _value(session, "Shape(predictions)") == _value(Session(), "[3]")


def test_linear_system_has_exact_solutions_residuals_and_matrix_rhs() -> None:
    session = _load("linear_system.txt")
    expected = Session()
    assert _value(session, "solution") == _value(expected, "Vector([2,3])")
    assert _value(session, "residual") == _value(expected, "Vector([0,0])")
    solutions = _value(session, "solutions")
    assert isinstance(solutions, MatrixValue) and solutions.shape == (2, 2)
    assert solutions == _value(expected, "Matrix([[2,2/5],[3,-1/5]])")
    assert _value(session, "coefficients @ solutions-rhs_columns") == _value(
        expected, "Matrix([[0,0],[0,0]])"
    )
    assert _value(session, "numeric") == _value(expected, "Matrix([[2,1],[0,1]])")
    assert _value(session, "numeric_solution") == _value(expected, "Vector([2,1])")
    assert _value(session, "numeric @ numeric_solution-Vector([5,1])") == _value(
        expected, "Vector([0,0])"
    )
    assert _value(session, "first_component") == _value(expected, "2")
    assert _value(session, "second_row") == _value(expected, "Vector([1,2])")


def test_v02_scalar_neuron_retains_independent_gradients_and_lowering_update() -> None:
    session = _load("neuron.txt")
    prediction = _prediction((0.5,), 0.1, (2.0,))
    gradient = (prediction - 1) * prediction * (1 - prediction)
    assert _number(session, "weight_gradient") == pytest.approx(2 * gradient, abs=1e-14)
    assert _number(session, "bias_gradient") == pytest.approx(gradient, abs=1e-14)
    assert _number(session, "ce_weight(w0,b0,input_value,target)") == pytest.approx(
        2 * (prediction - 1), abs=1e-14
    )
    assert _number(session, "ce_bias(w0,b0,input_value,target)") == pytest.approx(
        prediction - 1, abs=1e-14
    )
    next_weight, next_bias = 0.5 - 0.2 * gradient, 0.1 - 0.1 * gradient
    assert _number(session, "loss_after") == pytest.approx(
        _loss((next_weight,), next_bias, (2.0,), 1), abs=1e-14
    )
    assert _number(session, "loss_after") < _number(session, "loss_before")


@pytest.mark.parametrize(
    ("name", "expression", "expected"),
    [
        ("physics.txt", "momentum(3,4)", 12.0),
        ("physics.txt", "sensitivity(3,4)", 3.0),
        ("physics.txt", "work", 9.0),
        ("physics.txt", "rate_sensitivity(0.5,2)", -2 / math.e),
        ("statistics.txt", "dmean(0,2,3)", -0.75),
        ("statistics.txt", "dscale(0,2,3)", -0.625),
        ("statistics.txt", "curvature(0,2,3)", 0.25),
        ("statistics.txt", "normalizer", math.sqrt(2 * math.pi)),
    ],
)
def test_v02_physics_and_statistics_retain_their_results(
    name: str, expression: str, expected: float
) -> None:
    assert _number(_load(name), expression) == pytest.approx(expected, abs=1e-14)
