"""Mechanical quantities retain dimensions through supported exact arithmetic."""

import pytest

from lemma_math import ErrorResult, FunctionValue, Session, ValueResult
from lemma_tooling.execution import execute
from lemma_tooling.snapshot_cache import SnapshotCache


def text(session: Session, source: str) -> str:
    result = session.evaluate(source)
    assert isinstance(result, ValueResult), result
    return result.presentation.text


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("Quantity(2,kilometer)+Quantity(500,meter)", "Quantity(2500, meter)"),
        ("InUnit(Quantity(1500,meter),kilometer)", "3/2"),
        ("Quantity(10,meter)/Quantity(2,second)", "Quantity(5, meter*second^(-1))"),
        ("Quantity(2,meter)/Quantity(4,meter)", "1/2"),
        ("Quantity(2,centimeter)^2", "Quantity(1/2500, meter^2)"),
        ("-Quantity(2,gram)", "Quantity(-1/500, kilogram)"),
        ("InUnit(Quantity(1,hour),minute)", "60"),
        (
            "InUnit(Quantity(3,kilogram*meter/second^2),gram*centimeter/second^2)",
            "300000",
        ),
        ("Quantity(2,meter)^0", "1"),
        ("Quantity(2,one)", "2"),
        ("InUnit(2,one)", "2"),
        ("2*Quantity(3,meter)", "Quantity(6, meter)"),
        ("1/Quantity(2,second)", "Quantity(1/2, second^(-1))"),
    ],
)
def test_quantities_and_conversions(source: str, expected: str) -> None:
    assert text(Session(), source) == expected


def test_canonical_text_round_trips_and_unit_words_are_contextual() -> None:
    session = Session()
    text(session, "meter=99")
    result = text(session, "Quantity(10,meter)/Quantity(2,second)")
    assert text(Session(), result) == result
    assert text(session, "meter") == "99"


@pytest.mark.parametrize(
    "source",
    [
        "Quantity(1,meter)+Quantity(1,second)",
        "InUnit(Quantity(1,meter),second)",
        "Quantity(1,unknown)",
        "Quantity(1,meter^17)",
        "Quantity(1,meter)/0",
        "Quantity(0,meter)^(-1)",
        "Quantity(Approx(1),meter)",
        "Quantity(x,meter)",
        "Quantity(Assuming(1,positive(x)),meter)",
        "Sin(Quantity(1,meter))",
        "[Quantity(1,meter)]",
        "Quantity(1,meter)==Quantity(1,meter)",
        "At(Quantity(1,meter),x=1)",
        "Assuming(Quantity(1,meter),positive(x))",
        "Quantity(1,meter).+Quantity(1,meter)",
        "Quantity(1,meter)^Approx(2)",
        "InUnit(Quantity(1,meter),meter^(-17))",
        "Quantity(1,meter^(2+1))",
        "Vector([Quantity(1,meter)])",
        "Quantity(1,meter^16)*Quantity(1,meter)",
        "Quantity(1,meter)+1",
        "Quantity(1,meter)^1000000",
    ],
)
def test_unsupported_or_dimensionally_invalid_operations_error(source: str) -> None:
    result = Session().evaluate(source)
    assert isinstance(result, ErrorResult), result
    assert result.error.suggestion


def test_failed_definition_does_not_replace_previous_value() -> None:
    session = Session()
    text(session, "q=Quantity(2,meter)")
    assert isinstance(session.evaluate("q=Quantity(1,second)+q"), ErrorResult)
    assert text(session, "q") == "Quantity(2, meter)"


def test_user_functions_do_not_drop_units() -> None:
    session = Session()
    text(session, "f(t)=2*t")
    assert isinstance(session.evaluate("f(Quantity(1,meter))"), ErrorResult)


def test_contextual_unit_names_are_not_free_in_function_templates() -> None:
    session = Session()
    result = session.evaluate("f(t)=InUnit(Quantity(1,meter),meter)+t")
    assert isinstance(result, ValueResult)
    assert isinstance(result.value, FunctionValue)
    assert "meter" not in result.value.free_symbols
    assert text(session, "f(2)") == "3"


def test_worker_and_cached_runs_preserve_quantity_values() -> None:
    source = "q=Quantity(2,kilometer)\nInUnit(q,meter)\nq+Quantity(1,meter)"
    fresh = execute(source)
    cache = SnapshotCache()
    assert cache.run("quantity-document", source) == fresh
    assert cache.run("quantity-document", source) == fresh
    assert fresh["lines"][-1]["text"] == "Quantity(2001, meter)"


def test_kinetic_energy_and_canonical_conversion() -> None:
    session = Session()
    result = text(
        session,
        "0.5*Quantity(2,kilogram)*(Quantity(3,meter)/Quantity(1,second))^2",
    )
    assert result == "Quantity(9, meter^2*kilogram*second^(-2))"
    assert text(session, f"InUnit({result},kilogram*meter^2/second^2)") == "9"


def test_quantity_name_and_magnitude_budgets_are_enforced() -> None:
    session = Session()
    assert isinstance(session.evaluate("Quantity=2"), ErrorResult)
    assert isinstance(session.evaluate("InUnit=2"), ErrorResult)
    assert isinstance(session.evaluate("Quantity(2^5000,meter)"), ErrorResult)
