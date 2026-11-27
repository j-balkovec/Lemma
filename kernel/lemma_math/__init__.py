"""Lemma Math: an ASCII language with a pure, session-scoped CAS interface."""

from .results import ErrorResult, MathError, MathResult, Result, TextResult
from .session import Session

__all__ = ["ErrorResult", "MathError", "MathResult", "Result", "Session", "TextResult"]
