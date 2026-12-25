"""Tests for the runner-layer draft writer (issue #869)."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from automedia.core.llm_client import LLMError
from automedia.pipelines.draft_writer import write_draft


def _make_project_dir(tmp_path: Path) -> Path:
    """Create the minimal project layout the writer expects."""
    project_dir = tmp_path / "proj"
    (project_dir / "01_content" / "drafts").mkdir(parents=True)
    return project_dir


def test_write_draft_creates_file_and_sets_context(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project_dir = _make_project_dir(tmp_path)
    content = "# Test article\n\nThis is a draft body.\n"
    monkeypatch.setattr(
        "automedia.pipelines.draft_writer.llm_complete",
        lambda *args, **kwargs: content,
    )

    ctx: dict[str, Any] = {
        "topic": "AI agents for content teams",
        "brand": "my-brand",
        "project_dir": str(project_dir),
        "config": {},
        "brand_profile": {},
        "mode": "text_only",
    }

    out = write_draft(ctx)

    assert out.exists()
    assert out.parent == project_dir / "01_content" / "drafts"
    assert out.name.endswith("_draft.md")
    assert out.read_text(encoding="utf-8") == content
    assert ctx["content"] == content
    assert ctx["draft"] == content
    assert ctx["content_source_path"] == str(out)
    assert {"type": "article", "path": str(out)} in ctx["output_files"]


def test_write_draft_fail_closed_on_llm_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project_dir = _make_project_dir(tmp_path)

    def _boom(*args: object, **kwargs: object) -> str:
        raise LLMError("boom")

    monkeypatch.setattr("automedia.pipelines.draft_writer.llm_complete", _boom)

    ctx: dict[str, Any] = {
        "topic": "AI agents for content teams",
        "brand": "my-brand",
        "project_dir": str(project_dir),
        "config": {},
        "mode": "text_only",
    }

    with pytest.raises(LLMError):
        write_draft(ctx)

    # No draft must be written on failure (fail-closed, no placeholder).
    drafts = list((project_dir / "01_content" / "drafts").glob("*_draft.md"))
    assert drafts == []


def test_write_draft_fail_closed_on_empty_content(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project_dir = _make_project_dir(tmp_path)
    monkeypatch.setattr(
        "automedia.pipelines.draft_writer.llm_complete",
        lambda *args, **kwargs: "   \n  ",
    )

    ctx: dict[str, Any] = {
        "topic": "AI agents for content teams",
        "brand": "my-brand",
        "project_dir": str(project_dir),
        "config": {},
        "mode": "text_only",
    }

    with pytest.raises(RuntimeError, match="empty content"):
        write_draft(ctx)

    drafts = list((project_dir / "01_content" / "drafts").glob("*_draft.md"))
    assert drafts == []


def test_runner_uses_writer_when_no_draft(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """When no draft exists for a text-producing mode, the runner calls write_draft."""
    from automedia.pipelines import runner

    project_dir = tmp_path / "proj"
    (project_dir / "01_content" / "drafts").mkdir(parents=True)
    project = SimpleNamespace(project_dir=str(project_dir), project_id="p1")

    called: dict[str, Any] = {}

    def fake_write_draft(gate_context: dict[str, Any]) -> Path:
        called["ctx"] = gate_context
        # Mimic the real writer's context side effects so the runner can continue.
        gate_context["content"] = "generated"
        gate_context["draft"] = "generated"
        p = project_dir / "01_content" / "drafts" / "20260101-000000_draft.md"
        p.write_text("generated", encoding="utf-8")
        gate_context["content_source_path"] = str(p)
        gate_context.setdefault("output_files", []).append({"type": "article", "path": str(p)})
        return p

    monkeypatch.setattr("automedia.pipelines.draft_writer.write_draft", fake_write_draft)
    monkeypatch.setattr(runner, "_check_hyperframes", lambda mode="auto": False)

    # Keep source-material resolution inert.
    monkeypatch.setattr(runner, "_resolve_source_material", lambda **kwargs: None)

    ctx = runner._build_pipeline_context(
        topic="Test topic",
        brand="my-brand",
        mode="text_only",
        project=project,  # type: ignore[arg-type]
        config={"llm": {"text_generation": {"provider": "openai", "api_key": "k", "model": "m"}}},
        tenant_id="local",
        brand_profile=None,
        director=False,
        force_provenance=False,
        default_lang=None,
        source_path="",
        source_url="",
        correlation_id="corr-1",
        gate_names=["G0"],
        skip_review=True,
    )

    assert "ctx" in called
    assert ctx["content"] == "generated"
    assert ctx["draft"] == "generated"
    assert ctx["content_source_path"].endswith("_draft.md")


def test_runner_keeps_placeholder_for_qa_only(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """qa_only must keep the placeholder behaviour (no draft generation)."""
    from automedia.pipelines import runner

    project_dir = tmp_path / "proj"
    (project_dir / "01_content" / "drafts").mkdir(parents=True)
    project = SimpleNamespace(project_dir=str(project_dir), project_id="p1")

    def _should_not_be_called(gate_context: dict[str, Any]) -> Path:
        raise AssertionError("write_draft must not be called for qa_only")

    monkeypatch.setattr("automedia.pipelines.draft_writer.write_draft", _should_not_be_called)
    monkeypatch.setattr(runner, "_check_hyperframes", lambda mode="auto": False)
    monkeypatch.setattr(runner, "_resolve_source_material", lambda **kwargs: None)

    ctx = runner._build_pipeline_context(
        topic="Test topic",
        brand="my-brand",
        mode="qa_only",
        project=project,  # type: ignore[arg-type]
        config={},
        tenant_id="local",
        brand_profile=None,
        director=False,
        force_provenance=False,
        default_lang=None,
        source_path="",
        source_url="",
        correlation_id="corr-1",
        gate_names=["G0"],
        skip_review=True,
    )

    assert ctx["content"] == "[content skipped in qa_only mode]"
    assert ctx["draft"] == "[content skipped in qa_only mode]"


def test_runner_writes_draft_when_provider_configured(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Provider configured + text-producing mode => write_draft runs and draft lands."""
    from automedia.pipelines import runner

    project_dir = tmp_path / "proj"
    (project_dir / "01_content" / "drafts").mkdir(parents=True)
    project = SimpleNamespace(project_dir=str(project_dir), project_id="p1")

    content = "# Real draft\n\nBody.\n"
    monkeypatch.setattr(
        "automedia.pipelines.draft_writer.llm_complete",
        lambda *args, **kwargs: content,
    )
    monkeypatch.setattr(runner, "_check_hyperframes", lambda mode="auto": False)
    monkeypatch.setattr(runner, "_resolve_source_material", lambda **kwargs: None)

    ctx = runner._build_pipeline_context(
        topic="Test topic",
        brand="my-brand",
        mode="text_only",
        project=project,  # type: ignore[arg-type]
        config={"llm": {"text_generation": {"provider": "openai", "api_key": "k", "model": "m"}}},
        tenant_id="local",
        brand_profile=None,
        director=False,
        force_provenance=False,
        default_lang=None,
        source_path="",
        source_url="",
        correlation_id="corr-1",
        gate_names=["G0"],
        skip_review=True,
    )

    drafts = list((project_dir / "01_content" / "drafts").glob("*_draft.md"))
    assert len(drafts) == 1
    assert drafts[0].read_text(encoding="utf-8") == content
    assert ctx["content"] == content
    assert ctx["draft"] == content
    assert not ctx["content"].startswith("[content skipped")


