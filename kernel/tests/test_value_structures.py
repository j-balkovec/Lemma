"""Immutable language structures retain their kinds, shapes, and scalar leaves."""

from dataclasses import FrozenInstanceError

import pytest
import sympy as sp

from lemma_math.values import ListValue, MatrixValue, ScalarValue, VectorValue


def test_generic_lists_retain_ragged_nested_values_and_free_names() -> None:
    x = ScalarValue(sp.Symbol("x"))
    y = ScalarValue(sp.Symbol("y"))
    value = ListValue((x, ListValue(()), VectorValue((y,)), ListValue((x, y))))
    assert value.kind == "list"
    assert value.free_symbols == frozenset({"x", "y"})
    assert ListValue(()).free_symbols == frozenset()


def test_numeric_structures_have_explicit_shapes_and_free_names() -> None:
    x = ScalarValue(sp.Symbol("x"))
    assert VectorValue(()).shape == (0,)
    assert VectorValue((x, x)).shape == (2,)
    assert MatrixValue(((x,), (x,))).shape == (2, 1)
    assert MatrixValue(((x,),)).free_symbols == frozenset({"x"})


def test_structured_values_are_frozen() -> None:
    value = VectorValue(())
    with pytest.raises(FrozenInstanceError):
        value.entries = ()  # type: ignore[misc]


@pytest.mark.parametrize("rows", [(), ((),), ((1,), (1, 2))])
def test_invalid_programmatic_matrix_shapes_raise_value_error(
    rows: tuple[tuple[int, ...], ...],
) -> None:
    with pytest.raises(ValueError):
        MatrixValue(
            tuple(tuple(ScalarValue(sp.Integer(n)) for n in row) for row in rows)
        )


def test_mutable_or_nonnumeric_programmatic_contents_are_rejected() -> None:
    scalar = ScalarValue(sp.Integer(1))
    with pytest.raises(ValueError):
        MatrixValue(([scalar],))  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        VectorValue((ListValue(()),))  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        ListValue([scalar])  # type: ignore[arg-type]
