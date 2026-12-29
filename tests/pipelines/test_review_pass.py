"""Bounded semantic review-and-revise pass tests (M5.4 B)."""

from __future__ import annotations

import json
from typing import Any

import pytest

from automedia.pipelines import review_pass
from automedia.pipelines.review_pass import review_and_revise
from automedia.prompts.draft_quality import timeline_chars_per_second_hits

_CLEAN_CONTENT = "# 标题\n\n小团队选内容工具，先看总成本，再看单月价格。\n"
_REVIEWER_MARKER = "资深内容审校"
_VIOLATING_SPEECH = (
    "**镜头1（0:00-0:03）**\n"
    "口播：这是开头语速快得根本来不及听完我还没有说完就已经结束了观众根本听不清。\n"
    "[画面：主播正面特写]\n"
)


def _review_json(issues: list[dict[str, str]]) -> str:
    return json.dumps({"issues": issues}, ensure_ascii=False)


def _is_reviewer_call(kwargs: dict[str, Any]) -> bool:
    prompt = str(kwargs.get("system_prompt") or "")
    return _REVIEWER_MARKER in prompt


class TestReviewAndRevise:
    def test_single_round_issue_is_rewritten_clean_within_max_rounds(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        calls: list[str] = []

        def fake_llm(prompt: str, **kwargs: Any) -> str:
            if _is_reviewer_call(kwargs):
                calls.append("review")
                return _review_json(
                    [
                        {
                            "kind": "unsupported_claim",
                            "quote": "这些工具都更快",
                            "fix": "去掉无据的速度断言",
                        }
                    ]
                )
            calls.append("rewrite")
            return _CLEAN_CONTENT

        monkeypatch.setattr(review_pass, "llm_complete", fake_llm)

        content, issues = review_and_revise(
            "# 标题\n\n这些工具都更快。\n\n小团队选内容工具怎么选。\n",
            topic="内容工具怎么选",
            config={},
            max_rounds=1,
        )

        assert content == _CLEAN_CONTENT
        assert issues == []
        assert calls == ["review", "rewrite"]

    def test_persistent_issue_calls_review_at_most_max_rounds(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        review_calls = 0
        rewrite_calls = 0

        def fake_llm(prompt: str, **kwargs: Any) -> str:
            nonlocal review_calls, rewrite_calls
            if _is_reviewer_call(kwargs):
                review_calls += 1
                return _review_json(
                    [
                        {
                            "kind": "off_brief",
                            "quote": "跑题了",
                            "fix": "回到选题",
                        }
                    ]
                )
            rewrite_calls += 1
            return _CLEAN_CONTENT

        monkeypatch.setattr(review_pass, "llm_complete", fake_llm)

        content, _issues = review_and_revise(
            "# 标题\n\n跑题了，来说点别的。\n\n小团队选内容工具怎么选。\n",
            topic="内容工具怎么选",
            config={},
            max_rounds=2,
        )

        assert content == _CLEAN_CONTENT
        assert review_calls == 2
        assert rewrite_calls == 2

    def test_no_issue_does_not_rewrite(self, monkeypatch: pytest.MonkeyPatch) -> None:
        calls: list[str] = []

        def fake_llm(prompt: str, **kwargs: Any) -> str:
            if _is_reviewer_call(kwargs):
                calls.append("review")
                return _review_json([])
            calls.append("rewrite")
            return "should not be used"

        monkeypatch.setattr(review_pass, "llm_complete", fake_llm)

        content, issues = review_and_revise(
            _CLEAN_CONTENT,
            topic="内容工具怎么选",
            config={},
            max_rounds=2,
        )

        assert content == _CLEAN_CONTENT
        assert issues == []
        assert calls == ["review"]

    def test_deterministic_violation_is_fed_to_rewrite_without_semantic_issue(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        calls: list[str] = []
        rewrite_messages: list[str] = []

        def fake_llm(prompt: str, **kwargs: Any) -> str:
            if _is_reviewer_call(kwargs):
                calls.append("review")
                return _review_json([])
            calls.append("rewrite")
            rewrite_messages.append(prompt)
            return _CLEAN_CONTENT

        monkeypatch.setattr(review_pass, "llm_complete", fake_llm)

        content, issues = review_and_revise(
            _VIOLATING_SPEECH,
            topic="内容工具怎么选",
            config={},
            max_rounds=2,
        )

        assert content == _CLEAN_CONTENT
        assert issues == []
        assert calls == ["rewrite"]
        assert len(rewrite_messages) == 1
        assert "speech_rate" in rewrite_messages[0]
        assert "字数÷时长" in rewrite_messages[0] or "字/秒" in rewrite_messages[0]

    def test_persistent_violation_reports_speech_rate_after_max_rounds(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        review_calls = 0
        rewrite_calls = 0

        def fake_llm(prompt: str, **kwargs: Any) -> str:
            nonlocal review_calls, rewrite_calls
            if _is_reviewer_call(kwargs):
                review_calls += 1
                return _review_json([])
            rewrite_calls += 1
            return _VIOLATING_SPEECH

        monkeypatch.setattr(review_pass, "llm_complete", fake_llm)

        content, issues = review_and_revise(
            _VIOLATING_SPEECH,
            topic="内容工具怎么选",
            config={},
            max_rounds=2,
        )

        assert content == _VIOLATING_SPEECH
        assert review_calls == 0
        assert rewrite_calls == 2
        assert any("speech_rate" in issue for issue in issues)

    def test_invalid_json_returns_original_without_raising(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        calls: list[str] = []

        def fake_llm(prompt: str, **kwargs: Any) -> str:
            if _is_reviewer_call(kwargs):
                calls.append("review")
                return "这不是 JSON"
            calls.append("rewrite")
            return _CLEAN_CONTENT

        monkeypatch.setattr(review_pass, "llm_complete", fake_llm)
        original = "今天聊聊怎么选工具。\n"

        content, issues = review_and_revise(
            original,
            topic="内容工具怎么选",
            config={},
            max_rounds=2,
        )

        assert content == original
        assert issues == []
        assert calls == ["review"]

    def test_oversized_rewrite_is_rejected(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        rewrite_calls = 0

        def fake_llm(prompt: str, **kwargs: Any) -> str:
            nonlocal rewrite_calls
            rewrite_calls += 1
            return _VIOLATING_SPEECH * 2

        monkeypatch.setattr(review_pass, "llm_complete", fake_llm)

        content, issues = review_and_revise(
            _VIOLATING_SPEECH,
            topic="内容工具怎么选",
            config={},
            max_rounds=1,
        )

        assert content == _VIOLATING_SPEECH
        assert rewrite_calls == 1
        assert any("speech_rate" in issue for issue in issues)

    def test_timeline_chars_per_second_hit_triggers_rewrite_and_clears(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        overlong_shot4 = "字" * 57
        draft = (
            "# 标题\n\n"
            f"**镜头1（0:00-0:09）**\n口播：{'字' * 30}\n[画面：分镜一]\n\n"
            f"**镜头2（0:09-0:18）**\n口播：{'字' * 30}\n[画面：分镜二]\n\n"
            f"**镜头3（0:18-0:27）**\n口播：{'字' * 30}\n[画面：分镜三]\n\n"
            f"**镜头4（0:27-0:35）**\n口播：{overlong_shot4}\n[画面：分镜四]\n"
        )
        fixed = draft.replace("0:27-0:35", "0:27-0:41")
        assert len(timeline_chars_per_second_hits(draft)) == 1
        assert "7.1字/秒" in timeline_chars_per_second_hits(draft)[0].detail

        rewrite_messages: list[str] = []

        def fake_llm(prompt: str, **kwargs: Any) -> str:
            rewrite_messages.append(prompt)
            return fixed

        monkeypatch.setattr(review_pass, "llm_complete", fake_llm)

        content, issues = review_and_revise(
            draft,
            topic="内容工具怎么选",
            config={},
            max_rounds=2,
        )

        assert content == fixed
        assert issues == []
        assert timeline_chars_per_second_hits(content) == []
        assert len(rewrite_messages) == 1
        assert "timeline_chars_per_second[0:27-0:35]" in rewrite_messages[0]
        assert "只许调整该段时间轴时长或删减口播字数" in rewrite_messages[0]

    def test_llm_error_returns_original_without_raising(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        def fake_llm(prompt: str, **kwargs: Any) -> str:
            raise RuntimeError("boom")

        monkeypatch.setattr(review_pass, "llm_complete", fake_llm)
        original = "今天聊聊怎么选工具。\n"

        content, issues = review_and_revise(
            original,
            topic="内容工具怎么选",
            config={},
            max_rounds=2,
        )

        assert content == original
        assert "review_pass_error" in issues[0]
