"""Fixed isolated-interpreter entry point for the editor's bundled Python host."""

import importlib
import re
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))


def load_backend() -> dict[str, str]:
    """Select one complete SymPy and mpmath pair before starting the worker."""
    try:
        import mpmath  # noqa: F401
        import sympy

        match = re.fullmatch(r"(\d+)\.(\d+)(?:\.\d+)?", sympy.__version__)
        if match and (1, 14) <= tuple(map(int, match.groups())) < (2, 0):
            return {"source": "environment", "version": sympy.__version__}
    except (ImportError, AttributeError, ValueError):
        pass

    for name in list(sys.modules):
        if (
            name == "sympy"
            or name.startswith("sympy.")
            or name == "mpmath"
            or name.startswith("mpmath.")
        ):
            del sys.modules[name]
    vendor = root / "vendor"
    sys.path.insert(0, str(vendor))
    importlib.invalidate_caches()
    try:
        import mpmath
        import sympy

        match = re.fullmatch(r"(\d+)\.(\d+)(?:\.\d+)?", sympy.__version__)
        if not match or not (1, 14) <= tuple(map(int, match.groups())) < (2, 0):
            raise ImportError("unsupported bundled SymPy version")
        for module in (mpmath, sympy):
            if not Path(module.__file__).resolve().is_relative_to(vendor.resolve()):
                raise ImportError("bundled dependency is missing")
        return {"source": "bundled", "version": sympy.__version__}
    except (ImportError, AttributeError, ValueError, TypeError) as error:
        raise RuntimeError(
            "Bundled SymPy failed to import; reinstall the Lemma extension."
        ) from error


if __name__ == "__main__":
    try:
        backend = load_backend()
    except RuntimeError as error:
        print(f"LEMMA_STARTUP_ERROR: {error}", file=sys.stderr, flush=True)
        sys.exit(1)
    from lemma_tooling.server import main

    main(backend)
