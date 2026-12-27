"""Draft-quality constraints for the CW draft (#878).

Blind review judged the shipped drafts FAIL on three content defects:

1. the ``my-brand`` placeholder was published verbatim;
2. sections repeated the same prescriptive frame
   (「更稳的做法，是把…」 / 「更常见的做法，是把…」);
3. unsourced evidence (「实测」/「数据显示」) and a comparison count the
   article does not enumerate (「三款里最贵」 with two tools named).

The fix is a shared constraint module (``prompts/draft_quality.py``) plus
deterministic enforcement in ``draft_writer.write_draft``.  These tests pin
both the constraint functions and the writer's fail-closed behaviour.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from automedia.pipelines.draft_writer import _build_user_message, write_draft
from automedia.prompts import load_prompt
from automedia.prompts.draft_quality import (
    DraftQualityError,
    comparison_count_hits,
    draft_quality_violations,
    is_placeholder_brand,
    placeholder_brand_hits,
    repeated_frame_hits,
    unsourced_evidence_hits,
)

#: Synthetic fragments in the blind-review shapes — no production text.
_PLACEHOLDER_DRAFT = "# 标题\n\n对 my-brand 这类账号来说，这是第一步。\n"
_TEMPLATE_DRAFT = (
    "更稳的做法，是让开头画面说清主题。\n"
    "更常见的做法，是把画面拆成片段。\n"
    "更稳的表达，是把下一步写清楚。\n"
)
_UNSourced_DRAFT = "实测发现，这6小时里有一半时间耗在返工上。\n"
_COMPARISON_DRAFT = "以工具C为例：一体化方案单月249元，是三款里最贵的。\n"


def _make_project_dir(tmp_path: Path) -> Path:
    project_dir = tmp_path / "proj"
    (project_dir / "01_content" / "drafts").mkdir(parents=True)
    return project_dir


class TestPlaceholderBrand:
    def test_is_placeholder_brand(self) -> None:
        assert is_placeholder_brand("my-brand") is True
        assert is_placeholder_brand("  MY-BRAND ") is True
        assert is_placeholder_brand("壹目贯维") is False
        assert is_placeholder_brand("") is False

    def test_placeholder_token_is_flagged(self) -> None:
        assert placeholder_brand_hits(_PLACEHOLDER_DRAFT)
        assert not placeholder_brand_hits("# 标题\n\n这是一篇正常的文章。\n")


class TestRepeatedTemplateFrame:
    def test_repeated_frame_is_flagged(self) -> None:
        assert repeated_frame_hits(_TEMPLATE_DRAFT)

    def test_single_frame_is_allowed(self) -> None:
        assert not repeated_frame_hits("更稳的做法，是让开头画面说清主题。\n")

    def test_unrelated_prose_is_not_flagged(self) -> None:
        assert not repeated_frame_hits("我们把流程跑通，产量自己会来。\n")


class TestUnsourcedEvidence:
    def test_evidence_claim_without_source_is_flagged(self) -> None:
        assert unsourced_evidence_hits(_UNSourced_DRAFT)

    def test_evidence_claim_with_source_material_is_left_to_the_prompt(self) -> None:
        assert not unsourced_evidence_hits(_UNSourced_DRAFT, "工具A 上手需要6小时。")


class TestComparisonCount:
    def test_undeclared_third_object_is_flagged(self) -> None:
        assert comparison_count_hits(_COMPARISON_DRAFT)

    def test_fully_enumerated_count_is_allowed(self) -> None:
        text = "工具A、工具B、工具C 三款里，工具C 最贵。"
        assert not comparison_count_hits(text)


class TestUserMessageBrand:
    def test_placeholder_brand_is_not_injected(self) -> None:
        message = _build_user_message({"topic": "T", "brand": "my-brand"})
        assert "Brand:" not in message
        assert "my-brand" not in message

    def test_real_brand_is_injected(self) -> None:
        message = _build_user_message({"topic": "T", "brand": "壹目贯维"})
        assert "Brand: 壹目贯维" in message


class TestWriterEnforcesQuality:
    def _ctx(self, project_dir: Path) -> dict[str, Any]:
        return {
            "topic": "小团队内容工具怎么选",
            "brand": "my-brand",
            "project_dir": str(project_dir),
            "config": {},
            "mode": "text_only",
        }

    @pytest.mark.parametrize(
        "content",
        [_PLACEHOLDER_DRAFT, _TEMPLATE_DRAFT, _UNSourced_DRAFT, _COMPARISON_DRAFT],
    )
    def test_bad_draft_is_rejected_and_not_written(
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

    def test_clean_draft_is_written(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        project_dir = _make_project_dir(tmp_path)
        clean = "# 标题\n\n小团队选内容工具，先看总成本，再看单月价格。\n"
        monkeypatch.setattr(
            "automedia.pipelines.draft_writer.llm_complete",
            lambda *args, **kwargs: clean,
        )
        out = write_draft(self._ctx(project_dir))
        assert out.read_text(encoding="utf-8") == clean


class TestPromptCarriesConstraints:
    def test_content_writer_renders_the_shared_block(self) -> None:
        prompt = load_prompt("content_writer")
        assert "DRAFT QUALITY" in prompt
        assert "my-brand" in prompt  # the placeholder token list is injected
        assert "实测" in prompt  # the unsourced-evidence list is injected

    def test_draft_quality_violations_order_is_stable(self) -> None:
        kinds = [hit.kind for hit in draft_quality_violations(_PLACEHOLDER_DRAFT)]
        assert kinds == ["placeholder_brand"]
