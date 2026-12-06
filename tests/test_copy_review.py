"""Tests for G2CopyReview gate — 5-round structural copy quality review."""

from __future__ import annotations

from typing import Any

from automedia.gates.base import BaseGate, _registry
from automedia.gates.copy_review import (
    _CHECK_NAMES,
    G2CopyReview,
    _check_clarity,
    _check_evidence,
    _check_so_what,
    _check_specificity,
    _check_tone,
    _rewrite_content,
)
from automedia.gates.llm_helpers import G2CheckResult
from tests.mock_llm import mock_llm_failure, mock_llm_response

# ---------------------------------------------------------------------------
# Fixtures / helpers
# ---------------------------------------------------------------------------

_CLEAN_CONTENT = (
    "Our team reduced onboarding time by 40% over six months. "
    "New hires reach full productivity in two weeks instead of five. "
    "For example, the Berlin office cut ramp-up from 35 days to 14. "
    "This leads to faster project delivery and lower training costs."
)


def _make_context(
    *,
    content: str = _CLEAN_CONTENT,
    brand_profile: dict[str, Any] | None = None,
    mock_results: dict[str, dict[str, Any]] | None = None,
    config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a gate_context dict with sensible defaults."""
    ctx: dict[str, Any] = {"content": content}
    if brand_profile is not None:
        ctx["brand_profile"] = brand_profile
    if mock_results is not None:
        ctx["_mock_results"] = mock_results
    if config is not None:
        ctx["config"] = config
    return ctx


def _all_pass_mock() -> dict[str, dict[str, Any]]:
    """Return mock results where every check passes."""
    return {name: {"passed": True, "detail": "ok"} for name in _CHECK_NAMES}


def _fail_check(name: str, detail: str = "failed") -> dict[str, dict[str, Any]]:
    """Return mock results where *name* fails and the rest pass."""
    results = _all_pass_mock()
    results[name] = {"passed": False, "detail": detail}
    return results


# =========================================================================
# Gate metadata & registration
# =========================================================================


class TestG2CopyReviewMetadata:
    """G2CopyReview has correct gate_name, failure_mode, and is registered."""

    def test_gate_name(self) -> None:
        gate = G2CopyReview()
        assert gate.gate_name == "G2"

    def test_failure_mode_is_rewrite(self) -> None:
        gate = G2CopyReview()
        assert gate.failure_mode == "retry"

    def test_is_base_gate_subclass(self) -> None:
        assert issubclass(G2CopyReview, BaseGate)

    def test_auto_registered_in_registry(self) -> None:
        assert "G2" in _registry
        assert _registry.get("G2") is G2CopyReview


# =========================================================================
# Mock-driven execute() tests
# =========================================================================


class TestG2MockDriven:
    """execute() respects _mock_results for deterministic testing."""

    def test_all_checks_pass(self) -> None:
        """All 5 mock checks pass → overall passed=True."""
        ctx = _make_context(mock_results=_all_pass_mock())
        result = G2CopyReview().execute(ctx)

        assert result["passed"] is True
        assert result["gate"] == "G2"
        assert result["error"] is None
        assert result["modified_content"] is None
        assert len(result["checks"]) == 5

    def test_single_check_failure(self) -> None:
        """Any single check failure → overall passed=False."""
        ctx = _make_context(mock_results=_fail_check("clarity"))
        result = G2CopyReview().execute(ctx)

        assert result["passed"] is False
        assert result["gate"] == "G2"
        failed = [c for c in result["checks"] if not c["passed"]]
        assert len(failed) == 1
        assert failed[0]["name"] == "clarity"

    def test_modified_content_none_on_failure(self) -> None:
        """Deterministic failures report only — they never rewrite (#762)."""
        ctx = _make_context(
            content="Some text here.",
            mock_results=_fail_check("tone"),
        )
        result = G2CopyReview().execute(ctx)

        assert result["passed"] is False
        assert result["modified_content"] is None
        failed = [c for c in result["checks"] if not c["passed"]]
        assert [c["name"] for c in failed] == ["tone"]

    def test_all_checks_fail(self) -> None:
        """All 5 checks fail → overall passed=False."""
        fail_all = {name: {"passed": False, "detail": "bad"} for name in _CHECK_NAMES}
        ctx = _make_context(mock_results=fail_all)
        result = G2CopyReview().execute(ctx)

        assert result["passed"] is False
        assert len(result["checks"]) == 5
        assert all(not c["passed"] for c in result["checks"])

    def test_mock_detail_propagated(self) -> None:
        """Mock detail strings appear verbatim in result."""
        mock = _all_pass_mock()
        mock["so_what"] = {"passed": False, "detail": "custom detail xyz"}
        ctx = _make_context(mock_results=mock)
        result = G2CopyReview().execute(ctx)

        sw = next(c for c in result["checks"] if c["name"] == "so_what")
        assert sw["detail"] == "custom detail xyz"


# =========================================================================
# Real-logic tests — one per review round
# =========================================================================


class TestG2RealClarity:
    """Real detection of clarity issues."""

    def test_jargon_detected(self) -> None:
        result = _check_clarity("We leverage synergy to deliver scalable solutions.")
        assert result["passed"] is False
        assert "jargon" in result["detail"]

    def test_vague_words_detected(self) -> None:
        result = _check_clarity("It was really very quite good actually.")
        assert result["passed"] is False
        assert "vague" in result["detail"]

    def test_long_sentence_detected(self) -> None:
        long = " ".join(["word"] * 40) + "."
        result = _check_clarity(long)
        assert result["passed"] is False
        assert "35 words" in result["detail"]

    def test_clean_content_passes(self) -> None:
        result = _check_clarity(_CLEAN_CONTENT)
        assert result["passed"] is True


class TestG2ClarityChinese:
    """中文判据：按字符而不是空白分词（#375）。

    中文没有空格分词，``len(sent.split())`` 会把整句算成 1 个"词"，带 markdown
    空格的脚本行又会被算成几十个"词"。此前中文短视频脚本因此恒定判失败，质量环
    三次重试后触发 level-2，每轮 5–10 分钟仍然挂。
    """

    def test_short_chinese_script_passes(self) -> None:
        content = "三个人管六个账号，排期全靠一张嘴？难怪总在最后一刻赶稿。"
        result = _check_clarity(content)
        assert result["passed"] is True, result["detail"]

    def test_chinese_markdown_script_does_not_trip_word_count(self) -> None:
        """带 `##`/`###` 的脚本行不能被数成"超长英文句"。"""
        content = (
            "## 抖音短视频脚本：小团队内容排期的实用做法\n\n"
            "### 黄金开头\n\n"
            "三个人管六个账号，排期全靠一张嘴？难怪总在最后一刻赶稿。\n"
        )
        result = _check_clarity(content)
        assert result["passed"] is True, result["detail"]

    def test_genuinely_rambling_chinese_sentence_fails(self) -> None:
        long = "这是一句非常冗长而且没有断句的中文表述用来测试字符阈值是否生效" * 4
        result = _check_clarity(long)
        assert result["passed"] is False
        assert "70 characters" in result["detail"]

    def test_english_rule_unchanged(self) -> None:
        long = " ".join(["word"] * 40) + "."
        result = _check_clarity(long)
        assert result["passed"] is False
        assert "35 words" in result["detail"]


class TestG2RealTone:
    """Real detection of tone mismatches."""

    def test_professional_conflicts_with_casual(self) -> None:
        ctx_content = "Hey, this is awesome and cool stuff!"
        result = _check_tone(ctx_content, {"tone": "professional"})
        assert result["passed"] is False
        assert "conflicting" in result["detail"]

    def test_matching_tone_passes(self) -> None:
        ctx_content = "Therefore, the established process has proven effective."
        result = _check_tone(ctx_content, {"tone": "professional"})
        assert result["passed"] is True

    def test_no_brand_profile_passes(self) -> None:
        result = _check_tone("Some content.", None)
        assert result["passed"] is True

    def test_no_tone_key_passes(self) -> None:
        result = _check_tone("Some content.", {"language": "en"})
        assert result["passed"] is True


class TestG2RealSoWhat:
    """Real detection of 'So what?' value gaps."""

    def test_value_indicators_pass(self) -> None:
        content = "This reduces costs by 30% and improves efficiency for your team."
        result = _check_so_what(content)
        assert result["passed"] is True

    def test_question_answer_pattern_passes(self) -> None:
        content = "Why does this matter? Because it saves you hours of manual work each week."
        result = _check_so_what(content)
        assert result["passed"] is True

    def test_no_value_fails(self) -> None:
        content = "We launched a new product last quarter. The team worked hard on it."
        result = _check_so_what(content)
        assert result["passed"] is False
        assert "why should" in result["detail"].lower()


class TestG2SoWhatChinese:
    """中文价值词表（#375）：英文关键词永远匹配不到中文内容。"""

    def test_chinese_value_words_pass(self) -> None:
        content = "这套模板能帮团队省下排版时间，效率翻倍，成本还降了一半。"
        result = _check_so_what(content)
        assert result["passed"] is True, result["detail"]

    def test_chinese_without_value_words_fails(self) -> None:
        content = "我们上周发布了新产品。团队为此付出了很多努力。"
        result = _check_so_what(content)
        assert result["passed"] is False
        assert "why should" in result["detail"].lower()

    def test_chinese_question_answer_pattern_passes(self) -> None:
        content = "为什么排期总在最后一刻崩？因为没有人把重复动作固定下来。"
        result = _check_so_what(content)
        assert result["passed"] is True


class TestG2RealEvidence:
    """Real detection of unsupported claims."""

    def test_claim_with_data_passes(self) -> None:
        content = (
            "Studies show this is the best approach. Data from 2024 confirms a 25% improvement."
        )
        result = _check_evidence(content)
        assert result["passed"] is True

    def test_claim_without_data_fails(self) -> None:
        content = "This is the best product available. It is well-known for quality."
        result = _check_evidence(content)
        assert result["passed"] is False
        assert "no supporting data" in result["detail"]

    def test_no_claims_passes(self) -> None:
        content = "We launched the product on Monday. The team celebrated."
        result = _check_evidence(content)
        assert result["passed"] is True


class TestG2RealSpecificity:
    """Real detection of abstract vs concrete language."""

    def test_abstract_without_concrete_fails(self) -> None:
        content = "Our innovative, game-changing, revolutionary solution transforms your business."
        result = _check_specificity(content)
        assert result["passed"] is False
        assert "abstract" in result["detail"]

    def test_abstract_with_concrete_passes(self) -> None:
        content = (
            "Our innovative approach cut costs by 40% in 3 months,"
            " for example in the Berlin office."
        )
        result = _check_specificity(content)
        assert result["passed"] is True

    def test_no_abstract_passes(self) -> None:
        content = "The team finished on time. Results were strong."
        result = _check_specificity(content)
        assert result["passed"] is True


# =========================================================================
# Rewrite / modification tests
# =========================================================================


class TestG2Rewrite:
    """_rewrite_content produces cleaner output."""

    def test_replaces_leverage_with_use(self) -> None:
        result = _rewrite_content("We leverage modern tools.")
        assert "leverage" not in result.lower()
        assert "use" in result.lower()

    def test_replaces_synergy_with_teamwork(self) -> None:
        result = _rewrite_content("The synergy between teams was strong.")
        assert "synergy" not in result.lower()
        assert "teamwork" in result.lower()

    def test_softens_innovative(self) -> None:
        result = _rewrite_content("Our innovative platform delivers results.")
        assert "innovative" not in result.lower()
        assert "new" in result.lower()

    def test_removes_vague_words(self) -> None:
        result = _rewrite_content("It was really very good.")
        assert "really" not in result.lower()
        assert "very" not in result.lower()

    def test_softens_game_changing(self) -> None:
        result = _rewrite_content("This game-changing tool helps teams.")
        assert "game-changing" not in result.lower()
        assert "significant" in result.lower()


class TestG2RewriteLongCjkSentence:
    """#597: the rewrite must actually split the sentence clarity flags.

    Before this, ``_check_clarity`` reported "1 sentence(s) exceed 70
    characters" but ``_rewrite_content`` had no splitting step, so every LLM
    retry re-failed on the identical sentence and the quality loop never
    converged.
    """

    _PUNCT = "，。；、！？!?;"

    @classmethod
    def _without_punct(cls, text: str) -> str:
        return "".join(ch for ch in text if ch not in cls._PUNCT and not ch.isspace())

    def test_long_chinese_sentence_with_commas_is_split(self) -> None:
        """90+ char sentence with commas → clarity passes after rewrite."""
        content = (
            "我们把这套流程拆成了三个清晰明确的步骤，第一步是把每天重复的动作固定成团队都能照做的标准模板，"
            "第二步是让每一次排期都留下记录方便随时回查，第三步是用每周的数据回看产出并调整下一步的重点。"
        )
        assert _check_clarity(content)["passed"] is False, "fixture must start red"

        rewritten = _rewrite_content(content)

        assert _check_clarity(rewritten)["passed"] is True, _check_clarity(rewritten)["detail"]
        # Only punctuation changed — no sentence may be dropped to go green.
        assert abs(len(rewritten) - len(content)) / len(content) < 0.20
        assert self._without_punct(rewritten) == self._without_punct(content)

    def test_long_chinese_sentence_without_punctuation_stays_red(self) -> None:
        """No legal cut exists → keep the sentence as-is, do not fake a split."""
        content = (
            "这是一句非常冗长而且完全没有断句的中文表述用来测试字符阈值是否生效而且还要更长一些"
            "避免被误判成短句子同时确保它确实超过了七十个字符的界限继续写下去凑够长度还要再加一点内容"
            "让它稳定超过一百二十个字符这样才能真正覆盖到负分支所要求的场景并且保持不变"
        )
        rewritten = _rewrite_content(content)

        assert _check_clarity(rewritten)["passed"] is False
        assert rewritten == content

    def test_short_chinese_sentence_untouched(self) -> None:
        """A sentence already within the limit is never re-punctuated."""
        content = "三个人管六个账号，排期全靠一张嘴？难怪总在最后一刻赶稿。"
        assert _rewrite_content(content) == content

    def test_english_long_sentence_rule_unchanged(self) -> None:
        """The word-based English rule is not touched by the CJK split."""
        content = " ".join(["word"] * 40) + "."
        assert _rewrite_content(content) == content


# =========================================================================
# Result structure
# =========================================================================


class TestG2ResultStructure:
    """Returned dict always has the expected keys and types."""

    def test_result_has_all_required_keys(self) -> None:
        ctx = _make_context(mock_results=_all_pass_mock())
        result = G2CopyReview().execute(ctx)

        assert "passed" in result
        assert "gate" in result
        assert "checks" in result
        assert "modified_content" in result
        assert "error" in result

    def test_checks_have_correct_structure(self) -> None:
        ctx = _make_context(mock_results=_all_pass_mock())
        result = G2CopyReview().execute(ctx)

        for check in result["checks"]:
            assert "name" in check
            assert "passed" in check
            assert "detail" in check
            assert isinstance(check["passed"], bool)
            assert isinstance(check["detail"], str)

    def test_all_five_checks_present(self) -> None:
        ctx = _make_context(mock_results=_all_pass_mock())
        result = G2CopyReview().execute(ctx)

        check_names = [c["name"] for c in result["checks"]]
        assert check_names == _CHECK_NAMES


# =========================================================================
# Edge cases
# =========================================================================


class TestG2EdgeCases:
    """Edge-case handling."""

    def test_missing_context_keys(self) -> None:
        """Empty gate_context doesn't crash — uses defaults."""
        result = G2CopyReview().execute({})
        assert result["gate"] == "G2"
        assert isinstance(result["checks"], list)
        assert len(result["checks"]) == 5

    def test_empty_content_all_pass(self) -> None:
        """Empty content → all checks pass (nothing to detect)."""
        result = G2CopyReview().execute({"content": ""})
        assert result["passed"] is True
        assert result["modified_content"] is None

    def test_clean_content_all_pass(self) -> None:
        """Clean, well-written content passes all 5 checks."""
        ctx = _make_context(content=_CLEAN_CONTENT)
        result = G2CopyReview().execute(ctx)
        assert result["passed"] is True
        assert result["modified_content"] is None

    def test_modified_content_none_when_all_pass(self) -> None:
        """When all checks pass, modified_content is None."""
        ctx = _make_context(mock_results=_all_pass_mock())
        result = G2CopyReview().execute(ctx)
        assert result["modified_content"] is None

    def test_red_line_gate_failure_returns_failed_status(self) -> None:
        """Red Line: gate failure is detectable via passed=False."""
        fail_all = {name: {"passed": False, "detail": "bad"} for name in _CHECK_NAMES}
        ctx = _make_context(mock_results=fail_all)
        result = G2CopyReview().execute(ctx)
        assert result["passed"] is False
        assert result["gate"] == "G2"

    def test_all_5_rounds_covered(self) -> None:
        """Red Line 4: all 5 review rounds are present as checks."""
        assert len(_CHECK_NAMES) == 5
        expected = {"clarity", "tone", "so_what", "evidence", "specificity"}
        assert set(_CHECK_NAMES) == expected


# =========================================================================
# LLM evaluation path tests
# =========================================================================


class TestG2LlmPath:
    """execute() with enable_llm=True uses LLM evaluation."""

    def test_llm_method_selected(self) -> None:
        """When LLM returns data, method='llm' is set."""
        data = G2CheckResult(passed=True, issues=[], tone_score=0.9, brand_compliance=True)
        ctx = _make_context(config={"enable_llm": True})
        with mock_llm_response(data):
            result = G2CopyReview().execute(ctx)
        assert result["method"] == "llm"

    def test_llm_passed_true(self) -> None:
        """LLM returning passed=True → result passed=True."""
        data = G2CheckResult(passed=True, issues=[], tone_score=1.0, brand_compliance=True)
        ctx = _make_context(config={"enable_llm": True})
        with mock_llm_response(data):
            result = G2CopyReview().execute(ctx)
        assert result["passed"] is True

    def test_llm_passed_false(self) -> None:
        """LLM returning passed=False → result passed=False."""
        data = G2CheckResult(
            passed=False,
            issues=["tone mismatch"],
            tone_score=0.3,
            brand_compliance=False,
        )
        ctx = _make_context(config={"enable_llm": True})
        with mock_llm_response(data):
            result = G2CopyReview().execute(ctx)
        assert result["passed"] is False

    def test_llm_tone_score_propagated(self) -> None:
        """tone_score from LLM appears in result."""
        data = G2CheckResult(passed=True, issues=[], tone_score=0.85, brand_compliance=True)
        ctx = _make_context(config={"enable_llm": True})
        with mock_llm_response(data):
            result = G2CopyReview().execute(ctx)
        assert result["tone_score"] == 0.85

    def test_llm_brand_compliance_propagated(self) -> None:
        """brand_compliance from LLM appears in result."""
        data = G2CheckResult(passed=True, issues=[], tone_score=1.0, brand_compliance=False)
        ctx = _make_context(config={"enable_llm": True})
        with mock_llm_response(data):
            result = G2CopyReview().execute(ctx)
        assert result["brand_compliance"] is False

    def test_llm_result_has_extra_keys(self) -> None:
        """LLM path result includes method, tone_score, brand_compliance."""
        data = G2CheckResult(passed=True, issues=[], tone_score=0.9, brand_compliance=True)
        ctx = _make_context(config={"enable_llm": True})
        with mock_llm_response(data):
            result = G2CopyReview().execute(ctx)
        assert "method" in result
        assert "tone_score" in result
        assert "brand_compliance" in result
        assert result["gate"] == "G2"
        assert "checks" in result

    def test_llm_modified_content_present_on_failure(self) -> None:
        """When LLM says passed=False, the rewrite still happens (LLM path)."""
        data = G2CheckResult(
            passed=False,
            issues=["brand violation"],
            tone_score=0.2,
            brand_compliance=False,
        )
        original = "We leverage synergy to deliver scalable solutions."
        ctx = _make_context(content=original, config={"enable_llm": True})
        with mock_llm_response(data):
            result = G2CopyReview().execute(ctx)
        assert result["modified_content"] is not None
        assert isinstance(result["modified_content"], str)
        assert result["modified_content"] != original
        assert "synergy" not in result["modified_content"]

    def test_llm_modified_content_none_when_all_pass(self) -> None:
        """When LLM says passed=True, modified_content is None."""
        data = G2CheckResult(passed=True, issues=[], tone_score=1.0, brand_compliance=True)
        ctx = _make_context(config={"enable_llm": True})
        with mock_llm_response(data):
            result = G2CopyReview().execute(ctx)
        assert result["modified_content"] is None


# =========================================================================
# LLM failure → deterministic fallback tests
# =========================================================================


class TestG2LlmFallback:
    """LLM failure falls back to deterministic evaluation."""

    def test_llm_failure_sets_deterministic_method(self) -> None:
        """When LLM fails, method='deterministic'."""
        ctx = _make_context(config={"enable_llm": True})
        with mock_llm_failure():
            result = G2CopyReview().execute(ctx)
        assert result["method"] == "deterministic"

    def test_llm_failure_produces_five_checks(self) -> None:
        """Fallback produces 5 deterministic checks with correct names."""
        ctx = _make_context(config={"enable_llm": True})
        with mock_llm_failure():
            result = G2CopyReview().execute(ctx)
        assert "checks" in result
        check_names = [c["name"] for c in result["checks"]]
        assert check_names == _CHECK_NAMES
        assert len(result["checks"]) == 5

    def test_llm_failure_content_checked(self) -> None:
        """Fallback correctly detects issues in content."""
        ctx = _make_context(
            content="We leverage synergy to deliver scalable solutions.",
            config={"enable_llm": True},
        )
        with mock_llm_failure():
            result = G2CopyReview().execute(ctx)
        # Deterministic check should find jargon issues
        assert "passed" in result


# =========================================================================
# enable_llm=False tests (pure deterministic path)
# =========================================================================


class TestG2EnableLlmFalse:
    """enable_llm=False uses only deterministic evaluation."""

    def test_no_llm_extra_keys(self) -> None:
        """Without LLM, result has no method/tone_score/brand_compliance."""
        ctx = _make_context(config={"enable_llm": False})
        result = G2CopyReview().execute(ctx)
        assert "method" not in result
        assert "tone_score" not in result
        assert "brand_compliance" not in result

    def test_deterministic_checks_always_run(self) -> None:
        """enable_llm=False still produces 5 checks."""
        ctx = _make_context(config={"enable_llm": False})
        result = G2CopyReview().execute(ctx)
        check_names = [c["name"] for c in result["checks"]]
        assert check_names == _CHECK_NAMES

    def test_clean_content_passes(self) -> None:
        """Clean content passes with enable_llm=False."""
        ctx = _make_context(content=_CLEAN_CONTENT, config={"enable_llm": False})
        result = G2CopyReview().execute(ctx)
        assert result["passed"] is True
        assert result["modified_content"] is None

    def test_mock_results_take_priority(self) -> None:
        """Mock results take priority even when enable_llm=False."""
        ctx = _make_context(
            mock_results=_fail_check("clarity"),
            config={"enable_llm": False},
        )
        result = G2CopyReview().execute(ctx)
        assert result["passed"] is False
        failed = [c for c in result["checks"] if not c["passed"]]
        assert len(failed) == 1
        assert failed[0]["name"] == "clarity"

    def test_deterministic_failure_does_not_rewrite(self) -> None:
        """#762: a real deterministic failure reports only — no rewrite.

        ``modified_content`` must stay ``None`` and the failing checks must be
        preserved so the engine's retry/Level-2 path owns remediation.
        """
        ctx = _make_context(
            content="We leverage synergy to deliver scalable solutions.",
            config={"enable_llm": False},
        )
        result = G2CopyReview().execute(ctx)

        assert result["passed"] is False
        assert result["modified_content"] is None
        failed = [c for c in result["checks"] if not c["passed"]]
        assert "clarity" in [c["name"] for c in failed]
        clarity = next(c for c in failed if c["name"] == "clarity")
        assert "jargon" in clarity["detail"]


class TestG2ContentPlaceholderSkip:
    """G2 treats the runner's no-article placeholder as "nothing to review"."""

    def test_placeholder_content_is_skipped(self) -> None:
        from automedia.gates._context import CONTENT_PLACEHOLDER_PREFIX

        ctx = _make_context(content=f"{CONTENT_PLACEHOLDER_PREFIX} qa_only mode]")
        result = G2CopyReview().execute(ctx)

        assert result["passed"] is True
        assert result["status"] == "skipped"
        assert result["checks"] == []

    def test_placeholder_wins_over_mock_results(self) -> None:
        from automedia.gates._context import CONTENT_PLACEHOLDER_PREFIX

        ctx = _make_context(
            content=f"{CONTENT_PLACEHOLDER_PREFIX} qa_only mode]",
            mock_results=_fail_check("clarity"),
        )
        result = G2CopyReview().execute(ctx)

        assert result["status"] == "skipped"

    def test_runner_prefix_matches_gate_constant(self) -> None:
        from automedia.gates._context import CONTENT_PLACEHOLDER_PREFIX
        from automedia.pipelines.runner import _CONTENT_PLACEHOLDER_PREFIX

        assert _CONTENT_PLACEHOLDER_PREFIX == CONTENT_PLACEHOLDER_PREFIX
