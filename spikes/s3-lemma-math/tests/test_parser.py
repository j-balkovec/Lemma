"""Parser behavior the acceptance criteria depend on (precedence, implicit mul)."""

import pytest
import sympy as sp

from lemma_math import Session

x, y = sp.symbols("x y")


@pytest.mark.parametrize(
    "src,expected",
    [
        ("2x", 2 * x),
        ("x^2 sin(x)", x**2 * sp.sin(x)),
        ("2(x+1)", 2 * (x + 1)),
        ("x y", x * y),
        ("2^3^2", sp.Integer(2) ** 9),  # right associative
        ("-x^2", -(x**2)),  # unary minus binds looser than ^
        ("1/3", sp.Rational(1, 3)),  # exact by default
        ("2x/4", x / 2),
        ("1 - 2 - 3", sp.Integer(-4)),  # left associative
        ("3.5", sp.Rational(7, 2)),
    ],
)
def test_expression(src, expected):
    r = Session().run(src)[0]
    assert r.ok, r.error
    assert sp.simplify(r.value - expected) == 0


def test_value_definition_is_substituted():
    r = Session().run("a = 3\nf(x) = x^2 + a x\nf(2)")[-1]
    assert r.ok, r.error
    assert r.value == 10


def test_second_derivative():
    r = Session().run("f(x) = x^3\nf''(x)")[-1]
    assert r.value == 6 * x


def test_multi_letter_name_is_one_symbol():
    r = Session().run("velocity")[0]
    assert r.value == sp.Symbol("velocity")


def test_adjacent_paren_on_non_function_is_an_error_with_suggestion():
    r = Session().run("a = 3\na(x+1)")[-1]
    assert not r.ok
    assert "a (x+1)" in r.error.message or "a*(x+1)" in r.error.message


def test_comment_line_and_trailing_comment():
    rs = Session().run("# just a note\n2x # trailing")
    assert rs[0].ok and rs[0].value is None
    assert rs[1].value == 2 * x
