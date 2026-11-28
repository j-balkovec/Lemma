"""Optional host-owned plotting, process isolation and image export for Lemma."""

from .errors import HostError
from .process import ProgramOutput, RenderedPlot, run_program
from .rendering import render_plot

__all__ = ["HostError", "ProgramOutput", "RenderedPlot", "render_plot", "run_program"]
