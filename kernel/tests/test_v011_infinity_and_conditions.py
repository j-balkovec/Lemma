"""v0.11 phase 0: infinity and calculus results stated as Lemma values."""

import re

import pytest

from lemma_math import ErrorResult, Session, ValueResult
from lemma_math.values import CaseSplitValue, ConditionalValue, ScalarValue

RAW_SPELLINGS = re.compile(
    r"Piecewise|\boo\b|\bzoo\b|\bnan\b|Ne\(|Eq\(|Integral|AccumBounds|"
    r"\barg\b|\bre\(|\bim\(|polar_lift|exp_polar|\*\*|\blog\("
)


def value(session: Session, source: str) -> ValueResult:
    result = session.evaluate(source)
    assert isinstance(result, ValueResult), result
    return result


def text(source: str, session: Session | None = None) -> str:
    return value(session or Session(), source).presentation.text


def error(source: str, session: Session | None = None) -> str:
    result = (session or Session()).evaluate(source)
    assert isinstance(result, ErrorResult), result
    return result.error.message


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("infinity", "infinity"),
        ("-infinity", "-infinity"),
        ("∞", "infinity"),
        ("infinity > 10^100", "true"),
        ("Integrate(Exp(-2*x), x, 0, infinity)", "1/2"),
        ("Integrate Exp(-2*x) dx from 0 to infinity", "1/2"),
        ("Integrate(Exp(-x^2), x, -infinity, infinity)", "Sqrt(pi)"),
        ("Limit(Exp(-2*x), x, infinity)", "0"),
        ("Limit x->-infinity Exp(x)", "0"),
        ("Limit(1/x^2, x, 0)", "infinity"),
        ("Integrate(1/x, x, 1, infinity)", "infinity"),
        ("Sum((1/2)^k, k, 0, infinity)", "2"),
        (
            "Assuming(Limit(Exp(-a*x), x, infinity), positive(a))",
            "0 where positive(a)",
        ),
    ],
)
def test_infinity_is_a_canonical_constant(source: str, expected: str) -> None:
    assert text(source) == expected


def test_infinity_is_reserved_and_lookalikes_are_errors() -> None:
    assert error("infinity = 3") == "'infinity' is reserved."
    assert error("f(infinity) = 1") == "'infinity' is reserved."
    for lookalike in ("Infinity", "inf"):
        assert error(lookalike) == f"'{lookalike}' is not a Lemma name."
    assert error("oo + 1") == "'oo' is not a Lemma name."
    assert error("oo = 5") == "'oo' is not a Lemma name."
    assert error("infinity - infinity") == "The expression is undefined."


def test_convergent_integral_carries_a_predicate_requirement() -> None:
    session = Session()
    result = value(session, "I = Integrate(Exp(-a*x), x, 0, infinity)")
    assert isinstance(result.value, ConditionalValue)
    assert result.presentation.text == "I = 1/a where a > 0 (diverges for a <= 0)"
    assert result.presentation.latex == (
        r"I = \frac{1}{a}\quad\text{where } a > 0"
        r"\ \left(\text{diverges for}\ a \leq 0\right)"
    )
    assert text("At(I, a=2)", session) == "1/2"
    assert text("2*I", session) == "2/a where a > 0 (diverges for a <= 0)"
    assert (
        error("At(I, a=-1)", session)
        == "Assumption violated: a > 0 (diverges for a <= 0)."
    )
    assert error("At(I, a=1+i)", session) == (
        "Ordered comparisons require real operands."
    )
    assert (
        text("Assuming(Integrate(Exp(-a*x), x, 0, infinity), positive(a))")
        == "1/a where positive(a)"
    )


def test_real_line_conditions_are_isolated_and_certified() -> None:
    assert (
        text("Integrate(x^(-k), x, 1, infinity)")
        == "1/(k - 1) where k > 1 (diverges for k <= 1)"
    )
    assert text("Sum(1/k^p, k, 1, infinity)") == (
        "zeta(p) where p > 1 (no closed form is established otherwise)"
    )


