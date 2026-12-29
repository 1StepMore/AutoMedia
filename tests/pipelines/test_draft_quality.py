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
    attribution_claim_hits,
    comparison_count_hits,
    correct_footer_stats,
    draft_quality_violations,
    fabricated_number_hits,
    footer_stats_hits,
    is_placeholder_brand,
    normalize_timecodes,
    placeholder_brand_hits,
    repeated_frame_hits,
    shot_count,
    shot_count_mismatch_hits,
    shot_numbering_hits,
    speech_rate_hits,
    spoken_char_count,
    step_list_consistency_hits,
    timecode_hits,
    timeline_chars_per_second_hits,
    timeline_duration_seconds,
    unsourced_evidence_hits,
    unsourced_universal_claim_hits,
)

#: Synthetic fragments in the blind-review shapes — no production text.
_PLACEHOLDER_DRAFT = "# 标题\n\n对 my-brand 这类账号来说，这是第一步。\n"
_INVALID_TIMECODE_DRAFT = "**引导互动（0:50-0:60）**\n\n口播：「点个关注。」\n"
_STEP_MISMATCH_DRAFT = (
    "**【0:11-0:19】**\n"
    "口播：「它先扒一遍，归类好。」\n"
    "[文字：搜集 → 归类 → 排队]\n\n"
    "---\n\n"
    "**【0:19-0:28】**\n"
    "口播：「它干的是脏活——搜集、归类、出初稿、标重点。」\n"
)
_STEP_CONSISTENT_DRAFT = (
    "**【0:11-0:19】**\n"
    "口播：「它先搜集、归类、排队。」\n"
    "[文字：搜集 → 归类 → 排队]\n"
)
_TEMPLATE_DRAFT = (
    "更稳的做法，是让开头画面说清主题。\n"
    "更常见的做法，是把画面拆成片段。\n"
    "更稳的表达，是把下一步写清楚。\n"
)
_UNSourced_DRAFT = "实测发现，这6小时里有一半时间耗在返工上。\n"
_COMPARISON_DRAFT = "以工具C为例：一体化方案单月249元，是三款里最贵的。\n"
_FOOTER_MISMATCH_DRAFT = (
    "**【黄金开头 0:00-0:03】**\n"
    "口播：很多品牌的播客，做了几期就停了。\n"
    "[画面：主播正面镜头，表情无奈]\n\n"
    "---\n\n"
    "**【引导互动 0:53-1:00】**\n"
    "口播：评论区聊聊你的卡点。\n"
    "[画面：主播指向屏幕下方]\n\n"
    "**目标时长：约55秒**\n"
    "**口播总字数：约195字 | 分镜：7个镜头**\n"
)
_FOOTER_CONSISTENT_DRAFT = (
    "**【黄金开头 0:00-0:03】**\n"
    "口播：很多品牌的播客，做了几期就停了。\n"
    "[画面：主播正面镜头，表情无奈]\n\n"
    "---\n\n"
    "**【引导互动 0:53-1:00】**\n"
    "口播：评论区聊聊你的卡点。\n"
    "[画面：主播指向屏幕下方]\n\n"
    "**目标时长：约60秒**\n"
    "**口播总字数：约23字 | 分镜：2个镜头**\n"
)
_BOLD_LABEL_FOOTER_DRAFT = (
    "**【黄金开头 0:00-0:03】**\n"
    "口播：很多品牌的播客，做了几期就停了。\n"
    "[画面：主播正面镜头，表情无奈]\n\n"
    "---\n\n"
    "**【引导互动 0:53-1:00】**\n"
    "口播：评论区聊聊你的卡点。\n"
    "[画面：主播指向屏幕下方]\n\n"
    "**【口播总字数】** 约230字\n"
    "**【分镜数】** 5个镜头\n"
    "**【目标时长】** 约60秒\n"
)
_COLON_MMSS_FOOTER_DRAFT = (
    "**【黄金开头 0:00-0:03】**\n"
    "口播：很多品牌的播客，做了几期就停了。\n"
    "[画面：主播正面镜头，表情无奈]\n\n"
    "---\n\n"
    "**【引导互动 0:53-1:00】**\n"
    "口播：评论区聊聊你的卡点。\n"
    "[画面：主播指向屏幕下方]\n\n"
    "**口播总字数：约344字**\n"
    "**分镜数：8个**\n"
    "**目标时长：0:55**\n"
)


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


