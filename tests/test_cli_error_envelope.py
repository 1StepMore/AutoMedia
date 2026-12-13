"""CLI JSON error envelope contract (#809, #810).

These tests pin the machine-readable error surface for agent callers:
- JSON envelope carries a stable ``code`` in addition to ``status``/``error``
- parameter errors are rejected before config loading
- usage errors emit an envelope on stdout and keep click's text on stderr
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from typer.testing import CliRunner

from automedia.cli.app import app

runner = CliRunner()


def _invoke_json(args: list[str], env: dict[str, str] | None = None):
    return runner.invoke(app, args, env=env, catch_exceptions=False)


def _stdout_json(result) -> dict[str, Any]:
    return json.loads(result.stdout)


def _write_model_config(path: Path, *, provider: str = "openai", api_key: str = "") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"llm:\n  text_generation:\n    provider: {provider}\n    api_key: {api_key!r}\n",
        encoding="utf-8",
    )


class TestCliErrorEnvelope:
    def test_missing_config_returns_code(self, tmp_path: Path, monkeypatch) -> None:
        import automedia.cli.commands.run as run_mod

        monkeypatch.setattr(run_mod, "_MODEL_CONFIG_PATH", tmp_path / "nope" / "model_config.yaml")
        # Ensure env fallback does not mask the missing-config case.
        monkeypatch.delenv("AUTOMEDIA_LLM_API_KEY", raising=False)

        result = runner.invoke(app, ["--json", "run", "-t", "readiness probe"])

        assert result.exit_code == 1
        data = _stdout_json(result)
        assert data["status"] == "error"
        assert data["code"] == "AUTOMEDIA_CONFIG_MISSING"
        assert "Model config not found" in data["error"]
        assert data.get("hint") == "run 'automedia init'"
        assert data["warnings"] == []

    def test_missing_credentials_returns_code(self, tmp_path: Path, monkeypatch) -> None:
        import automedia.cli.commands.run as run_mod

        cfg = tmp_path / "model_config.yaml"
        _write_model_config(cfg, provider="openai", api_key="")
        monkeypatch.setattr(run_mod, "_MODEL_CONFIG_PATH", cfg)
        monkeypatch.delenv("AUTOMEDIA_LLM_API_KEY", raising=False)
        monkeypatch.delenv("AUTOMEDIA_OPENAI", raising=False)

        result = runner.invoke(app, ["--json", "run", "-t", "readiness probe", "-b", "demo"])

        assert result.exit_code == 1
        data = _stdout_json(result)
        assert data["status"] == "error"
        assert data["code"] == "AUTOMEDIA_CREDENTIALS_MISSING"
        assert "API key" in data["error"]
        assert data.get("hint")
        assert data["warnings"] == []

    def test_unknown_platform_rejected_before_config_load(
        self, tmp_path: Path, monkeypatch
    ) -> None:
        import automedia.cli.commands.run as run_mod

        # Point at a missing config to prove we never reached config loading.
        monkeypatch.setattr(run_mod, "_MODEL_CONFIG_PATH", tmp_path / "nope" / "model_config.yaml")
        monkeypatch.delenv("AUTOMEDIA_LLM_API_KEY", raising=False)

        result = runner.invoke(
            app,
            ["--json", "run", "-t", "readiness probe", "-b", "demo", "-p", "nosuchplatform"],
        )

        assert result.exit_code == 2
        data = _stdout_json(result)
        assert data["status"] == "error"
        assert data["code"] == "AUTOMEDIA_UNKNOWN_PLATFORM"
        assert "nosuchplatform" in data["error"]
        # Registry-driven: message lists real platforms, not a hardcoded mini-list.
        assert "douyin" in data["error"]
        assert "xiaohongshu" in data["error"]
        assert data["warnings"] == []
        # Original click/typer usage text must still be on stderr.
        assert "No such option" not in (result.stderr or "")
        assert "Unknown platform" in (result.stderr or "")

    def test_unknown_flag_returns_usage_error_envelope(self, tmp_path: Path, monkeypatch) -> None:
        import automedia.cli.commands.run as run_mod

        # No config on purpose: parsing must fail before command body.
        monkeypatch.setattr(run_mod, "_MODEL_CONFIG_PATH", tmp_path / "nope" / "model_config.yaml")

        result = runner.invoke(app, ["--json", "run", "--nosuchflag"])

        assert result.exit_code == 2
        data = _stdout_json(result)
        assert data["status"] == "error"
        assert data["code"] == "AUTOMEDIA_USAGE_ERROR"
        assert "nosuchflag" in data["error"].lower()
        assert data["warnings"] == []
        # stderr keeps click's original message
        assert "No such option" in (result.stderr or "")
