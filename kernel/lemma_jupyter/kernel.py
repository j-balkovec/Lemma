"""Standard Jupyter messages backed exclusively by Lemma's public Session API."""

from typing import TYPE_CHECKING, Any

from lemma_tooling.intelligence import completion_matches, word_at

from .runtime import CellExecutor
from .version import HOST_VERSION

if TYPE_CHECKING:

    class _KernelBase:
        """Typed facade for ipykernel's untyped, optional host boundary."""

        execution_count: int
        iopub_socket: Any

        def __init__(self, **kwargs: Any) -> None: ...
        def send_response(
            self, socket: Any, message_type: str, content: dict[str, Any]
        ) -> None: ...
else:
    from ipykernel.kernelbase import Kernel as _KernelBase


class LemmaKernel(_KernelBase):
    """A dedicated mathematical kernel; no Python shell, magics or source eval."""

    implementation = "lemma-math"
    implementation_version = HOST_VERSION
    language = "lemma"
    language_version = "0.6.0"
    language_info = {
        "name": "lemma",
        "version": "0.6.0",
        "mimetype": "text/x-lemma",
        "file_extension": ".lemma",
        "pygments_lexer": "text",
    }
    banner = f"Lemma Math v0.6 — notebook host {HOST_VERSION}, backed by SymPy."

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.executor = CellExecutor()

    async def do_execute(
        self,
        code: str,
        silent: bool,
        store_history: bool = True,
        user_expressions: dict[str, str] | None = None,
        allow_stdin: bool = False,
        *,
        cell_meta: dict[str, Any] | None = None,
        cell_id: str | None = None,
    ) -> dict[str, Any]:
        """Run one cell, publish every mathematical line and return a typed failure."""
        try:
            result = self.executor.execute(code, silent=silent, cell_id=cell_id)
        except KeyboardInterrupt:
            return self._error(
                "KeyboardInterrupt",
                "Cell execution interrupted; earlier completed definitions remain.",
                silent,
            )
        except Exception:
            return self._error(
                "LemmaError",
                "The cell could not be evaluated. Check the expression and host installation.",
                silent,
            )
        if not silent:
            for output in result.outputs:
                if "stream" in output:
                    self._publish(
                        "stream",
                        {"name": output["stream"], "text": output["text"]},
                    )
                else:
                    self._publish("display_data", output)
        if result.error is not None:
            error = result.error
            return self._error(
                "LemmaError",
                f"Line {error.line}, column {error.column}: {error.message}\nSuggestion: {error.suggestion}",
                silent,
            )
        unsupported = {
            name: {
                "status": "error",
                "ename": "UnsupportedOperation",
                "evalue": "Python user expressions are not supported by the Lemma kernel.",
                "traceback": [],
            }
            for name in (user_expressions or {})
        }
        return {
            "status": "ok",
            "execution_count": self.execution_count,
            "payload": [],
            "user_expressions": unsupported,
        }

    def _error(self, name: str, message: str, silent: bool) -> dict[str, Any]:
        content = {"ename": name, "evalue": message, "traceback": [message]}
        if not silent:
            self._publish("error", content)
        return {"status": "error", "execution_count": self.execution_count, **content}

    def _publish(self, message_type: str, content: dict[str, Any]) -> None:
        """Keep ipykernel's untyped publication API at one host-only boundary."""
        self.send_response(self.iopub_socket, message_type, content)

    async def do_complete(self, code: str, cursor_pos: int) -> dict[str, Any]:
        """Complete builtin names and actual executed state, never evaluate queries."""
        matches, start = completion_matches(code, cursor_pos, self.executor.entries())
        return {
            "status": "ok",
            "matches": matches,
            "cursor_start": start,
            "cursor_end": cursor_pos,
            "metadata": {},
        }

    async def do_inspect(
        self,
        code: str,
        cursor_pos: int,
        detail_level: int = 0,
        omit_sections: tuple[str, ...] = (),
    ) -> dict[str, Any]:
        """Inspect the help catalog or executed definition metadata."""
        word, _, _ = word_at(code, cursor_pos)
        entry = next(
            (entry for entry in self.executor.entries() if entry.name == word), None
        )
        return {
            "status": "ok",
            "found": entry is not None,
            "data": {}
            if entry is None
            else {"text/plain": f"{entry.signature}\n{entry.description}"},
            "metadata": {},
        }

    async def do_is_complete(self, code: str) -> dict[str, str]:
        """Every cell can be submitted; incomplete lines receive normal diagnostics."""
        return {"status": "complete"}