class TestAttributionClaim:
    def test_first_person_observation_is_flagged(self) -> None:
        hits = attribution_claim_hits("我们发现一些能持续做下去的品牌，更像是把内容当长期项目来管理。")
        assert [hit.kind for hit in hits] == ["unsourced_evidence"]
        assert hits[0].detail == "我们发现"

    def test_claim_with_source_in_same_sentence_is_allowed(self) -> None:
        text = "据一份行业报告，我们发现能持续做下去的品牌更看重长期。"
        assert not attribution_claim_hits(text)

    def test_claim_is_flagged_even_with_source_content_supplied(self) -> None:
        text = "我们观察到不少品牌的播客，做了几期就停了。"
        kinds = [hit.kind for hit in draft_quality_violations(text, "一段来源材料。")]
        assert "unsourced_evidence" in kinds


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


class TestTimecode:
    def test_zero_sixty_is_flagged(self) -> None:
        hits = timecode_hits(_INVALID_TIMECODE_DRAFT)
        assert [hit.kind for hit in hits] == ["invalid_timecode"]

    def test_valid_timecodes_pass(self) -> None:
        assert not timecode_hits("**引导互动（0:50-1:00）**\n")

    def test_normalize_carries_seconds_into_minutes(self) -> None:
        assert normalize_timecodes(_INVALID_TIMECODE_DRAFT) == (
            "**引导互动（0:50-1:00）**\n\n口播：「点个关注。」\n"
        )
        assert normalize_timecodes("1:75") == "2:15"

    def test_writer_normalizes_and_writes_legal_timecode(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        project_dir = _make_project_dir(tmp_path)
        monkeypatch.setattr(
            "automedia.pipelines.draft_writer.llm_complete",
            lambda *args, **kwargs: _INVALID_TIMECODE_DRAFT,
        )
        out = write_draft(
            {
                "topic": "T",
                "brand": "壹目贯维",
                "project_dir": str(project_dir),
                "config": {},
                "mode": "short-video",
            }
        )
        written = out.read_text(encoding="utf-8")
        assert "0:60" not in written
        assert "0:50-1:00" in written


class TestStepListConsistency:
    def test_three_steps_vs_four_keywords_is_flagged(self) -> None:
        hits = step_list_consistency_hits(_STEP_MISMATCH_DRAFT)
        assert [hit.kind for hit in hits] == ["step_list_mismatch"]
        assert hits[0].detail == "文字 3 步 vs 口播 4 步"

    def test_matching_step_lists_pass(self) -> None:
        assert not step_list_consistency_hits(_STEP_CONSISTENT_DRAFT)

    def test_writer_rejects_mismatched_step_lists(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        project_dir = _make_project_dir(tmp_path)
        monkeypatch.setattr(
            "automedia.pipelines.draft_writer.llm_complete",
            lambda *args, **kwargs: _STEP_MISMATCH_DRAFT,
        )
        with pytest.raises(DraftQualityError):
            write_draft(
                {
                    "topic": "T",
                    "brand": "壹目贯维",
                    "project_dir": str(project_dir),
                    "config": {},
                    "mode": "short-video",
                }
            )
        assert list((project_dir / "01_content" / "drafts").glob("*_draft.md")) == []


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


class TestFooterStats:
    def test_deterministic_counts_match_script_structure(self) -> None:
        assert spoken_char_count(_FOOTER_MISMATCH_DRAFT) == 23
        assert shot_count(_FOOTER_MISMATCH_DRAFT) == 2
        assert timeline_duration_seconds(_FOOTER_MISMATCH_DRAFT) == 60

    def test_inconsistent_footer_claims_are_flagged(self) -> None:
        hits = footer_stats_hits(_FOOTER_MISMATCH_DRAFT)
        assert [hit.kind for hit in hits] == ["stats_mismatch"] * 3
        details = [hit.detail for hit in hits]
        assert "口播字数 195 != 23" in details
        assert "分镜数 7 != 2" in details
        assert "目标时长 55 != 60" in details

    def test_consistent_footer_claims_pass(self) -> None:
        assert not footer_stats_hits(_FOOTER_CONSISTENT_DRAFT)

    def test_correct_footer_stats_rewrites_all_three_claims(self) -> None:
        corrected = correct_footer_stats(_FOOTER_MISMATCH_DRAFT)
        assert "口播总字数：约23字" in corrected
        assert "分镜：2个镜头" in corrected
        assert "目标时长：约60秒" in corrected
        assert not footer_stats_hits(corrected)

    def test_bold_label_without_colon_claims_are_flagged_and_rewritten(self) -> None:
        hits = footer_stats_hits(_BOLD_LABEL_FOOTER_DRAFT)
        details = [hit.detail for hit in hits]
        assert "口播字数 230 != 23" in details
        assert "分镜数 5 != 2" in details
        corrected = correct_footer_stats(_BOLD_LABEL_FOOTER_DRAFT)
        assert "**【口播总字数】** 约23字" in corrected
        assert "**【分镜数】** 2个镜头" in corrected
        assert "**【目标时长】** 约60秒" in corrected
        assert not footer_stats_hits(corrected)

    def test_mmss_duration_claim_is_flagged_and_rewritten(self) -> None:
        hits = footer_stats_hits(_COLON_MMSS_FOOTER_DRAFT)
        details = [hit.detail for hit in hits]
        assert "口播字数 344 != 23" in details
        assert "分镜数 8 != 2" in details
        assert "目标时长 55 != 60" in details
        corrected = correct_footer_stats(_COLON_MMSS_FOOTER_DRAFT)
        assert "**口播总字数：约23字**" in corrected
        assert "**分镜数：2个**" in corrected
        assert "**目标时长：1:00**" in corrected
        assert not footer_stats_hits(corrected)

    def test_timeline_range_is_not_treated_as_duration_claim(self) -> None:
        text = (
            "**【黄金开头 0:00-0:03】**\n"
            "口播：很多品牌的播客，做了几期就停了。\n"
            "[画面：主播正面镜头，表情无奈]\n"
        )
        assert timeline_duration_seconds(text) == 3
        assert not footer_stats_hits(text)
        assert correct_footer_stats(text) == text

    def test_stats_mismatch_reaches_draft_quality_violations(self) -> None:
        kinds = [hit.kind for hit in draft_quality_violations(_FOOTER_MISMATCH_DRAFT)]
        assert "stats_mismatch" in kinds

    def test_writer_corrects_footer_stats_before_writing(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        project_dir = _make_project_dir(tmp_path)
        monkeypatch.setattr(
            "automedia.pipelines.draft_writer.llm_complete",
            lambda *args, **kwargs: _FOOTER_MISMATCH_DRAFT,
        )
        out = write_draft(
            {
                "topic": "T",
                "brand": "壹目贯维",
                "project_dir": str(project_dir),
                "config": {},
                "mode": "short-video",
            }
        )
        written = out.read_text(encoding="utf-8")
        assert "口播总字数：约23字" in written
        assert "分镜：2个镜头" in written
        assert "目标时长：约60秒" in written
        assert "约195字" not in written
        assert "7个镜头" not in written
        assert "约55秒" not in written


class TestPromptCarriesConstraints:
    def test_content_writer_renders_the_shared_block(self) -> None:
        prompt = load_prompt("content_writer")
        assert "DRAFT QUALITY" in prompt
        assert "my-brand" in prompt  # the placeholder token list is injected
        assert "实测" in prompt  # the unsourced-evidence list is injected

    def test_draft_quality_violations_order_is_stable(self) -> None:
        kinds = [hit.kind for hit in draft_quality_violations(_PLACEHOLDER_DRAFT)]
        assert kinds == ["placeholder_brand"]

    @pytest.mark.parametrize("platform", ["douyin", "tiktok"])
    def test_platform_templates_forbid_0_60_and_split_step_lists(self, platform: str) -> None:
        prompt = load_prompt("content_writer", platform=platform)
        assert "0:55-0:60" not in prompt
        assert "0:55-1:00" in prompt
        assert "A → B → C" in prompt or "A -> B -> C" in prompt


#: Synthetic am03-shaped fragment: footer says 6 shots while the body has 3,
#: shot numbering starts at 2, and the 3-second opening has ~34 spoken chars.
_AM03_SAMPLE = (
    "**镜头2（0:00-0:03）**\n"
    "口播：这是开头语速快得根本来不及听完我还没有说完就已经结束了观众根本听不清。\n"
    "[画面：主播正面特写]\n\n"
    "**镜头3（0:03-0:06）**\n"
    "口播：很多工具都说自己能省时间。\n"
    "[画面：屏幕对比]\n\n"
    "**镜头4（0:06-0:14）**\n"
    "口播：其实先看总成本再决定。\n"
    "[画面：账本特写]\n\n"
    "---\n"
    "**分镜数：6**\n"
)
_EMPTY_SHOT_SAMPLE = (
    "**镜头1（0:00-0:10）**\n"
    "[画面：空镜，只有风景]\n"
)
_MISSING_N_SHOT_SAMPLE = "**分镜数：**\n\n[画面：主播正面镜头]\n"


class TestShotAndSpeechChecks:
    def test_bare_colon_footer_without_suffix_is_corrected(self) -> None:
        corrected = correct_footer_stats(_AM03_SAMPLE)
        assert "**分镜数：3**" in corrected
        assert "分镜数：6" not in corrected
        assert not shot_count_mismatch_hits(corrected)

    def test_shot_count_mismatch_is_reported(self) -> None:
        hits = shot_count_mismatch_hits(_AM03_SAMPLE)
        assert [hit.kind for hit in hits] == ["shot_count_mismatch"]
        assert "分镜数 6 != 3" in hits[0].detail

    def test_missing_shot_count_number_is_reported(self) -> None:
        hits = shot_count_mismatch_hits(_MISSING_N_SHOT_SAMPLE)
        assert [hit.kind for hit in hits] == ["shot_count_mismatch"]
        assert "缺失" in hits[0].detail

    def test_shot_numbering_starting_at_two_is_reported(self) -> None:
        hits = shot_numbering_hits(_AM03_SAMPLE)
        assert [hit.kind for hit in hits] == ["shot_numbering"]
        assert "[2, 3, 4]" in hits[0].detail

    def test_shot_numbering_gap_and_duplicate_are_reported(self) -> None:
        gap = "**镜头1**\n[画面：a]\n**镜头3**\n[画面：b]\n"
        dup = "**镜头1**\n[画面：a]\n**镜头1**\n[画面：b]\n"
        assert shot_numbering_hits(gap)
        assert shot_numbering_hits(dup)

    def test_continuous_shot_numbering_passes(self) -> None:
        text = (
            "**镜头1（0:00-0:02）**\n口播：你好世界。\n[画面：a]\n\n"
            "**镜头2（0:02-0:04）**\n口播：再见朋友。\n[画面：b]\n"
        )
        assert not shot_numbering_hits(text)

    def test_too_fast_segment_is_reported(self) -> None:
        hits = speech_rate_hits(_AM03_SAMPLE)
        assert [hit.kind for hit in hits] == ["speech_rate"]
        assert "字/秒" in hits[0].detail
        assert ">" in hits[0].detail

    def test_speech_rate_boundary_is_calibrated_to_7_5(self) -> None:
        at_7_0 = (
            "**镜头1（0:00-0:03）**\n"
            f"口播：{'字' * 21}\n"
            "[画面：主播正面特写]\n"
        )
        at_8_0 = (
            "**镜头1（0:00-0:03）**\n"
            f"口播：{'字' * 24}\n"
            "[画面：主播正面特写]\n"
        )
        assert not speech_rate_hits(at_7_0)
        assert speech_rate_hits(at_8_0)

    def test_empty_shot_is_reported(self) -> None:
        hits = speech_rate_hits(_EMPTY_SHOT_SAMPLE)
        assert [hit.kind for hit in hits] == ["speech_rate"]
        assert "空镜" in hits[0].detail

    def test_am03_fragment_triggers_all_three_new_hit_kinds(self) -> None:
        kinds = {hit.kind for hit in draft_quality_violations(_AM03_SAMPLE)}
        assert {"shot_count_mismatch", "shot_numbering", "speech_rate"} <= kinds

    def test_unsourced_universal_claim_is_flagged(self) -> None:
        hits = unsourced_universal_claim_hits("说个扎心的事——大部分品牌播客，做了几期就停了。")
        assert [hit.kind for hit in hits] == ["unsourced_evidence"]
        assert hits[0].detail == "大部分"

    def test_universal_claim_with_source_in_same_sentence_is_allowed(self) -> None:
        assert not unsourced_universal_claim_hits("据一份行业报告，大部分品牌播客做了几期就停了。")

    def test_fabricated_episode_and_months_are_flagged(self) -> None:
        hits = fabricated_number_hits("文字贴纸：「第7期 · 最后更新：8个月前」")
        assert [hit.kind for hit in hits] == ["unsourced_evidence", "unsourced_evidence"]
        assert [hit.text for hit in hits] == ["第7期", "8个月前"]

    def test_fabricated_number_with_source_in_same_sentence_is_allowed(self) -> None:
        assert not fabricated_number_hits("据节目报告，第7期最后更新在8个月前。")

    def test_fabricated_chinese_numeral_episode_is_flagged(self) -> None:
        hits = fabricated_number_hits("文字贴纸：「品牌播客，为什么总在第七期消失？」")
        assert [hit.kind for hit in hits] == ["unsourced_evidence"]
        assert hits[0].text == "第七期"

    def test_fabricated_chinese_numeral_episode_with_source_is_allowed(self) -> None:
        assert not fabricated_number_hits("据节目报告，为什么总在第七期消失。")

    def test_ordinary_narration_is_not_flagged(self) -> None:
        text = "我们做了三期节目，最近刚更新。"
        assert not unsourced_universal_claim_hits(text)
        assert not fabricated_number_hits(text)

    def test_universal_claim_and_number_reach_draft_quality_violations(self) -> None:
        text = "口播：大部分品牌播客做了几期就停了。\n文字贴纸：「第7期 · 最后更新：8个月前」"
        kinds = [hit.kind for hit in draft_quality_violations(text)]
        assert kinds.count("unsourced_evidence") >= 3

    def test_blind9_bulei_and_ban_nian_qian_are_flagged(self) -> None:
        text = "打开某书搜品牌播客，不少号最新一期，停在半年前。"
        assert unsourced_universal_claim_hits(text)
        assert [hit.text for hit in fabricated_number_hits(text)] == ["半年前"]
        kinds = [hit.kind for hit in draft_quality_violations(text)]
        assert kinds.count("unsourced_evidence") >= 2

    def test_blind9_bulei_ban_nian_qian_with_source_are_allowed(self) -> None:
        text = "据一份行业报告，不少号最新一期停在半年前。"
        assert not unsourced_universal_claim_hits(text)
        assert not fabricated_number_hits(text)

    def test_timeline_chars_per_second_too_fast_is_flagged(self) -> None:
        text = f"**【0:04-0:30】**\n口播：{'字' * 178}\n"
        hits = timeline_chars_per_second_hits(text)
        assert [hit.kind for hit in hits] == ["timeline_chars_per_second"]
        assert "6.8字/秒" in hits[0].detail
        assert ">" in hits[0].detail

    def test_timeline_chars_per_second_normal_rate_passes(self) -> None:
        text = f"**【0:04-0:30】**\n口播：{'字' * 104}\n"
        assert not timeline_chars_per_second_hits(text)

    def test_timeline_chars_per_second_too_slow_is_flagged(self) -> None:
        text = "**【0:04-0:30】**\n口播：只有十个字。\n"
        hits = timeline_chars_per_second_hits(text)
        assert [hit.kind for hit in hits] == ["timeline_chars_per_second"]
        assert "<" in hits[0].detail
