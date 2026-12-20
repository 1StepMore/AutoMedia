"""Leading ``python3``/``python`` token resolution for CLI steps (#855).

On Windows there is no ``python3`` on PATH, so every committed scenario step
that seeds state with ``python3 -c ...`` died with exit 9009 ("program not
found"); the following ``automedia ...`` step then cascaded with
``Project '...' not found``.  ``CLIAdapter`` now maps a leading interpreter
token to ``sys.executable``, mirroring the #564 ``automedia`` rewrite.
``scenarios/`` (owner-only expectations) is untouched.

Confidence: mock — the subprocess call is captured, never launched.
"""

from __future__ import annotations

import subprocess
import sys
from typing import Any

import pytest

from automedia.validation.adapters import CLIAdapter
from automedia.validation.schema import Step


def cli_step(command: str) -> Step:
    """A valid cli-kind step with the given command."""
    data: dict[str, Any] = {
        "name": "run command",
        "kind": "cli",
        "check": "command runs",
        "standard": "founder-expectations.F01",
        "command": command,
        "expect": {"success": True},
    }
    return Step.from_dict(data)


def resolved_call(monkeypatch: pytest.MonkeyPatch, command: str) -> tuple[Any, bool]:
    """Run *command* through the adapter with ``subprocess.run`` captured."""
    captured: dict[str, Any] = {}

    def fake_run(args: object, **kwargs: object) -> subprocess.CompletedProcess[str]:
        captured["args"] = args
        captured["shell"] = kwargs["shell"]
        return subprocess.CompletedProcess(args, 0, "", "")  # type: ignore[arg-type]

    monkeypatch.setattr(subprocess, "run", fake_run)
    result = CLIAdapter().run(cli_step(command))
    assert result.ok is True
    return captured["args"], captured["shell"]


class TestInterpreterToken:
    def test_python3_resolves_to_running_interpreter(self, monkeypatch: pytest.MonkeyPatch) -> None:
        args, shell = resolved_call(monkeypatch, "python3 -c 'import sys; print(sys.executable)'")
        assert shell is False
        assert args == [sys.executable, "-c", "import sys; print(sys.executable)"]

    def test_python_resolves_to_running_interpreter(self, monkeypatch: pytest.MonkeyPatch) -> None:
        args, _ = resolved_call(monkeypatch, "python -c 'print(1)'")
        assert args == [sys.executable, "-c", "print(1)"]

    def test_token_match_is_case_insensitive(self, monkeypatch: pytest.MonkeyPatch) -> None:
        args, _ = resolved_call(monkeypatch, "Python3 -c 'print(1)'")
        assert args == [sys.executable, "-c", "print(1)"]

    def test_arguments_are_kept_byte_identical(self, monkeypatch: pytest.MonkeyPatch) -> None:
        args, _ = resolved_call(monkeypatch, "python3 -c \"print('a b')\" --flag value")
        assert args == [sys.executable, "-c", "print('a b')", "--flag", "value"]

    def test_non_leading_token_is_untouched(self, monkeypatch: pytest.MonkeyPatch) -> None:
        args, _ = resolved_call(monkeypatch, "echo python3")
        assert args == ["echo", "python3"]


class TestOtherLeadingTokens:
    def test_automedia_rewrite_is_unchanged(self, monkeypatch: pytest.MonkeyPatch) -> None:
        args, _ = resolved_call(monkeypatch, "automedia --help")
        assert args == [sys.executable, "-m", "automedia", "--help"]

    def test_other_binary_is_unchanged(self, monkeypatch: pytest.MonkeyPatch) -> None:
        args, _ = resolved_call(monkeypatch, "echo hi")
        assert args == ["echo", "hi"]

    def test_unparseable_command_still_falls_back_to_shell(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        args, shell = resolved_call(monkeypatch, "echo 'unterminated")
        assert shell is True
        assert args == "echo 'unterminated"
