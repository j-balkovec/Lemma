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
from .values import FunctionValue, ScalarValue, SolutionValue, Value

__all__ = [
    "ErrorResult",
    "EvaluationResult",
    "FunctionValue",
    "MathError",
    "MathResult",
    "Result",
    "ScalarValue",
    "Session",
    "SolutionValue",
    "TextResult",
    "Value",
    "ValueResult",
]
