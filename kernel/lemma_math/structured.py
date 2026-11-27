"""Shared interfaces for shape-checked structured mathematical operations."""

from collections.abc import Callable

from .ast import Binary, Call, Index
from .values import MathValue, ScalarValue

MAX_ENTRIES = 100000
STRUCTURED_NAMES = frozenset(
    {
        "vector",
        "matrix",
        "dot",
        "matmul",
        "transpose",
        "conjugate",
        "asrow",
        "ascolumn",
        "row",
        "column",
        "linsolve",
        "total",
        "mean",
        "length",
        "shape",
        "map",
    }
)


def binary_value(
    operator: str, left: MathValue, right: MathValue, node: Binary
) -> MathValue:
    """Apply scalar/algebraic/dotted arithmetic after validating operand shapes."""
    raise NotImplementedError


def structured_call(
    name: str, arguments: tuple[MathValue, ...], node: Call
) -> MathValue:
    """Apply a named constructor, reduction, selection, or linear-algebra operation."""
    raise NotImplementedError


def index_value(
    value: MathValue, indices: tuple[MathValue, ...], node: Index
) -> MathValue:
    """Select exact one-based coordinates, retaining the selected mathematical kind."""
    raise NotImplementedError


def map_scalars(
    value: MathValue, transform: Callable[[ScalarValue], ScalarValue]
) -> MathValue:
    """Map scalar leaves without flattening or changing container kinds/shapes."""
    raise NotImplementedError
