"""Non-TTY H0 review must park immediately, never sleep out 3600s (#884).

The runner already has a non-blocking park path (``wait_for_hitl=False`` →
``poll_hitl_decision`` → ``awaiting_review``); these tests pin that a
non-interactive stdin takes it by default, that ``gate_engine.wait_for_hitl:
false`` opts out of blocking even on a TTY, and that the CLI prints the
actionable fix hints required by the issue.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from typer.testing import CliRunner

from automedia.cli.app import app
from automedia.cli.commands.run import EXIT_AWAITING_REVIEW
from automedia.pipelines.gate_engine import PipelineResult
from automedia.pipelines.gate_types import PipelineProgress
from automedia.pipelines.runner import _resolve_block_on_hitl, run_full_pipeline

pytestmark = pytest.mark.filterwarnings("ignore::DeprecationWarning")

cli_runner = CliRunner()


class _AwaitingGate:
    """Stub H0 gate that always pauses for review."""

    gate_name = "STUB"
    failure_mode = "stop"

    def execute(self, gate_context: Any) -> dict[str, Any]:
        return {
            "passed": True,
            "gate": self.gate_name,
            "status": "awaiting_hitl",
            "timeout_s": 3600,
        }


class _NotATty:
    @staticmethod
    def isatty() -> bool:
        return False


class _Tty:
    @staticmethod
    def isatty() -> bool:
        return True


def _run(topic: str, **kwargs: Any) -> PipelineResult:
    with (
        patch("automedia.core.config_loader.load_config", return_value=kwargs.pop("config", {})),
        patch(
            "automedia.pipelines.runner._select_gates",
            return_value=(["STUB"], [_AwaitingGate()]),
        ),
        patch("automedia.pipelines.runner.start_interactive_review_prompt"),
    ):
        return run_full_pipeline(topic, "testbrand", mode="text_only", **kwargs)


@pytest.fixture()
def projects_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("AUTOMEDIA_PROJECTS_DIR", str(tmp_path))
    return tmp_path


def test_non_tty_default_parks_without_entering_blocking_wait(
    projects_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Default policy off-TTY is parked immediately, not ``wait_for_hitl``."""
    monkeypatch.setattr(sys, "stdin", _NotATty())
    progress = PipelineProgress(project_id="nontty-884")
    with patch.object(
        PipelineProgress,
        "wait_for_hitl",
        side_effect=AssertionError("non-TTY run entered the 3600s blocking HITL wait"),
    ):
        result = _run("nontty default", progress=progress)

    assert result.status == "awaiting_review"


def test_tty_default_still_blocks(projects_dir: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The TTY opt-in is preserved: interactive stdin keeps the blocking policy."""
    monkeypatch.setattr(sys, "stdin", _Tty())
    assert _resolve_block_on_hitl({}, None, wait_for_review=False, skip_review=False) is True
    assert _resolve_block_on_hitl({}, None, wait_for_review=False, skip_review=True) is False


def test_config_wait_for_hitl_false_parks_even_on_tty(monkeypatch: pytest.MonkeyPatch) -> None:
    """``gate_engine.wait_for_hitl: false`` forces the non-blocking park path."""
    monkeypatch.setattr(sys, "stdin", _Tty())
    config = {"gate_engine": {"wait_for_hitl": False}}
    assert _resolve_block_on_hitl(config, None, wait_for_review=False, skip_review=False) is False
    assert _resolve_block_on_hitl(config, True, wait_for_review=False, skip_review=False) is True
    assert _resolve_block_on_hitl(config, None, wait_for_review=True, skip_review=False) is True


def test_config_wait_for_hitl_false_parks_without_blocking_wait(
    projects_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sys, "stdin", _Tty())
    with patch.object(
        PipelineProgress,
        "wait_for_hitl",
        side_effect=AssertionError("configured false still entered blocking wait"),
    ):
        result = _run(
            "config false",
            config={"gate_engine": {"wait_for_hitl": False}},
            progress=PipelineProgress(project_id="cfg-884"),
        )

    assert result.status == "awaiting_review"


def test_non_tty_still_consumes_a_delivered_decision(
    projects_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Parking is not a hard error: a decision already on disk still releases H0.

    The issue's constraint — never turn "not a TTY" into a refusal.  A run that
    parks and is later decided (``automedia hitl approve``) must resume and pass
    through the same default non-blocking policy.
    """
    monkeypatch.setattr(sys, "stdin", _NotATty())
    parked = _run("delivered", progress=PipelineProgress(project_id="nontty-deliver"))
    assert parked.status == "awaiting_review"

    (Path(parked.project_dir) / ".hitl_state.json").write_text(
        json.dumps({"decision": "approve"}), encoding="utf-8"
    )
    with patch.object(
        PipelineProgress,
        "wait_for_hitl",
        side_effect=AssertionError("resuming off-TTY entered the blocking HITL wait"),
    ):
        resumed = _run(
            "delivered",
            progress=PipelineProgress(project_id=parked.project_id),
            resume_project_id=parked.project_id,
        )

    assert resumed.status == "success"


def _parked_result() -> PipelineResult:
    return PipelineResult(
        status="awaiting_review",
        project_id="proj884",
        project_dir="projects/proj884",
        topic="t",
        brand="b",
        total_duration_s=0.1,
    )


@pytest.fixture()
def _model_config_present(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import automedia.cli.commands.run as run_mod

    cfg_file = tmp_path / ".automedia" / "model_config.yaml"
    cfg_file.parent.mkdir(parents=True, exist_ok=True)
    cfg_file.write_text("test: true\n", encoding="utf-8")
    monkeypatch.setattr(run_mod, "_MODEL_CONFIG_PATH", cfg_file)


@patch("automedia.cli.commands.run.run_full_pipeline")
def test_parked_cli_output_contains_fix_hint_keywords(
    mock_runner: MagicMock, _model_config_present: None
) -> None:
    mock_runner.return_value = _parked_result()
    result = cli_runner.invoke(app, ["run", "--topic", "t", "--brand", "b"])

    assert result.exit_code == EXIT_AWAITING_REVIEW, result.output
    assert "--skip-review" in result.output, result.output
    assert "gate_engine.wait_for_hitl: false" in result.output, result.output
    assert "--hitl-on-timeout approve" in result.output, result.output
    # The timeout policy only fires inside a blocking wait, so the hint must
    # name the flag that turns blocking back on — otherwise a CI user follows
    # `--hitl-on-timeout approve` alone and parks again.
    assert "--hitl-block --hitl-on-timeout approve" in result.output, result.output


@patch("automedia.cli.commands.run.run_full_pipeline")
def test_parked_json_output_contains_fix_hint(
    mock_runner: MagicMock, _model_config_present: None
) -> None:
    import json

    mock_runner.return_value = _parked_result()
    result = cli_runner.invoke(app, ["--json", "run", "--topic", "t", "--brand", "b"])

    assert result.exit_code == EXIT_AWAITING_REVIEW, result.output
    fix_hint = json.loads(result.stdout)["fix_hint"]
    assert "--skip-review" in fix_hint
    assert "gate_engine.wait_for_hitl: false" in fix_hint
    assert "--hitl-on-timeout approve" in fix_hint
