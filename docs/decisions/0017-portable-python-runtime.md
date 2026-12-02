# 0017: Package portable Python dependencies

Status: Accepted by owner direction, 2026-12-02.

## Context

The VSIX already includes the Lemma Python modules, but an unrelated workspace
may have no virtual environment with SymPy. In a clean VS Code profile with a
SymPy-free Python and no workspace environment, Run File displayed: “Lemma run
failed: Python worker exited. Check the selected Python environment and SymPy
installation.”

## Options

- Vendor the locked, pure-Python SymPy and mpmath distributions in the VSIX.
- Create and maintain a managed virtual environment on first use, requiring a
  dependency installation and possibly network access.
- Require each user to install SymPy into their Python environment.
- Bundle Python itself, requiring platform-specific binaries and releases.

## Decision

Vendor SymPy and its dependency mpmath from the hash-verified versions in
`kernel/uv.lock`, including their license texts. The selected interpreter's own
SymPy and mpmath are used when SymPy imports and has a version >=1.14,<2.
Otherwise the launcher clears both packages from the import cache and selects
both from the bundled directory before importing the worker. This same rule
applies to configured and discovered interpreters. Run responses report the
selected source and SymPy version. The extension requires a separately
installed Python 3.11 or newer; it never discovers a workspace executable
unless the user explicitly configures it.

## Consequences

The extension can run in an unrelated trusted workspace without a local venv,
pip install, or network access. The build requires `uv` and the locked wheels.
The VSIX increased from 1.02 MB to 7.65 MB. On the development Mac, seven fresh
worker processes per configuration evaluating `1+1` had median wall times of
0.1403 s with environment SymPy and 0.1486 s with bundled SymPy, including
process startup and the result response. These are warm filesystem-cache
measurements, not a guarantee for other hardware. Vendoring was feasible within
the requested size and startup budgets; no managed environment is needed.
