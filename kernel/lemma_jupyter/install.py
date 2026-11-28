"""Register a Lemma kernelspec in an explicit prefix or the active environment."""

import argparse
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from jupyter_client.kernelspec import KernelSpecManager
from jupyter_core.paths import jupyter_data_dir

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lemma_jupyter.version import HOST_VERSION, KERNEL_DISPLAY_NAME  # noqa: E402


def kernel_spec() -> dict[str, object]:
    """Use isolated Python and an absolute launcher, never the notebook's cwd."""
    return {
        "argv": [
            sys.executable,
            "-I",
            str(Path(__file__).with_name("launch.py").resolve()),
            "-f",
            "{connection_file}",
        ],
        "display_name": KERNEL_DISPLAY_NAME,
        "language": "lemma",
        "interrupt_mode": "signal",
        "metadata": {
            "debugger": False,
            "lemma": {"implementation": "lemma-math", "version": HOST_VERSION},
        },
    }


def main() -> None:
    """Install locally by default; global user registration requires an explicit flag."""
    parser = argparse.ArgumentParser(description=__doc__)
    destination = parser.add_mutually_exclusive_group()
    destination.add_argument(
        "--sys-prefix",
        action="store_true",
        help="Install in this Python environment (the default).",
    )
    destination.add_argument("--prefix", type=Path)
    destination.add_argument("--user", action="store_true")
    args = parser.parse_args()
    prefix = None if args.user else str(args.prefix or sys.prefix)
    target = (
        Path(jupyter_data_dir())
        if args.user
        else Path(prefix or sys.prefix) / "share/jupyter"
    ) / "kernels/lemma"
    existing = target / "kernel.json"
    if existing.is_file():
        installed_spec = json.loads(existing.read_text())
        ours = (
            installed_spec.get("metadata", {}).get("lemma", {}).get("implementation")
            == "lemma-math"
        )
        same_launcher = installed_spec.get("argv") == kernel_spec()["argv"]
        if not ours and not same_launcher:
            parser.error(
                "A different kernel already uses the name lemma at this destination; choose another prefix."
            )
    with TemporaryDirectory(prefix="lemma-kernelspec-") as temporary:
        Path(temporary, "kernel.json").write_text(
            json.dumps(kernel_spec(), indent=2) + "\n"
        )
        installed = KernelSpecManager().install_kernel_spec(
            temporary, kernel_name="lemma", user=args.user, prefix=prefix
        )
    print(f"Installed Lemma Math kernel: {installed}")


if __name__ == "__main__":
    main()
