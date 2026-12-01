"""Lemma Math: mathematical values and evaluation, independent of any client."""

from .results import (
    ErrorResult,
    EvaluationResult,
    MathError,
    MathResult,
    Result,
    TextResult,
    ValueResult,
)
from .session import Session
from .values import (
    BooleanValue,
    ConditionalValue,
    DomainAssumption,
    FunctionValue,
    ListValue,
    MatrixValue,
    ScalarValue,
    SolutionPoint,
    SolutionSetValue,
    Value,
    VectorValue,
)

__all__ = [
    "BooleanValue",
    "ConditionalValue",
    "DomainAssumption",
    "ErrorResult",
    "EvaluationResult",
    "FunctionValue",
    "ListValue",
    "MatrixValue",
    "MathError",
    "MathResult",
    "Result",
    "ScalarValue",
    "Session",
    "SolutionPoint",
    "SolutionSetValue",
    "TextResult",
    "Value",
    "ValueResult",
    "VectorValue",
]
