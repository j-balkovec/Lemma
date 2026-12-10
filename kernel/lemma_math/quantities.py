"""Bounded exact SI quantities and contextual multiplicative unit syntax."""

from collections.abc import Mapping
from types import MappingProxyType
from typing import NoReturn

import sympy as sp

from .ast import Binary, Expr, Group, Name, Negative, Number
from .errors import fail
from .values import QuantityValue, ScalarValue

Dimensions = tuple[int, int, int]
UNITS: Mapping[str, tuple[sp.Rational, Dimensions]] = MappingProxyType(
    {
        "one": (sp.Rational(1), (0, 0, 0)),
        "meter": (sp.Rational(1), (1, 0, 0)),
        "kilometer": (sp.Rational(1000), (1, 0, 0)),
        "centimeter": (sp.Rational(1, 100), (1, 0, 0)),
        "kilogram": (sp.Rational(1), (0, 1, 0)),
        "gram": (sp.Rational(1, 1000), (0, 1, 0)),
        "second": (sp.Rational(1), (0, 0, 1)),
        "minute": (sp.Rational(60), (0, 0, 1)),
        "hour": (sp.Rational(3600), (0, 0, 1)),
    }
)


def _error(node: Expr, message: str, suggestion: str) -> NoReturn:
    fail(message, node.position, suggestion, span=node.span)


def _bounded(value: sp.Rational, node: Expr) -> sp.Rational:
    if int(value.p).bit_length() + int(value.q).bit_length() > 4096:
        _error(
            node,
            "Quantity magnitude exceeds the size limit.",
            "Use smaller exact rational values.",
        )
    return value


def _dimensions(values: tuple[int, ...], node: Expr) -> Dimensions:
    if len(values) != 3 or any(abs(value) > 16 for value in values):
        _error(
            node,
            "Quantity dimension exceeds the exponent limit.",
            "Keep each dimension exponent between -16 and 16.",
        )
    return values[0], values[1], values[2]


def unit(node: Expr) -> tuple[sp.Rational, Dimensions]:
    """Interpret unit syntax locally without consulting user bindings."""
    remaining = 128

    def parse(expression: Expr) -> tuple[sp.Rational, Dimensions]:
        nonlocal remaining
        remaining -= 1
        if remaining < 0:
            _error(
                expression,
                "Unit expression is too large.",
                "Use at most 128 unit syntax nodes.",
            )
        if isinstance(expression, Group):
            return parse(expression.operand)
        if isinstance(expression, Name) and expression.name in UNITS:
            return UNITS[expression.name]
        if isinstance(expression, Binary) and expression.operator in {"*", "/"}:
            left_factor, left = parse(expression.left)
            right_factor, right = parse(expression.right)
            sign = 1 if expression.operator == "*" else -1
            dims = _dimensions(
                tuple(a + sign * b for a, b in zip(left, right, strict=True)),
                expression,
            )
            factor = (
                left_factor * right_factor if sign == 1 else left_factor / right_factor
            )
            return _bounded(factor, expression), dims
        if isinstance(expression, Binary) and expression.operator == "^":
            factor, dims = parse(expression.left)
            power = expression.right
            while isinstance(power, Group):
                remaining -= 1
                if remaining < 0:
                    _error(
                        power,
                        "Unit expression is too large.",
                        "Use at most 128 unit syntax nodes.",
                    )
                power = power.operand
            sign = 1
            if isinstance(power, Negative):
                remaining -= 1
                sign, power = -1, power.operand
            remaining -= 1
            if remaining < 0:
                _error(
                    power,
                    "Unit expression is too large.",
                    "Use at most 128 unit syntax nodes.",
                )
            if (
                not isinstance(power, Number)
                or not power.text.isascii()
                or not power.text.isdecimal()
                or len(power.text) > 2
                or int(power.text) > 16
            ):
                _error(
                    expression,
                    "Invalid unit exponent.",
                    "Use a literal integer between -16 and 16.",
                )
            exponent = sign * int(power.text)
            result = _dimensions(tuple(value * exponent for value in dims), expression)
            return _bounded(factor**exponent, expression), result
        _error(
            expression,
            "Unknown or invalid unit expression.",
            "Use meter, kilometer, centimeter, second, minute, hour, kilogram, gram or one.",
        )

    return parse(node)


def exact(value: ScalarValue, node: Expr) -> sp.Rational:
    """Require a stored exact rational scalar."""
    if not isinstance(value._expression, sp.Rational):
        _error(
            node,
            "A quantity requires an exact rational scalar.",
            "Use an unconditional finite exact rational value.",
        )
    return _bounded(value._expression, node)


def make(
    magnitude: sp.Rational, dims: Dimensions, node: Expr
) -> ScalarValue | QuantityValue:
    magnitude = _bounded(magnitude, node)
    dims = _dimensions(dims, node)
    return QuantityValue(magnitude, dims) if any(dims) else ScalarValue(magnitude)


def arithmetic(
    operator: str,
    left: ScalarValue | QuantityValue,
    right: ScalarValue | QuantityValue,
    node: Expr,
) -> ScalarValue | QuantityValue:
    """Apply audited dimensional operations; reject all implicit unit loss."""
    a = left.magnitude if isinstance(left, QuantityValue) else exact(left, node)
    b = right.magnitude if isinstance(right, QuantityValue) else exact(right, node)
    da = left.dimensions if isinstance(left, QuantityValue) else (0, 0, 0)
    db = right.dimensions if isinstance(right, QuantityValue) else (0, 0, 0)
    if operator in {"+", "-"}:
        if da != db:
            _error(
                node,
                "Quantity dimensions do not match.",
                "Add or subtract quantities with the same dimensions.",
            )
        return make(a + b if operator == "+" else a - b, da, node)
    if (
        operator == "^"
        and isinstance(left, QuantityValue)
        and isinstance(right, ScalarValue)
    ):
        if not isinstance(b, sp.Integer) or abs(b) > 16:
            _error(
                node,
                "Invalid quantity exponent.",
                "Use an exact integer from -16 to 16.",
            )
        if a == 0 and b < 0:
            _error(
                node,
                "Division by zero.",
                "Use a nonzero quantity for a negative power.",
            )
        dims = _dimensions(tuple(value * int(b) for value in da), node)
        return make(a ** int(b), dims, node)
    if operator in {"*", "/"}:
        if operator == "/" and b == 0:
            _error(node, "Division by zero.", "Use a nonzero divisor.")
        sign = 1 if operator == "*" else -1
        dims = _dimensions(
            tuple(x + sign * y for x, y in zip(da, db, strict=True)), node
        )
        return make(a * b if sign == 1 else a / b, dims, node)
    _error(
        node,
        "This operation does not support quantities.",
        "Use dimensional +, -, *, /, or an integer power.",
    )


def unit_text(dims: Dimensions) -> str:
    """Return canonical parseable SI units for a nonzero dimension vector."""
    return "*".join(
        name
        if exponent == 1
        else f"{name}^({exponent})"
        if exponent < 0
        else f"{name}^{exponent}"
        for name, exponent in zip(("meter", "kilogram", "second"), dims, strict=True)
        if exponent
    )
