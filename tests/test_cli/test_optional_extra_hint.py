"""Missing optional extras must yield a one-line hint, never a traceback (#800).

``automedia omni start``/``start-all`` and ``automedia cron run-pipeline`` need
the ``[mcp]`` extra; ``automedia ui`` needs ``[webui]``.  On a clean room
without them the commands used to die inside the first import with
``ModuleNotFoundError`` / ``RuntimeError`` and a rich traceback, which violates
the CLI contract that rc=1 carries a readable message (G2).
"""

from __future__ import annotations

import importlib.util
from collections.abc import Iterator

import pytest
from typer.testing import CliRunner

from automedia.cli.app import app

runner = CliRunner()

_OPTIONAL_MODULES = {"mcp", "fastapi", "uvicorn"}


@pytest.fixture()
def without_optional_extras(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Pretend the optional extras are not installed, without uninstalling them."""
    real_find_spec = importlib.util.find_spec

    def fake_find_spec(name: str, *args: object, **kwargs: object) -> object:
        if name in _OPTIONAL_MODULES:
            return None
        return real_find_spec(name, *args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(importlib.util, "find_spec", fake_find_spec)
    yield


@pytest.mark.parametrize(
    ("argv", "extra", "command"),
    [
        (["omni", "start"], "[mcp]", "automedia omni start"),
        (["omni", "start-all"], "[mcp]", "automedia omni start-all"),
        (["cron", "run-pipeline"], "[mcp]", "automedia cron run-pipeline"),
        (["ui"], "[webui]", "automedia ui"),
    ],
)
def test_missing_extra_gives_one_line_hint(
    without_optional_extras: None,
    argv: list[str],
    extra: str,
    command: str,
) -> None:
    result = runner.invoke(app, argv)

    assert result.exit_code == 1, result.output
    assert extra in result.output, result.output
    assert command in result.output, result.output
    assert "Traceback" not in result.output, result.output
    assert "ModuleNotFoundError" not in result.output, result.output
    assert not isinstance(result.exception, ImportError), result.exception


def test_ui_runtime_error_is_turned_into_one_line(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The ``ui`` command also catches create_app()'s RuntimeError (#800)."""

    def boom() -> None:
        raise RuntimeError("the [webui] extra is required: pip install '.[webui]'")

    monkeypatch.setattr("automedia.cli.commands.ui.require_extra", lambda *a, **k: None)
    monkeypatch.setattr("automedia.cli.commands.ui.create_app", boom)

    result = runner.invoke(app, ["ui"])

    assert result.exit_code == 1, result.output
    assert "[webui]" in result.output, result.output
    assert "Traceback" not in result.output, result.output
