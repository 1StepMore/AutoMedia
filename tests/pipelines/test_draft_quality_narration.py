"""Narration wording constraints for the CW draft (#880).

Blind review of the short-video line judged both the draft and its SRT FAIL on
two 口播 defects that shipped verbatim:

1. 「品牌听播客」 — homophone slip, should be 「品牌做播客」;
2. 「这个点，它更没更新」 — a broken spoken comparison clause.

The fix adds deterministic enforcement (``narration_wording_hits``) and a
NARRATION FLUENCY hard constraint to ``content_writer.j2``.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from automedia.pipelines.draft_writer import write_draft
from automedia.prompts import draft_quality, load_prompt
from automedia.prompts.draft_quality import DraftQualityError, draft_quality_violations

_BAD_HOMOPHONE = "口播：品牌听播客，通常靠几个层面撑着。\n"
_GOOD_HOMOPHONE = "口播：品牌做播客，通常靠几个层面撑着。\n"
_BAD_CLAUSE = "口播：听众记不住你讲了什么，但会记住——这个点，它更没更新。\n"
_GOOD_CLAUSE = "口播：听众记不住你讲了什么，但会记住——这个点它更新了没有。\n"


def _make_project_dir(tmp_path: Path) -> Path:
    project_dir = tmp_path / "proj"
    (project_dir / "01_content" / "drafts").mkdir(parents=True)
    return project_dir


class TestNarrationWording:
    def test_brand_listening_podcast_is_flagged(self) -> None:
        assert draft_quality.narration_wording_hits(_BAD_HOMOPHONE)

    def test_brand_making_podcast_passes(self) -> None:
        assert not draft_quality.narration_wording_hits(_GOOD_HOMOPHONE)

    def test_broken_comparison_clause_is_flagged(self) -> None:
        assert draft_quality.narration_wording_hits(_BAD_CLAUSE)

    def test_complete_comparison_clause_passes(self) -> None:
        assert not draft_quality.narration_wording_hits(_GOOD_CLAUSE)

    def test_bad_lines_reach_draft_quality_violations(self) -> None:
        kinds = [hit.kind for hit in draft_quality_violations(_BAD_HOMOPHONE + _BAD_CLAUSE)]
        assert kinds.count("narration_wording") == 2


class TestWriterEnforcesNarration:
    def _ctx(self, project_dir: Path) -> dict[str, Any]:
        return {
            "topic": "品牌播客怎么做",
            "brand": "壹目贯维",
            "project_dir": str(project_dir),
            "config": {},
            "mode": "text_only",
        }

    @pytest.mark.parametrize("content", [_BAD_HOMOPHONE, _BAD_CLAUSE])
    def test_bad_narration_is_rejected_and_not_written(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, content: str
    ) -> None:
        project_dir = _make_project_dir(tmp_path)
        monkeypatch.setattr(
            "automedia.pipelines.draft_writer.llm_complete",
            lambda *args, **kwargs: content,
        )
        with pytest.raises(DraftQualityError):
            write_draft(self._ctx(project_dir))
        assert list((project_dir / "01_content" / "drafts").glob("*_draft.md")) == []

    def test_fixed_narration_is_written(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        project_dir = _make_project_dir(tmp_path)
        fixed = _GOOD_HOMOPHONE + _GOOD_CLAUSE
        monkeypatch.setattr(
            "automedia.pipelines.draft_writer.llm_complete",
            lambda *args, **kwargs: fixed,
        )
        out = write_draft(self._ctx(project_dir))
        assert out.read_text(encoding="utf-8") == fixed


class TestPromptCarriesNarrationConstraint:
    def test_content_writer_renders_narration_constraint(self) -> None:
        prompt = load_prompt("content_writer")
        assert "NARRATION FLUENCY" in prompt
        assert "品牌听播客" in prompt
        assert "它更没更新" in prompt
