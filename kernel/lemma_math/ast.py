"""Immutable syntax values, independent of the computer algebra backend."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal, TypeAlias


@dataclass(frozen=True, slots=True)
class Position:
    """One-based source line and Python code-point column."""

    line: int
    column: int


@dataclass(frozen=True, slots=True)
class Span:
    """A half-open range in one-based original source code points."""

    start: Position
    end: Position


@dataclass(frozen=True, slots=True)
class Number:
    """An exact number in its original ASCII spelling."""

    text: str
    position: Position
    span: Span | None = field(default=None, compare=False)


@dataclass(frozen=True, slots=True)
class Name:
    """A whole identifier, never implicitly split into letters."""

    name: str
    position: Position
    span: Span | None = field(default=None, compare=False)


@dataclass(frozen=True, slots=True)
class Group:
    """Explicit parentheses retained to distinguish intentional grouping."""

    operand: Expr
    position: Position
    span: Span | None = field(default=None, compare=False)


@dataclass(frozen=True, slots=True)
class Negative:
    """Unary minus, with lower precedence than exponentiation."""

    operand: Expr
    position: Position
    span: Span | None = field(default=None, compare=False)


BinaryOperator: TypeAlias = Literal[
    "+", "-", "*", "/", "^", "@", ".+", ".-", ".*", "./", ".^"
]


@dataclass(frozen=True, slots=True)
class Binary:
    """An arithmetic operation, including implicit multiplication."""

    operator: BinaryOperator
    left: Expr
    right: Expr
    position: Position
    span: Span | None = field(default=None, compare=False)


@dataclass(frozen=True, slots=True)
class Call:
    """A named function call, optionally differentiated using primes."""

    name: str
    arguments: tuple[Expr, ...]
    primes: int
    argument_source: str
    position: Position
    span: Span | None = field(default=None, compare=False)


@dataclass(frozen=True, slots=True)
class FunctionReference:
    """A reusable derivative function, such as f' without arguments."""

    name: str
    primes: int
    position: Position
    span: Span | None = field(default=None, compare=False)


@dataclass(frozen=True, slots=True)
class OperationExpr:
    """A mathematical operation that composes inside another expression."""

    operation: Operation
    position: Position
    span: Span | None = field(default=None, compare=False)


@dataclass(frozen=True, slots=True)
class Binding:
    """One named replacement with an unevaluated right-hand side."""

    target: Name
    expression: Expr


@dataclass(frozen=True, slots=True)
class Substitute:
    """Simultaneous replacements from explicit bindings and solution values."""

    expression: Expr
    bindings: tuple[Binding, ...]
    position: Position
    span: Span | None = field(default=None, compare=False)
    sources: tuple[Expr, ...] = ()


@dataclass(frozen=True, slots=True)
class ListLiteral:
    """An immutable generic list literal, including nested or ragged lists."""

    elements: tuple[Expr, ...]
    position: Position
    span: Span | None = field(default=None, compare=False)


@dataclass(frozen=True, slots=True)
class Index:
    """Postfix exact one-based indexing into a mathematical collection."""

    base: Expr
    indices: tuple[Expr, ...]
    position: Position
    span: Span | None = field(default=None, compare=False)


ComparisonOperator: TypeAlias = Literal["==", "!=", "<", "<=", ">", ">="]


@dataclass(frozen=True, slots=True)
class BooleanLiteral:
    """An explicit truth literal, independent of numeric scalar syntax."""

    value: bool
    position: Position
    span: Span | None = field(default=None, compare=False)


@dataclass(frozen=True, slots=True)
class Comparison:
    """A mathematical relation between two scalar expressions."""

    operator: ComparisonOperator
    left: Expr
    right: Expr
    position: Position
    span: Span | None = field(default=None, compare=False)


@dataclass(frozen=True, slots=True)
class Logical:
    """An ordered, short-circuiting Boolean conjunction or disjunction."""

    operator: Literal["and", "or"]
    left: Expr
    right: Expr
    position: Position
    span: Span | None = field(default=None, compare=False)


@dataclass(frozen=True, slots=True)
class LogicalNot:
    """Negation of a predicate, including an unresolved one."""

    operand: Expr
    position: Position
    span: Span | None = field(default=None, compare=False)


