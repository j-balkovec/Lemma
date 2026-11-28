"""Saved presentation repairs never recompute or discard user notebook state."""

from copy import deepcopy
from typing import Any

import pytest

from lemma_jupyter.refresh import refresh_document
from lemma_jupyter.runtime import CellExecutor


def test_saved_output_refresh_preserves_source_values_and_user_metadata() -> None:
    pytest.importorskip("latex2mathml")
    executor = CellExecutor()
    result = executor.execute("A=matrix([[1,2],[3,4]])")
    output = deepcopy(result.outputs[0])
    output["data"].pop("text/html")
    output["metadata"]["user-note"] = "keep me"
    document: dict[str, Any] = {
        "cells": [
            {
                "cell_type": "code",
                "id": "user-cell",
                "metadata": {"custom": 7},
                "execution_count": 42,
                "source": ["A=matrix([[1,2],[3,4]])"],
                "outputs": [{"output_type": "display_data", **output}],
            }
        ],
        "metadata": {"custom": "unchanged"},
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    original = deepcopy(document)
    assert refresh_document(document) == 1
    cell = document["cells"][0]
    for key in ("id", "metadata", "source", "execution_count"):
        assert cell[key] == original["cells"][0][key]
    assert document["metadata"] == original["metadata"]
    assert cell["outputs"][0]["data"]["text/plain"] == output["data"]["text/plain"]
    assert "<math " in cell["outputs"][0]["data"]["text/html"]
    assert cell["outputs"][0]["metadata"]["user-note"] == "keep me"
    assert refresh_document(document) == 0


def test_unrelated_outputs_and_source_are_never_reinterpreted() -> None:
    document = {
        "cells": [
            {
                "cell_type": "code",
                "source": "print('hello')",
                "outputs": [
                    {
                        "output_type": "display_data",
                        "data": {"text/plain": "unrelated", "text/html": "existing"},
                    }
                ],
            }
        ]
    }
    original = deepcopy(document)
    assert refresh_document(document) == 0
    assert document == original
