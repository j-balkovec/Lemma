"""The visible plotting example also runs through the public semantic API."""

from pathlib import Path

from lemma_math import (
    ErrorResult,
    PlotData,
    PlotValue,
    Session,
    ValueResult,
    sample_plot,
)


def test_plotting_example_captures_and_samples_three_plots() -> None:
    source = (Path(__file__).parents[1] / "examples" / "plotting.txt").read_text()
    session = Session()
    plots = []
    for line, text in enumerate(source.splitlines(), 1):
        result = session.evaluate(text, line)
        assert not isinstance(result, ErrorResult), result
        if isinstance(result, ValueResult) and isinstance(result.value, PlotValue):
            plots.append(result.value)
    assert len(plots) == 3
    for plot in plots:
        data = sample_plot(plot)
        assert isinstance(data, PlotData), data
        assert all(series.segments for series in data.series)
