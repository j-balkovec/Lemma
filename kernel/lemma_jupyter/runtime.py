"""Session-owned notebook state and bounded rich results, independent of Jupyter."""

from base64 import b64encode
from dataclasses import dataclass
from hashlib import sha256
from typing import Any

from lemma_host import HostError, render_plot
from lemma_math import (
    ErrorResult,
    FunctionValue,
    MathError,
    PlotValue,
    Session,
    ValueResult,
    sample_plot,
)
from lemma_math.ast import FunctionDefinition, ValueDefinition
from lemma_math.parser import parse_line
from lemma_tooling.catalog import HelpEntry, load_catalog

from .presentation import display_bundle, display_options
from .version import HOST_VERSION

MAX_SOURCE_BYTES = 1024 * 1024
MAX_OUTPUT_BYTES = 24 * 1024 * 1024
MAX_PLOTS = 16


@dataclass(frozen=True, slots=True)
class CellResult:
    """Completed presentations plus an optional first failure; earlier state is kept."""

    outputs: tuple[dict[str, Any], ...]
    error: MathError | None


class CellExecutor:
    """Own one kernel's bindings; calls execute source only when explicitly requested."""

    def __init__(self) -> None:
        self.session = Session()
        self.catalog = load_catalog()
        self.symbols: dict[str, HelpEntry] = {}

    def entries(self) -> tuple[HelpEntry, ...]:
        """Return executed definitions in preference to same-named builtin help."""
        return (
            *tuple(entry for entry in self.catalog if entry.name not in self.symbols),
            *self.symbols.values(),
        )

    def execute(
        self, source: str, *, silent: bool = False, cell_id: str | None = None
    ) -> CellResult:
        """Evaluate lines in execution order and stop at the first language/host error."""
        if (
            len(source) > MAX_SOURCE_BYTES
            or len(source.encode("utf-8")) > MAX_SOURCE_BYTES
            or source.count("\n") >= 10000
        ):
            return CellResult(
                (),
                MathError(
                    "The cell exceeds the source limit.",
                    1,
                    1,
                    "Use at most 1 MiB and fewer than 10000 lines per cell.",
                ),
            )
        options = display_options(source)
        if isinstance(options, MathError):
            return CellResult((), options)
        revision = sha256(source.encode("utf-8")).hexdigest()
        outputs: list[dict[str, Any]] = []
        total_bytes = 0
        plots = 0
        for line, text in enumerate(source.split("\n"), 1):
            result = self.session.evaluate(
                text.removesuffix("\r"), line, document_id=cell_id, revision=revision
            )
            if isinstance(result, ErrorResult):
                return CellResult(tuple(outputs), result.error)
            if not isinstance(result, ValueResult):
                continue
            statement = parse_line(text.removesuffix("\r"), line)
            if isinstance(statement, (ValueDefinition, FunctionDefinition)):
                name = statement.target.name
                parameters = (
                    result.value.parameters
                    if isinstance(result.value, FunctionValue)
                    else ()
                )
                signature = f"{name}({', '.join(parameters)})" if parameters else name
                self.symbols[name] = HelpEntry(
                    name,
                    signature,
                    parameters,
                    "Defined in an executed Lemma cell; captured eagerly.",
                    signature,
                    "function"
                    if isinstance(result.value, FunctionValue)
                    else "variable",
                )
            if silent:
                continue
            encoded_image: str | None = None
            warnings: tuple[str, ...] = ()
            if isinstance(result.value, PlotValue):
                plots += 1
                if plots > MAX_PLOTS:
                    return CellResult(
                        tuple(outputs),
                        MathError(
                            "The cell contains too many plots.",
                            line,
                            1,
                            "Use at most 16 plots per cell.",
                        ),
                    )
                data = sample_plot(result.value)
                if isinstance(data, ErrorResult):
                    return CellResult(tuple(outputs), data.error)
                image = render_plot(data, "png")
                if isinstance(image, HostError):
                    return CellResult(
                        tuple(outputs),
                        MathError(
                            image.message,
                            image.line or line,
                            image.column or 1,
                            image.suggestion,
                        ),
                    )
                encoded_image = b64encode(image).decode("ascii")
                warnings = data.warnings
            bundle = display_bundle(
                result.presentation.text,
                result.presentation.latex,
                result.value.kind,
                options,
                name=statement.target.name
                if isinstance(statement, (ValueDefinition, FunctionDefinition))
                else None,
                image=encoded_image,
                function_source=text.split("#", 1)[0].strip()
                if isinstance(statement, (ValueDefinition, FunctionDefinition))
                else None,
            )
            total_bytes += sum(len(value.encode("utf-8")) for value in bundle.values())
            if total_bytes > MAX_OUTPUT_BYTES:
                return CellResult(
                    tuple(outputs),
                    MathError(
                        "The cell exceeded the output limit.",
                        line,
                        1,
                        "Use fewer or smaller mathematical results and plots.",
                    ),
                )
            outputs.append(
                {
                    "data": bundle,
                    "metadata": {
                        "lemma": {
                            "line": line,
                            "kind": result.value.kind,
                            "document_id": cell_id,
                            "revision": revision,
                            "host_version": HOST_VERSION,
                            "display": options.mode,
                        }
                    },
                }
            )
            for warning in warnings:
                outputs.append(
                    {"stream": "stderr", "text": f"Line {line}: {warning}\n"}
                )
        return CellResult(tuple(outputs), None)
