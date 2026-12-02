"""Test isolated backend selection without using the host's site packages."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

LAUNCHER = Path(__file__).resolve().parents[1] / "lemma_tooling" / "launch.py"


@pytest.mark.parametrize(
    ("environment_version", "expected"),
    [
        (None, "bundled"),
        ("1.13.3", "bundled"),
        ("broken", "bundled"),
        ("1.14.0", "environment"),
    ],
)
def test_launcher_selects_one_complete_backend(
    tmp_path: Path, environment_version: str | None, expected: str
) -> None:
    root = tmp_path / "payload"
    (root / "lemma_tooling").mkdir(parents=True)
    shutil.copy(LAUNCHER, root / "lemma_tooling" / "launch.py")
    (root / "lemma_tooling" / "__init__.py").write_text("")
    (root / "lemma_tooling" / "server.py").write_text(
        "def main(backend):\n import json,mpmath,sympy\n"
        " print(json.dumps([backend,mpmath.marker,sympy.marker]))\n"
    )
    env = tmp_path / "env"
    subprocess.run(
        [sys.executable, "-m", "venv", "--without-pip", str(env)], check=True
    )
    python = env / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
    site = Path(
        subprocess.check_output(
            [str(python), "-I", "-c", "import site;print(site.getsitepackages()[0])"],
            text=True,
        ).strip()
    )
    for directory, label, version in (
        (root / "vendor", "bundled", "1.14.0"),
        (site, "environment", environment_version),
    ):
        if version is None:
            continue
        for name in ("sympy", "mpmath"):
            package = directory / name
            package.mkdir(parents=True)
            (package / "__init__.py").write_text(
                "raise RuntimeError('broken installation')\n"
                if version == "broken" and name == "sympy"
                else f"__version__ = '{version}'\nmarker = '{label}'\n"
            )
    output = subprocess.check_output(
        [str(python), "-I", str(root / "lemma_tooling" / "launch.py")], text=True
    )
    backend, sympy_marker, mpmath_marker = json.loads(output)
    assert backend == {"source": expected, "version": "1.14.0"}
    assert sympy_marker == mpmath_marker == expected


def test_missing_bundled_backend_reports_startup_error(tmp_path: Path) -> None:
    root = tmp_path / "payload"
    (root / "lemma_tooling").mkdir(parents=True)
    shutil.copy(LAUNCHER, root / "lemma_tooling" / "launch.py")
    env = tmp_path / "env"
    subprocess.run(
        [sys.executable, "-m", "venv", "--without-pip", str(env)], check=True
    )
    python = env / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
    process = subprocess.run(
        [str(python), "-I", str(root / "lemma_tooling" / "launch.py")],
        text=True,
        capture_output=True,
        check=False,
    )
    assert process.returncode == 1
    assert "LEMMA_STARTUP_ERROR: Bundled SymPy failed to import" in process.stderr
