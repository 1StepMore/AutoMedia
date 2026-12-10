"""#802 — G0 must not fail advice/imperative sentences or bare superlatives.

``_find_verifiable_assertions`` is the deterministic fail scope of the
plausibility check.  These tests pin its boundaries:

* advice wording (「应该」「建议」…) with no number is not a world-fact claim;
* a bare superlative (「表现最好的内容」) is relative, not a ranking claim;
* quantified promises, time promises and scoped rankings still fail.
"""

from __future__ import annotations

import pytest

from automedia.gates.fact_check import _find_verifiable_assertions, _is_advice_sentence


class TestAdviceSentences:
    def test_advice_with_bare_superlative_is_not_a_failure(self) -> None:
        sentence = (
            "每个账号都应该有一个明确的「下一步」，并且在你表现最好的内容里反复、自然地提到它。"
        )
        assert _find_verifiable_assertions(sentence) == []

    def test_common_practice_with_bare_superlative_is_not_a_failure(self) -> None:
        sentence = (
            "一个常见的做法是：给账号设计一个明确的「下一步」，"
            "然后在你表现最好的内容里反复、自然地提到它。"
        )
        assert _find_verifiable_assertions(sentence) == []

    def test_ordinary_narrative_is_not_a_failure(self) -> None:
        sentence = "封面决定用户是否停下来，标题决定他们是否点进来。"
        assert _find_verifiable_assertions(sentence) == []

    def test_advice_helper_needs_marker_and_no_number(self) -> None:
        assert _is_advice_sentence("你应该保持稳定的更新节奏") is True
        assert _is_advice_sentence("建议每天发 3 条") is False


class TestStillFail:
    @pytest.mark.parametrize(
        "sentence",
        [
            "7 天见效",
            "转化率提升 300%",
        ],
    )
    def test_quantified_or_time_promise_still_fails(self, sentence: str) -> None:
        assert _find_verifiable_assertions(sentence) == [sentence]

    @pytest.mark.parametrize(
        "sentence",
        [
            "行业第一",
            "全球销量第一",
            "我们在行业最好的团队里",
        ],
    )
    def test_scoped_ranking_still_fails(self, sentence: str) -> None:
        assert _find_verifiable_assertions(sentence) == [sentence]

    def test_bare_superlative_without_scope_does_not_fail(self) -> None:
        assert _find_verifiable_assertions("这是最好的选择") == []
