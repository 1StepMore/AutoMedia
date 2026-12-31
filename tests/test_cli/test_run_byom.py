"""BYOM CLI wiring for ``automedia run --engine agent`` (#913)."""

from __future__ import annotations

import json
import os
from pathlib import Path
from unittest.mock import patch

import pytest
from typer.testing import CliRunner

from automedia.cli.app import app
from automedia.cli.commands.run import EXIT_PENDING
from automedia.core.llm_client import (
    BYOM_ANSWERS_ENV,
    BYOM_PLAN_ENV,
    LLM_ENGINE_ENV,
    agent_req_id,
    llm_complete,
    resolve_llm_engine,
)
from automedia.pipelines.gate_engine import PipelineResult

runner = CliRunner()


@pytest.fixture(autouse=True)
def _hermetic(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for key in [k for k in os.environ if k.startswith("AUTOMEDIA_")]:
        monkeypatch.delenv(key, raising=False)
    import automedia.cli.commands.run as run_mod

    monkeypatch.setattr(run_mod, "_MODEL_CONFIG_PATH", tmp_path / "missing.yaml")


def _success(project_dir: Path) -> PipelineResult:
    return PipelineResult(
        status="success",
        project_id="p1",
        project_dir=str(project_dir),
        topic="t",
        brand="b",
        total_duration_s=0.1,
    )


def test_run_help_lists_byom_options() -> None:
    result = runner.invoke(app, ["run", "--help"])
    assert result.exit_code == 0, result.output
    assert "--engine" in result.output
    assert "--plan" in result.output
    assert "--answers" in result.output


def test_run_agent_pending_exits_4_with_plan_line(tmp_path: Path) -> None:
    plan = tmp_path / "byom" / "plan.jsonl"
    answers = tmp_path / "byom" / "answers.jsonl"

    def _pipeline(*_args: object, **_kwargs: object) -> PipelineResult:
        llm_complete("hello agent", config={})
        raise AssertionError("unreachable")

    with patch("automedia.cli.commands.run.run_full_pipeline", side_effect=_pipeline):
        result = runner.invoke(
            app,
            [
                "run",
                "--topic",
                "t",
                "--brand",
                "b",
                "--mode",
                "text_only",
                "--engine",
                "agent",
                "--plan",
                str(plan),
                "--answers",
                str(answers),
            ],
        )

    assert result.exit_code == EXIT_PENDING, result.output
    assert "pending=1" in result.output
    rows = [json.loads(line) for line in plan.read_text(encoding="utf-8").splitlines() if line]
    assert len(rows) == 1
    assert rows[0]["req_id"]
    assert rows[0]["messages"] == [{"role": "user", "content": "hello agent"}]
    assert rows[0]["params"]["max_tokens"] == 2048


def test_run_agent_happy_path_consumes_answers_and_writes_provenance(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan = tmp_path / "byom" / "plan.jsonl"
    answers = tmp_path / "byom" / "answers.jsonl"
    answers.parent.mkdir(parents=True, exist_ok=True)
    req_id = agent_req_id(
        [{"role": "user", "content": "hello agent"}],
        max_tokens=2048,
        temperature=0.7,
        json_mode=False,
    )
    answers.write_text(
        json.dumps({"req_id": req_id, "text": "from harness"}) + "\n",
        encoding="utf-8",
    )
    project_dir = tmp_path / "proj"

    def _pipeline(*_args: object, **_kwargs: object) -> PipelineResult:
        assert llm_complete("hello agent", config={}) == "from harness"
        return _success(project_dir)

    with patch("automedia.cli.commands.run.run_full_pipeline", side_effect=_pipeline):
        result = runner.invoke(
            app,
            [
                "run",
                "--topic",
                "t",
                "--brand",
                "b",
                "--mode",
                "text_only",
                "--engine",
                "agent",
                "--plan",
                str(plan),
                "--answers",
                str(answers),
            ],
        )

    assert result.exit_code == 0, result.output
    assert not plan.exists()
    prov = json.loads((project_dir / "prov.json").read_text(encoding="utf-8"))
    assert prov["engine"] == "agent"
    assert prov["answers_sha256"]


def test_run_env_switch_enables_agent(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    plan = tmp_path / "byom" / "plan.jsonl"
    answers = tmp_path / "byom" / "answers.jsonl"
    monkeypatch.setenv(LLM_ENGINE_ENV, "agent")
    monkeypatch.setenv(BYOM_PLAN_ENV, str(plan))
    monkeypatch.setenv(BYOM_ANSWERS_ENV, str(answers))

    def _pipeline(*_args: object, **_kwargs: object) -> PipelineResult:
        llm_complete("env switched", config={})
        raise AssertionError("unreachable")

    with patch("automedia.cli.commands.run.run_full_pipeline", side_effect=_pipeline):
        result = runner.invoke(
            app, ["run", "--topic", "t", "--brand", "b", "--mode", "text_only"]
        )

    assert result.exit_code == EXIT_PENDING, result.output
    assert "pending=1" in result.output
    rows = [json.loads(line) for line in plan.read_text(encoding="utf-8").splitlines() if line]
    assert rows[0]["messages"] == [{"role": "user", "content": "env switched"}]


def test_run_default_engine_is_agent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)

    def _pipeline(*_args: object, **_kwargs: object) -> PipelineResult:
        assert resolve_llm_engine({}) == "agent"
        llm_complete("hello default", config={})
        raise AssertionError("unreachable")

    with patch("automedia.cli.commands.run.run_full_pipeline", side_effect=_pipeline):
        result = runner.invoke(
            app, ["run", "--topic", "t", "--brand", "b", "--mode", "text_only"]
        )

    assert result.exit_code == EXIT_PENDING, result.output
    assert "pending=1" in result.output
    plan = tmp_path / ".automedia" / "byom" / "plan.jsonl"
    rows = [json.loads(line) for line in plan.read_text(encoding="utf-8").splitlines() if line]
    assert rows[0]["messages"] == [{"role": "user", "content": "hello default"}]


def test_run_explicit_llm_engine_still_validates(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import automedia.cli.commands.run as run_mod

    cfg_file = tmp_path / "model_config.yaml"
    cfg_file.write_text("test: true\n", encoding="utf-8")
    monkeypatch.setattr(run_mod, "_MODEL_CONFIG_PATH", cfg_file)

    def _pipeline(*_args: object, **_kwargs: object) -> PipelineResult:
        assert resolve_llm_engine({}) == "llm"
        return _success(tmp_path / "proj")

    with patch("automedia.cli.commands.run.run_full_pipeline", side_effect=_pipeline):
        result = runner.invoke(
            app,
            ["run", "--topic", "t", "--brand", "b", "--mode", "text_only", "--engine", "llm"],
        )

    assert result.exit_code == 0, result.output
    assert not (tmp_path / ".automedia" / "byom" / "plan.jsonl").exists()
