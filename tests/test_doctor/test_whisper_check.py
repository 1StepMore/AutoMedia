"""Tests for the doctor whisper check accepting faster-whisper (#925).

The product's ASR engine imports ``faster_whisper`` and ships no ``whisper``
CLI, so doctor must accept the importable module as well as the openai-whisper
binary.
"""

from __future__ import annotations

import subprocess
from typing import Any
from unittest.mock import MagicMock, patch

from automedia.core.doctor import Doctor


class TestFasterWhisperCheck:
    """_check_faster_whisper probes the active interpreter."""

    def test_returns_version_when_module_importable(self) -> None:
        proc = MagicMock(returncode=0, stdout="1.2.1\n")
        with patch.object(subprocess, "run", return_value=proc) as mock_run:
            ok, version = Doctor._check_faster_whisper()
        assert ok is True
        assert version == "faster-whisper 1.2.1"
        cmd = mock_run.call_args.args[0]
        assert "faster_whisper" in cmd[2]

    def test_returns_false_when_module_missing(self) -> None:
        proc = MagicMock(returncode=1, stdout="", stderr="ModuleNotFoundError")
        with patch.object(subprocess, "run", return_value=proc):
            ok, version = Doctor._check_faster_whisper()
        assert ok is False
        assert version is None

    def test_returns_false_on_launch_error(self) -> None:
        with patch.object(subprocess, "run", side_effect=OSError("boom")):
            ok, version = Doctor._check_faster_whisper()
        assert ok is False
        assert version is None


def _check_dependencies_with(faster: tuple[bool, str | None], resolve: Any) -> dict[str, Any]:
    with (
        patch.object(Doctor, "_check_faster_whisper", return_value=faster),
        patch.object(Doctor, "_resolve_path", side_effect=resolve),
        patch.object(Doctor, "_get_version", return_value="1.0"),
        patch.object(Doctor, "_hyperframes_browser_path", return_value=None),
        patch.object(Doctor, "_check_comfyui_http", return_value=(False, None)),
        patch.object(Doctor, "_check_comfyui_upscale_model", return_value=(False, "missing")),
        patch.object(Doctor, "_check_llm_api", return_value=(False, "no key")),
        patch.object(Doctor, "_check_vision_slot", return_value=(False, None)),
    ):
        results = Doctor().check_dependencies()
    return next(r for r in results if r["name"] == "whisper")


class TestWhisperDependencyCheck:
    """check_dependencies reports whisper from faster_whisper or whisper CLI."""

    def test_faster_whisper_importable_ok_without_cli(self) -> None:
        dep = _check_dependencies_with((True, "faster-whisper 1.2.1"), lambda name: None)
        assert dep["installed"] is True
        assert dep["version"] == "faster-whisper 1.2.1"

    def test_cli_fallback_still_accepted(self) -> None:
        dep = _check_dependencies_with(
            (False, None),
            lambda name: "/usr/bin/whisper" if name == "whisper" else None,
        )
        assert dep["installed"] is True

    def test_both_missing_reports_missing_with_fix(self) -> None:
        dep = _check_dependencies_with((False, None), lambda name: None)
        assert dep["installed"] is False
        assert Doctor.get_install_instructions("whisper") == 'pip install -e ".[asr-faster]"'
