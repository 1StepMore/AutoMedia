"""Tests for ``python -m automedia.cli`` (#860).

The CLI package must be runnable as a module, mirroring ``python -m automedia``
(``src/automedia/__main__.py``).  This is a subprocess test on purpose: the
failure mode is an import-time entry-point problem that in-process imports
would not reproduce.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

# The CLI imports the whole command tree, which is slow on cold caches.
_TIMEOUT_SECONDS = 120


def test_python_m_automedia_cli_help() -> None:
    """``python -m automedia.cli --help`` exits 0 and prints usage."""
    result = subprocess.run(
        [sys.executable, "-m", "automedia.cli", "--help"],
        cwd=REPO_ROOT,
        env=os.environ.copy(),
        capture_output=True,
        text=True,
        timeout=_TIMEOUT_SECONDS,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert "Usage" in result.stdout
    assert "No module named" not in result.stderr