def test_indefinite_power_integral_is_a_case_split() -> None:
    session = Session()
    result = value(session, "C = Integrate(x^k, x)")
    assert isinstance(result.value, CaseSplitValue)
    assert result.presentation.text == (
        "C = x^(k + 1)/(k + 1) where k != -1; Ln(x) where k == -1"
    )
    assert result.presentation.latex == (
        r"C = \begin{cases} \frac{x^{k + 1}}{k + 1} & \text{if } k \neq -1"
        r" \\ \log{\left(x \right)} & \text{if } k = -1 \end{cases}"
    )
    assert text("At(C, k=-1)", session) == "Ln(x)"
    assert text("At(C, k=2)", session) == "x^3/3"
    assert text("At(C, x=1)", session) == "1/(k + 1) where k != -1; 0 where k == -1"
    for consumer in ["C + 1", "Diff(C, x)", "Vector([C])", "Sin(C)"]:
        assert (
            error(consumer, session) == "This operation does not accept a case split."
        )
    value(session, "g(t) = C*t")
    assert error("g(2)", session) == "This operation does not accept a case split."


def test_case_split_substitution_can_leave_one_conditional_branch() -> None:
    session = Session()
    value(session, "J = Integrate(Exp(-a*x), x, 0, b)")
    assert text("J", session) == "1/a - Exp(-a*b)/a where a != 0; b where a == 0"
    assert text("At(J, a=0)", session) == "b"
    assert text("At(J, b=0)", session) == "0 where a != 0; 0 where a == 0"


def test_case_split_inside_a_collection_is_rejected() -> None:
    assert error("Integrate(Vector([x^k, x]), x)") == (
        "A case split cannot be an entry of a collection."
    )
    assert text("Integrate(Vector([Exp(-a*x), Exp(-2*x)]), x, 0, infinity)") == (
        "Vector([1/a, 1/2]) where a > 0 (diverges for a <= 0)"
    )


@pytest.mark.parametrize(
    ("source", "message"),
    [
        (
            "Limit(Exp(-a*x), x, infinity)",
            "The result depends on the sign of a parameter.",
        ),
        (
            "Integrate(1/(x^2+a), x, 0, infinity)",
            "The result's conditions cannot be stated in Lemma.",
        ),
        ("Integrate(Sin(x), x, 0, infinity)", "The operation does not converge."),
        ("Limit(Sin(x), x, infinity)", "The limit does not converge."),
    ],
)
def test_unstatable_calculus_results_are_located_errors(
    source: str, message: str
) -> None:
    result = Session().evaluate(source)
    assert isinstance(result, ErrorResult)
    assert result.error.message == message
    assert result.error.column > 1


def test_unevaluated_forms_print_in_lemma_syntax() -> None:
    assert text("Integrate(Exp(x^x), x)") == "Integrate(Exp(x^x), x)"
    assert text("At(Integrate(x^x+y, x, 0, 1), y=x)") == ("Integrate(t^t + x, t, 0, 1)")
    assert isinstance(value(Session(), "Sum(k^k, k, 1, n)").value, ScalarValue)


CORPUS = [
    "Integrate(Exp(-2*x), x, 0, infinity)",
    "Integrate(Exp(-a*x), x, 0, infinity)",
    "Integrate(Exp(-a*x), x, 0, b)",
    "Integrate(x^k, x)",
    "Integrate(x^(-k), x, 1, infinity)",
    "Integrate(Exp(-a*x)*Sin(x), x, 0, infinity)",
    "Integrate(Exp(x^x), x)",
    "Integrate(x^x, x, 0, 1)",
    "Integrate(1/x, x, 1, infinity)",
    "Integrate(Exp(-x^2), x, -infinity, infinity)",
    "Integrate(Sin(a*x)/x, x, 0, infinity)",
    "Integrate(x^a, x, 0, 1)",
    "Integrate(1/x, x)",
    "Integrate(Abs(x), x)",
    "Sum(1/k^p, k, 1, infinity)",
    "Sum(r^k, k, 0, infinity)",
    "Sum(k^k, k, 1, n)",
    "Limit(x^k, x, infinity)",
    "Limit(Sin(x)/x, x, 0)",
    "Limit(1/x^2, x, 0)",
    "Limit(-1/x^2, x, 0)",
    "Diff(Abs(x), x)",
    "Diff(x^k, x)",
    "infinity",
    "-infinity",
]


@pytest.mark.parametrize("source", CORPUS)
def test_calculus_results_never_show_raw_backend_spellings(source: str) -> None:
    result = Session().evaluate(source)
    if isinstance(result, ErrorResult):
        rendered = f"{result.error.message} {result.error.suggestion}"
    else:
        assert isinstance(result, ValueResult)
        rendered = f"{result.presentation.text}\n{result.presentation.latex}"
    assert not RAW_SPELLINGS.search(rendered), rendered
