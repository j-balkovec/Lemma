"""Regression coverage for piecewise math presentation without evaluation."""

from lemma_math import MathResult, Session
from lemma_tooling.execution import execute


def math(session: Session, source: str) -> MathResult:
    result = session.eval_line(source)
    assert isinstance(result, MathResult), result
    return result


def test_piecewise_definition_and_composition_render_full_equations() -> None:
    session = Session()
    definition = math(session, "sgn(x)=piecewise(-1,x<0,0,x==0,1)")
    assert definition.latex == (
        r"\operatorname{sgn}\left(x\right) = "
        r"\begin{cases} -1 & x < 0 \\ 0 & x = 0 \\ 1 & \text{otherwise} \end{cases}"
    )
    nested = math(session, "n(x)=piecewise(piecewise(-1,x<0,0),x<=2,1)")
    assert nested.latex == (
        r"n\left(x\right) = \begin{cases} "
        r"\begin{cases} -1 & x < 0 \\ 0 & \text{otherwise} \end{cases} & x \le 2 "
        r"\\ 1 & \text{otherwise} \end{cases}"
    )
    composed = math(session, "g(x)=2*sgn(x)+1")
    assert composed.latex == (
        r"g\left(x\right) = "
        r"\left(2 \cdot \operatorname{sgn}\left(x\right)\right) + 1"
    )
    structured = math(session, "v(x)=vector([x,x^2])")
    assert structured.latex == (
        r"v\left(x\right) = \operatorname{vector}\left(\left[x, x^{2}\right]\right)"
    )
    math(session, "f(x)=x")
    assert math(session, "sgn(f(-4))").latex == "-1"
    expression = math(session, "2*sgn(x)+1")
    assert expression.latex == (
        r"2 \left(\begin{cases} -1 & \text{for}\: x < 0 \\"
        r"0 & \text{for}\: x = 0 \\1 & \text{otherwise} \end{cases}\right) + 1"
    )
    regular = math(session, "h(x)=2*x+1")
    assert regular.latex == r"h{\left(x \right)} = 2 x + 1"


def test_piecewise_value_and_worker_payload_preserve_latex() -> None:
    session = Session()
    value = math(session, "piecewise(-1,x<0,0,x==0,1)")
    assert value.latex == (
        r"\begin{cases} -1 & \text{for}\: x < 0 \\"
        r"0 & \text{for}\: x = 0 \\1 & \text{otherwise} \end{cases}"
    )
    lines = execute("sgn(x)=piecewise(-1,x<0,0,x==0,1)\nsgn(-4)")["lines"]
    assert lines[0]["latex"].startswith(
        r"\operatorname{sgn}\left(x\right) = \begin{cases}"
    )
    assert lines[0]["binding"]["latex"].endswith(r"1 & \text{otherwise} \end{cases}")
    assert lines[1]["text"] == "-1"


def test_rendering_a_definition_does_not_evaluate_its_branches() -> None:
    session = Session()
    definition = math(session, "safe(x)=piecewise(1/0,x>0,1)")
    assert r"\begin{cases}" in definition.latex
    assert math(session, "safe(-1)").text == "1"
