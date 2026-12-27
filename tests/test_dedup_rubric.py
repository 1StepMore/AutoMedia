"""Rubric-locking tests for automedia.pool.dedup (R1–R6)."""

from __future__ import annotations

import pytest

from automedia.pool.dedup import TopicDeduplicator


@pytest.fixture
def dedup() -> TopicDeduplicator:
    return TopicDeduplicator()


class TestRubricRules:
    """Behaviour derived from the frozen topic-identity rubric."""

    def test_same_subject_same_action_reordered(self, dedup: TopicDeduplicator):
        assert dedup.is_duplicate("腾讯发布混元 3", ["混元 3 正式发布 腾讯"]) is True

    def test_same_subject_extra_prefix(self, dedup: TopicDeduplicator):
        assert dedup.is_duplicate("混元 3 发布", ["国内 AI 大模型 混元 3 发布"]) is True

    def test_same_subject_synonym_actions(self, dedup: TopicDeduplicator):
        assert dedup.is_duplicate("腾讯推出混元 3", ["腾讯发布混元 3"]) is True

    def test_added_detail_is_duplicate(self, dedup: TopicDeduplicator):
        assert (
            dedup.is_duplicate(
                "腾讯发布混元 3",
                ["腾讯发布混元 3 模型，支持长上下文"],
            )
            is True
        )

    def test_different_version_is_not_duplicate(self, dedup: TopicDeduplicator):
        assert dedup.is_duplicate("混元 3.1 更新", ["混元 3.0 更新"]) is False

    def test_different_year_is_not_duplicate(self, dedup: TopicDeduplicator):
        assert (
            dedup.is_duplicate("2025 年 AI 编程工具排行", ["2026 年 AI 编程工具排行"])
            is False
        )

    def test_different_price_number_is_not_duplicate(self, dedup: TopicDeduplicator):
        assert (
            dedup.is_duplicate(
                "腾讯发布混元 3，售价 10 元",
                ["腾讯发布混元 3，售价 20 元"],
            )
            is False
        )

    def test_same_subject_different_action_is_not_duplicate(
        self, dedup: TopicDeduplicator
    ):
        assert dedup.is_duplicate("混元 3 发布", ["混元 3 评测"]) is False
        assert dedup.is_duplicate("混元 3 发布", ["混元 3 涨价"]) is False
        assert dedup.is_duplicate("混元 3 定价", ["混元 3 安全漏洞"]) is False

    def test_different_subject_is_not_duplicate(self, dedup: TopicDeduplicator):
        assert dedup.is_duplicate("混元 3 发布", ["盘古 3 发布"]) is False
        assert dedup.is_duplicate("AI 编程工具对比", ["AI 绘画工具对比"]) is False

    def test_surface_differences_are_duplicate(self, dedup: TopicDeduplicator):
        assert dedup.is_duplicate("混元 3 发布", ["混元-3 发布"]) is True
        assert dedup.is_duplicate("混元 3 发布啦", ["混元 3 发布"]) is True
        assert dedup.is_duplicate("混元 3 发布（更正）", ["混元 3 发布"]) is True
        assert dedup.is_duplicate("混元 3 横评", ["混元 3 横评（2026 版）"]) is True

    def test_generic_only_is_not_duplicate_of_specific(
        self, dedup: TopicDeduplicator
    ):
        assert dedup.is_duplicate("AI", ["AI 编程工具对比"]) is False
        assert dedup.is_duplicate("AI 编程工具", ["AI 编程工具哪个好"]) is False
        assert dedup.is_duplicate("AI", ["AI"]) is True

    def test_empty_titles_are_not_duplicate(self, dedup: TopicDeduplicator):
        assert dedup.is_duplicate("", ["混元 3 发布"]) is False
        assert dedup.is_duplicate("混元 3 发布", [""]) is False