def test_runner_skips_draft_when_provider_unconfigured(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """No provider configured => no draft write, placeholder kept, nothing on disk."""
    from automedia.pipelines import runner

    project_dir = tmp_path / "proj"
    (project_dir / "01_content" / "drafts").mkdir(parents=True)
    project = SimpleNamespace(project_dir=str(project_dir), project_id="p1")

    def _should_not_be_called(gate_context: dict[str, Any]) -> Path:
        raise AssertionError("write_draft must not be called when provider is unconfigured")

    monkeypatch.setattr("automedia.pipelines.draft_writer.write_draft", _should_not_be_called)
    monkeypatch.setattr(runner, "_check_hyperframes", lambda mode="auto": False)
    monkeypatch.setattr(runner, "_resolve_source_material", lambda **kwargs: None)

    ctx = runner._build_pipeline_context(
        topic="Test topic",
        brand="my-brand",
        mode="text_only",
        project=project,  # type: ignore[arg-type]
        config={},
        tenant_id="local",
        brand_profile=None,
        director=False,
        force_provenance=False,
        default_lang=None,
        source_path="",
        source_url="",
        correlation_id="corr-1",
        gate_names=["G0"],
        skip_review=True,
    )

    assert ctx["content"] == "[content skipped in text_only mode]"
    assert ctx["draft"] == "[content skipped in text_only mode]"
    drafts = list((project_dir / "01_content" / "drafts").glob("*_draft.md"))
    assert drafts == []
