"""Render already sampled finite segments without pyplot or source execution."""

from __future__ import annotations

from io import BytesIO
from math import isfinite
from typing import TYPE_CHECKING, Any

from lemma_math.plot_data import PlotData

from .errors import HostError

if TYPE_CHECKING:
    from _typeshed import ReadableBuffer

MAX_IMAGE_BYTES = 8 * 1024 * 1024
MAX_RENDER_POINTS = 32768


class _BoundedImage(BytesIO):
    def write(self, data: ReadableBuffer) -> int:
        if self.tell() + memoryview(data).nbytes > MAX_IMAGE_BYTES:
            raise ValueError("Rendered image exceeds the output limit.")
        return super().write(data)


def render_plot(data: PlotData, image_format: str = "svg") -> bytes | HostError:
    """Render PNG/SVG bytes; display, filesystem paths and deadlines are host-owned."""
    if image_format not in {"png", "svg"}:
        return HostError(
            "Unsupported plot format.", "Choose a .png or .svg output path."
        )
    point_count = sum(len(part) for series in data.series for part in series.segments)
    if not point_count:
        return HostError(
            "No finite real samples are available to render; coverage is unknown.",
            "Check the real domain or choose a different finite interval.",
            data.source_span.start.line,
            data.source_span.start.column,
        )
    if (
        point_count > MAX_RENDER_POINTS
        or len(data.series) > 16
        or not all(
            isfinite(x) and isfinite(y)
            for series in data.series
            for part in series.segments
            for x, y in part
        )
        or not all(isfinite(bound) for bound in data.domain)
        or data.domain[0] >= data.domain[1]
        or len(data.variable) > 4096
        or any(len(series.label) > 4096 for series in data.series)
    ):
        return HostError(
            "Plot data exceeds the renderer limits.", "Use a smaller plot."
        )
    try:
        from matplotlib.backends.backend_agg import FigureCanvasAgg
        from matplotlib.backends.backend_svg import FigureCanvasSVG
        from matplotlib.figure import Figure
        from matplotlib.text import Text
    except ImportError:
        return HostError(
            "The optional Matplotlib renderer is not installed.",
            "From kernel/, run uv sync --extra plotting, then retry.",
        )
    try:
        figure = Figure(figsize=(8, 5), dpi=120, facecolor="white")
        axes = figure.add_subplot()
        axes.set_facecolor("white")
        axes.set_xlim(*data.domain)
        axes.set_xlabel(data.variable, usetex=False, parse_math=False)
        axes.set_ylabel("value", usetex=False, parse_math=False)
        axes.grid(visible=True, color="#d9dde3", linewidth=0.7)
        colors = ("#2864b4", "#c14f26", "#258054", "#8651a3", "#aa7a10", "#267b8c")
        handles: list[Any] = []
        labels: list[str] = []
        for index, series in enumerate(data.series):
            labeled = False
            for part in series.segments:
                if not part:
                    continue
                lines = axes.plot(
                    [point[0] for point in part],
                    [point[1] for point in part],
                    color=colors[index % len(colors)],
                    linewidth=1.7,
                    marker="." if len(part) == 1 else None,
                )
                if not labeled:
                    handles.append(lines[0])
                    labels.append(series.label)
                    labeled = True
        axes.legend(handles=handles, labels=labels, loc="best")
        if data.warnings:
            figure.text(
                0.12,
                0.02,
                "Sampling warnings: see the host summary.",
                fontsize=9,
                color="#8c4519",
                usetex=False,
                parse_math=False,
            )
        for artist in figure.findobj(match=Text):
            artist.set_usetex(False)
            artist.set_parse_math(False)
            artist.set_fontfamily("DejaVu Sans")
        output = _BoundedImage()
        canvas: Any
        if image_format == "png":
            canvas = FigureCanvasAgg(figure)
            canvas.print_png(output)
        else:
            canvas = FigureCanvasSVG(figure)
            canvas.print_svg(output, metadata={"Date": None})
        return output.getvalue()
    except Exception:
        return HostError(
            "The plot could not be rendered.",
            "Try a smaller plot or check the optional Matplotlib installation.",
            data.source_span.start.line,
            data.source_span.start.column,
        )
