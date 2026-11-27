"""Evaluate parsed Lemma Math lines against SymPy. All state lives on a Session."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import sympy as sp

from .errors import LemmaError
from .parser import (
    BinOp,
    Call,
    Empty,
    Evaluate,
    Expr,
    FuncDef,
    Integrate,
    Name,
    Neg,
    Num,
    Solve,
    ValueDef,
    parse_line,
)

_T = sp.Dummy("t")
BUILTINS: dict[str, Any] = {
    "sin": sp.sin, "cos": sp.cos, "tan": sp.tan,
    "asin": sp.asin, "acos": sp.acos, "atan": sp.atan,
    "exp": sp.exp, "ln": sp.log, "log": sp.log,
    "sqrt": sp.sqrt, "abs": sp.Abs,
}  # fmt: skip
CONSTANTS = {"pi": sp.pi, "e": sp.E, "i": sp.I, "inf": sp.oo}


@dataclass(frozen=True, slots=True)
class Function:
    params: tuple[sp.Symbol, ...]
    body: sp.Expr


@dataclass(slots=True)
class Result:
    ok: bool
    value: Any = None  # SymPy object, list of solutions, or None
    text: str = ""
    latex: str = ""
    error: LemmaError | None = None


@dataclass
class Session:
    """One document's worth of definitions. Later definitions shadow earlier ones."""

    env: dict[str, sp.Expr | Function] = field(default_factory=dict)

    def run(self, text: str) -> list[Result]:
        return [self.eval_line(src, n) for n, src in enumerate(text.split("\n"), start=1)]

    def eval_line(self, src: str, line: int = 1) -> Result:
        try:
            return self._eval(parse_line(src, line))
        except LemmaError as err:
            return Result(ok=False, error=err)
        except Exception as exc:  # errors are values, never crashes (AGENTS.md)
            return Result(ok=False, error=LemmaError(f"could not evaluate: {exc}", line, 1))

    # -- statements

    def _eval(self, stmt) -> Result:
        match stmt:
            case Empty():
                return Result(ok=True)
            case Evaluate(expr):
                return _value(self.expr(expr, self.env))
            case ValueDef(name, expr):
                val = self.expr(expr, self.env)
                self.env[name] = val
                return Result(ok=True, value=val, text=f"{name} = {sp.sstr(val)}",
                              latex=f"{_tex_name(name)} = {sp.latex(val)}")
            case FuncDef(name, params, body):
                syms = tuple(sp.Symbol(p) for p in params)
                local = {k: v for k, v in self.env.items() if k not in params}
                fn = Function(syms, self.expr(body, local))
                self.env[name] = fn
                head = f"{name}({', '.join(params)})"
                tex_head = f"{_tex_name(name)}{{\\left({', '.join(sp.latex(s) for s in syms)} \\right)}}"
                return Result(ok=True, value=fn.body, text=f"{head} = {sp.sstr(fn.body)}",
                              latex=f"{tex_head} = {sp.latex(fn.body)}")
            case Integrate(expr, var):
                return _value(sp.integrate(self.expr(expr, self.env), sp.Symbol(var)))
            case Solve(lhs, rhs, var, pos):
                return self.solve(lhs, rhs, var, pos)
        raise AssertionError(stmt)

    def solve(self, lhs: Expr, rhs: Expr, var: str | None, pos: tuple[int, int]) -> Result:
        eq = self.expr(lhs, self.env) - self.expr(rhs, self.env)
        if var is None:
            free = sorted(eq.free_symbols, key=str)
            if len(free) != 1:
                names = ", ".join(map(str, free)) or "none"
                raise LemmaError(f"say which variable to solve for (free symbols: {names}); add 'for x'", *pos)
            sym = free[0]
        else:
            sym = sp.Symbol(var)
        sols = sorted(sp.solve(eq, sym), key=sp.default_sort_key)
        if not sols:
            return Result(ok=True, value=[], text="no solution", latex="\\text{no solution}")
        lhs_tex = sp.latex(sym)
        return Result(
            ok=True,
            value=sols,
            text=", ".join(f"{sym} = {sp.sstr(s)}" for s in sols),
            latex=", \\quad ".join(f"{lhs_tex} = {sp.latex(s)}" for s in sols),
        )

    # -- expressions

    def expr(self, node: Expr, env: dict) -> sp.Expr:
        match node:
            case Num(text):
                return sp.Rational(text)  # exact by default: 3.14 -> 157/50
            case Neg(operand):
                return -self.expr(operand, env)
            case BinOp(op, left, right):
                a, b = self.expr(left, env), self.expr(right, env)
                match op:
                    case "+": return a + b
                    case "-": return a - b
                    case "*": return a * b
                    case "/": return a / b
                    case "^": return a**b
            case Name(name, pos):
                if name in env:
                    val = env[name]
                    if isinstance(val, Function):
                        raise LemmaError(f"'{name}' is a function; call it like {name}(x)", *pos)
                    return val
                if name in BUILTINS:
                    raise LemmaError(f"'{name}' is a function; call it like {name}(x)", *pos)
                return CONSTANTS.get(name, sp.Symbol(name))
            case Call():
                return self.call(node, env)
        raise AssertionError(node)

    def call(self, node: Call, env: dict) -> sp.Expr:
        fn = env.get(node.name)
        if isinstance(fn, Function):
            params, body = fn.params, fn.body
        elif node.name not in env and node.name in BUILTINS:
            params, body = (_T,), BUILTINS[node.name](_T)
        else:
            what = "is not a function" if node.name in env or node.name in CONSTANTS else "is not defined"
            raise LemmaError(
                f"'{node.name}' {what}; for multiplication write "
                f"'{node.name} {node.args_src}' or '{node.name}*{node.args_src}'",
                *node.pos,
            )
        if len(node.args) != len(params):
            raise LemmaError(
                f"'{node.name}' takes {len(params)} argument(s), got {len(node.args)}", *node.pos
            )
        if node.primes:
            if len(params) != 1:
                raise LemmaError(f"{node.name}' needs a one-variable function; use d/dx for partials", *node.pos)
            body = sp.diff(body, params[0], node.primes)
        args = [self.expr(a, env) for a in node.args]
        return body.xreplace(dict(zip(params, args)))


def _value(val: sp.Expr) -> Result:
    return Result(ok=True, value=val, text=sp.sstr(val), latex=sp.latex(val))


def _tex_name(name: str) -> str:
    return sp.latex(sp.Symbol(name))