@dataclass(frozen=True, slots=True)
class PiecewiseExpr:
    """Ordered scalar branches with conditions and an explicit final fallback."""

    branches: tuple[tuple[Expr, Expr], ...]
    fallback: Expr
    position: Position
    span: Span | None = field(default=None, compare=False)


AssumptionProperty: TypeAlias = Literal["real", "positive", "negative", "integer"]


@dataclass(frozen=True, slots=True)
class AssumptionDeclaration:
    """A contextual property declaration for one locally refined scalar name."""

    property: AssumptionProperty
    target: Name


@dataclass(frozen=True, slots=True)
class AssumingExpr:
    """An expression evaluated with explicit, lexically scoped domain facts."""

    expression: Expr
    declarations: tuple[AssumptionDeclaration, ...]
    position: Position
    span: Span | None = field(default=None, compare=False)


Expr: TypeAlias = (
    Number
    | Name
    | Group
    | Negative
    | Binary
    | Call
    | FunctionReference
    | OperationExpr
    | Substitute
    | ListLiteral
    | Index
    | BooleanLiteral
    | Comparison
    | Logical
    | LogicalNot
    | PiecewiseExpr
    | AssumingExpr
)


@dataclass(frozen=True, slots=True)
class Empty:
    """A blank or comment-only line."""


@dataclass(frozen=True, slots=True)
class Evaluate:
    """An expression requested for display."""

    expression: Expr


@dataclass(frozen=True, slots=True)
class ValueDefinition:
    """A name bound to the current value of an expression."""

    target: Name
    expression: Expr


@dataclass(frozen=True, slots=True)
class FunctionDefinition:
    """A function with distinct local parameters."""

    target: Name
    parameters: tuple[Name, ...]
    body: Expr


@dataclass(frozen=True, slots=True)
class Bounds:
    """An inclusive lower/upper pair, with no half-specified state."""

    lower: Expr
    upper: Expr


@dataclass(frozen=True, slots=True)
class Integral:
    """An integral with an explicit variable and optional definite bounds."""

    expression: Expr
    variable: Name
    bounds: Bounds | None = None


@dataclass(frozen=True, slots=True)
class Derivative:
    """A first derivative or partial derivative with respect to one variable."""

    expression: Expr
    variable: Name


@dataclass(frozen=True, slots=True)
class Limit:
    """A two-sided finite limit, or an approach to positive/negative infinity."""

    expression: Expr
    variable: Name
    point: Expr


@dataclass(frozen=True, slots=True)
class Transform:
    """A symbolic transformation or bounded-precision numeric approximation."""

    operation: TransformOperator
    expression: Expr
    precision: int | None = None


@dataclass(frozen=True, slots=True)
class Summation:
    """A sum over an explicitly bound index and inclusive endpoints."""

    expression: Expr
    variable: Name
    bounds: Bounds


@dataclass(frozen=True, slots=True)
class RootBracket:
    """Certified exact bisection of a bounded polynomial over rational bounds."""

    expression: Expr
    variable: Name
    bounds: Bounds
    steps: int


@dataclass(frozen=True, slots=True)
class SolveVariable:
    """A local solve variable, optionally restricted by a domain declaration."""

    name: Name
    property: AssumptionProperty | None = None


@dataclass(frozen=True, slots=True)
class Solve:
    """Equations (each lhs == rhs) solved for listed or inferred variables."""

    equations: tuple[tuple[Expr, Expr], ...]
    variables: tuple[SolveVariable, ...]
    position: Position


@dataclass(frozen=True, slots=True)
class DSolve:
    """One ODE and initial conditions (each lhs == rhs) for an unknown y(t)."""

    equations: tuple[tuple[Expr, Expr], ...]
    function: Name
    variable: Name
    position: Position


VectorDerivativeKind: TypeAlias = Literal["gradient", "hessian", "jacobian"]


@dataclass(frozen=True, slots=True)
class VectorDerivative:
    """A gradient, Hessian or Jacobian over an explicit list of local variables."""

    kind: VectorDerivativeKind
    expression: Expr
    variables: tuple[Name, ...]


TransformOperator: TypeAlias = Literal["simplify", "expand", "factor", "approx"]
Operation: TypeAlias = (
    Integral
    | Derivative
    | Limit
    | Transform
    | Summation
    | RootBracket
    | VectorDerivative
    | Solve
    | DSolve
)
Statement: TypeAlias = (
    Empty | Evaluate | ValueDefinition | FunctionDefinition | Operation
)
