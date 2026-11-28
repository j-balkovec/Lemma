"""Isolated-interpreter kernelspec launcher with a fixed trusted payload path."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ipykernel.kernelapp import IPKernelApp  # noqa: E402

from lemma_jupyter.kernel import LemmaKernel  # noqa: E402


def main() -> None:
    """Start the Jupyter message loop for a dedicated Lemma kernel."""
    IPKernelApp.launch_instance(kernel_class=LemmaKernel)


if __name__ == "__main__":
    main()
