"""Lemma Math: mathematical values and evaluation, independent of any client."""

from .plot_data import PlotData, PlotGap, PlotSeries, SamplingPolicy
from .plotting import sample_plot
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
    PlotValue,
    ScalarValue,
    SolutionValue,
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
    "PlotData",
    "PlotGap",
    "PlotSeries",
    "PlotValue",
    "MathError",
    "MathResult",
    "Result",
    "ScalarValue",
    "SamplingPolicy",
    "Session",
    "SolutionValue",
    "TextResult",
    "Value",
    "ValueResult",
    "VectorValue",
    "sample_plot",
]
