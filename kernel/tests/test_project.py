"""Guard the production library's dependency and installation contract."""

import tomllib
from pathlib import Path

from pytest import CaptureFixture


def test_project_runs_without_an_editable_install() -> None:
    project = tomllib.loads((Path(__file__).parents[1] / "pyproject.toml").read_text())
    assert project["tool"]["uv"]["package"] is False
    assert project["tool"]["pytest"]["ini_options"]["pythonpath"] == ["."]
    assert project["project"]["requires-python"] == ">=3.11"
    assert project["project"]["dependencies"] == ["sympy>=1.14,<2"]


def test_package_imports_without_output(capsys: CaptureFixture[str]) -> None:
    import lemma_math

    assert lemma_math.__doc__
    assert capsys.readouterr().out == ""
