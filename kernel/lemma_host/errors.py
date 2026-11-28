"""Host diagnostics stay distinct from mathematical evaluation results."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class HostError:
    """A controlled host failure, optionally located in the original program."""

    message: str
    suggestion: str
    line: int | None = None
    column: int | None = None
