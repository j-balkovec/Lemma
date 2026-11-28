"""Generate actual host presentations for the isolated VS Code renderer test."""

import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import nbformat  # noqa: E402

from lemma_jupyter.runtime import CellExecutor  # noqa: E402

source = "f(x)=x^2+3*x\n1/2\nA=matrix([[3,1],[1,2]])\nplot(f(x),x,-3,3)"
result = CellExecutor().execute(source)
if result.error is not None:
    raise RuntimeError(str(result.error))
notebook: dict[str, Any] = {
    "nbformat": 4,
    "nbformat_minor": 5,
    "cells": [
        {
            "cell_type": "code",
            "id": "renderer-check",
            "metadata": {},
            "source": source,
            "execution_count": 1,
            "outputs": [
                {
                    "output_type": "display_data",
                    "data": output["data"],
                    "metadata": output["metadata"],
                }
                for output in result.outputs
                if "data" in output
            ],
        }
    ],
    "metadata": {
        "kernelspec": {
            "name": "lemma",
            "display_name": "Lemma Math (notebook 0.2.0)",
            "language": "lemma",
        },
        "language_info": {"name": "lemma"},
    },
}
nbformat.validate(notebook)
Path(sys.argv[1]).write_text(json.dumps(notebook))
