"""v0.11 phase 1: higher, mixed and vector derivatives."""

import pytest

from lemma_math import ErrorResult, Session, ValueResult
from lemma_tooling.execution import execute


def run(source: str) -> str:
    session = Session()
    lines = source.splitlines()
    for line in lines[:-1]:
        assert isinstance(session.evaluate(line), ValueResult), line
    result = session.evaluate(lines[-1])
    assert isinstance(result, ValueResult), result
    return result.presentation.text


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("Diff(x^3*y^2, x, y)", "6*x^2*y"),
        ("Diff(x^3*y^2, y, x)", "6*x^2*y"),
        ("Diff(x^3*y^2, x, 2)", "6*x*y^2"),
        ("Diff(x^3*y^2, x, 2, y)", "12*x*y"),
        ("Diff(x^3*y^2, x, 3, y, 2)", "12"),
        ("Diff(x^3*y^2, x, 1)", "3*x^2*y^2"),
        ("Diff(Diff(x^3*y^2, x), x)", "6*x*y^2"),
        ("n = 2\nDiff(x^n*n, n)", "n*x^n*Ln(x) + x^n"),
        ("Diff(Vector([x^2, x*y]), x, y)", "Vector([0, 1])"),
        ("f(x, y) = Diff(x^2*y^3, x, y)\nf(1, 2)", "24"),
        ("At(Diff(x^3*y, x, 2), x=1, y=2)", "12"),
    ],
)
def test_higher_and_mixed_orders_match_nested_diff(source: str, expected: str) -> None:
    assert run(source) == expected


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (
            "Gradient(x^3 - 3*x*y + y^3, [x, y])",
            "Vector([3*x^2 - 3*y, -3*x + 3*y^2])",
        ),
        ("Hessian(x^3 - 3*x*y + y^3, [x, y])", "Matrix([[6*x, -3], [-3, 6*y]])"),
        (
            "Jacobian([x^2*y, Sin(x*y)], [x, y])",
            "Matrix([[2*x*y, x^2], [y*Cos(x*y), x*Cos(x*y)]])",
        ),
        (
            "F(x, y) = Vector([x^2*y, Sin(x*y)])\nJacobian(F(x, y), [x, y])",
            "Matrix([[2*x*y, x^2], [y*Cos(x*y), x*Cos(x*y)]])",
        ),
        ("Gradient(x*y*z, [z, x])", "Vector([x*y, y*z])"),
        ("Hessian(x^2, [x])", "Matrix([[2]])"),
        ("Jacobian([x, y, x*y], [x, y])", "Matrix([[1, 0], [0, 1], [y, x]])"),
        (
            "f(x, y) = x^3 - 3*x*y + y^3\nH(x, y) = Hessian(f(x, y), [x, y])\nH(1, 1)",
            "Matrix([[6, -3], [-3, 6]])",
        ),
        (
            "f(x, y) = x^3 - 3*x*y + y^3\nAt(Gradient(f(x, y), [x, y]), x=1, y=1)",
            "Vector([0, 0])",
        ),
        ("x = 5\nGradient(x^2, [x])", "Vector([2*x])"),
    ],
)
def test_gradient_hessian_and_jacobian_shapes(source: str, expected: str) -> None:
    assert run(source) == expected


def test_vector_derivatives_render_latex() -> None:
    result = Session().evaluate("Hessian(x^3 - 3*x*y + y^3, [x, y])")
    assert isinstance(result, ValueResult)
    assert result.presentation.latex == (
        r"\left[\begin{matrix}6 x & -3\\-3 & 6 y\end{matrix}\right]"
    )


@pytest.mark.parametrize(
    ("source", "message"),
    [
        ("Diff(x^3, 2)", "positive integer literal"),
        ("Diff(x^3, x, 0)", "positive integer literal"),
        ("Diff(x^3, x, -1)", "positive integer literal"),
        ("Diff(x^3, x, 1.5)", "positive integer literal"),
        ("Diff(x^3, x, 65)", "limited to 64"),
        ("Diff(x^3, x, 2, 2)", "positive integer literal"),
        ("Diff(x^3)", "number of arguments"),
        ("Gradient(x, x)", "list of variable names"),
        ("Gradient(x, [])", "list of variable names"),
        ("Gradient(x, [x, 2])", "list of variable names"),
        ("Hessian(x, [x, x])", "Repeated variable"),
        ("Gradient(Vector([x, y]), [x, y])", "requires a scalar"),
        ("Hessian([x], [x])", "requires a scalar"),
        ("Jacobian(x, [x])", "flat list or vector"),
        ("Jacobian([[x]], [x])", "flat list or vector"),
        ("Jacobian([x], [pi])", "reserved"),
        ("Gradient(Piecewise(x, x > 0, 0), [x])", "piecewise"),
        ("Gradient(x)", "number of arguments"),
        ("Gradient = 2", "command"),
    ],
)
def test_invalid_orders_and_variable_lists_are_located(
    source: str, message: str
) -> None:
    result = Session().evaluate(source)
    assert isinstance(result, ErrorResult), result
    assert message in result.error.message
    assert result.error.column >= 1


def test_infoview_labels_vector_derivatives() -> None:
    lines = execute("Gradient(x^2, [x])\nH = Hessian(x^2, [x])\nJacobian([x], [x])")[
        "lines"
    ]
    assert [line["label"] for line in lines] == [
        "GRADIENT",
        "HESSIAN → H",
        "JACOBIAN",
    ]
