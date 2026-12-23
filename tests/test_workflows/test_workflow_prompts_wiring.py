"""workflow.prompts reaches load_prompt as an inline override (issue #281)."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch


def test_workflow_prompts_highest_priority(tmp_path: Path) -> None:
    from automedia.prompts import load_prompt

    override_dir = tmp_path / "overrides-prompts"
    override_dir.mkdir()
    (override_dir / "content_writer.j2").write_text(
        "file override for {{ platform or 'x' }}", encoding="utf-8"
    )
    with patch("automedia.prompts._OVERRIDE_DIR", override_dir):
        template = load_prompt(
            "content_writer",
            platform=None,
            workflow_prompts={"content_writer": "workflow is {{ 1 + 1 }}"},
        )
    assert template == "workflow is 2"


def test_file_override_wins_without_workflow_prompts(tmp_path: Path) -> None:
    from automedia.prompts import load_prompt

    override_dir = tmp_path / "overrides-prompts"
    override_dir.mkdir()
    (override_dir / "content_writer.j2").write_text("file wins", encoding="utf-8")
    with patch("automedia.prompts._OVERRIDE_DIR", override_dir):
        assert load_prompt("content_writer", platform=None) == "file wins"


def test_runner_injects_workflow_prompts_into_context(tmp_path: Path) -> None:
    from automedia.pipelines.runner import _build_pipeline_context

    project = SimpleNamespace(project_id="wf", project_dir=str(tmp_path))
    context = _build_pipeline_context(
        "topic",
        "brand",
        "text_only",
        project,
        {},
        "default",
        None,
        False,
        False,
        None,
        "",
        "",
        "corr",
        ["G3", "H0"],
        workflow_prompts={"content_writer": "wf prompt"},
    )
    assert context.get("workflow_prompts") == {"content_writer": "wf prompt"}
