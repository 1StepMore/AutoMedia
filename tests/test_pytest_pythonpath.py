"""The bare ``pytest`` console script must resolve ``tests.*`` / ``scripts.*`` (#756).

``tests/`` and ``scripts/`` are namespace packages (no ``__init__.py``), so the
repository root has to be importable.  ``python -m pytest`` gets that for free
because the current directory is on ``sys.path``; the console script does not,
which is why ``[tool.pytest.ini_options]`` pins ``pythonpath = ["."]``.
"""

from __future__ import annotations

import sys
import tomllib
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]


def _pytest_ini_options() -> dict:
    pyproject = tomllib.loads((_REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    return pyproject["tool"]["pytest"]["ini_options"]


def test_repo_root_is_importable_during_tests() -> None:
    resolved = {Path(entry or ".").resolve() for entry in sys.path}
    assert _REPO_ROOT in resolved, (
        "repository root is not on sys.path, so `tests.*` / `scripts.*` imports "
        f"break under the bare pytest console script (#756): {sys.path!r}"
    )


def test_pytest_config_keeps_repo_root_on_pythonpath() -> None:
    # Runtime check above only bites under the console script; this one also
    # fails under `python -m pytest` if the setting is removed.
    assert "." in _pytest_ini_options().get("pythonpath", [])
