"""Immutable renderer-independent plot data and explicit sampling limits."""

from dataclasses import dataclass
from typing import Literal, TypeAlias

from .ast import Span

Point: TypeAlias = tuple[float, float]
Segment: TypeAlias = tuple[Point, ...]


@dataclass(frozen=True, slots=True)
class SamplingPolicy:
    """Deterministic sampling settings; validation occurs in sample_plot."""

    precision: int = 15
    initial_points: int = 65
    max_depth: int = 10
    max_evaluations: int = 4097
    max_total_evaluations: int = 16384
    max_curves: int = 16
    max_points: int = 32768
    absolute_tolerance: float = 1e-4
    relative_tolerance: float = 1e-3
    singularity_limit: int = 128


@dataclass(frozen=True, slots=True)
class PlotSeries:
    """A labeled curve split into finite real connected sample segments."""

    label: str
    segments: tuple[Segment, ...]


@dataclass(frozen=True, slots=True)
class PlotGap:
    """An excluded or unresolved interval in a one-based curve index."""

    curve: int
    lower: float
    upper: float
    reason: str


@dataclass(frozen=True, slots=True)
class PlotData:
    """A sampled approximation; coverage never certifies all function features."""

    variable: str
    domain: tuple[float, float]
    series: tuple[PlotSeries, ...]
    gaps: tuple[PlotGap, ...]
    warnings: tuple[str, ...]
    evaluations: int
    policy: SamplingPolicy
    coverage: Literal["sampled", "partial", "unknown"]
    source_span: Span
    document_id: str | None = None
    revision: str | None = None
