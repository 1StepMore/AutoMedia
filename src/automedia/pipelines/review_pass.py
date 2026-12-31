"""Bounded semantic review-and-revise pass for generated drafts (M5.4 B).

A reviewer LLM call returns a structured issue list; a writer LLM call applies
a targeted rewrite; deterministic draft-quality checks then re-run.  The pass
is an enhancement, never a replacement for the fail-closed deterministic gate:
parse errors or LLM failures are logged and the original draft is returned so
the downstream quality gate still decides.
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any, NamedTuple

from structlog import get_logger

from automedia.core.llm_client import agent_stage, llm_complete
from automedia.prompts import load_prompt
from automedia.prompts.draft_quality import (
    SPEECH_RATE_MAX,
    TIMELINE_CHARS_PER_SECOND_MAX,
    TIMELINE_CHARS_PER_SECOND_MIN,
    correct_footer_stats,
    draft_quality_violations,
    normalize_timecodes,
    timeline_chars_per_second_hits,
)

log = get_logger(__name__)

_REVIEWER_PROMPT_PATH = Path(__file__).resolve().parent.parent / "prompts" / "reviewer.md"
_ALLOWED_KINDS: frozenset[str] = frozenset(
    {"unsupported_claim", "sticker_mismatch", "off_brief", "other"}
)


class ReviewIssue(NamedTuple):
    """One semantic issue reported by the reviewer."""

    kind: str
    quote: str
    fix: str


def _load_reviewer_prompt() -> str:
    return _REVIEWER_PROMPT_PATH.read_text(encoding="utf-8")


def _extract_json(raw: str) -> dict[str, Any]:
    text = (raw or "").strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    start = text.find("{")
    end = text.rfind("}")
    if start < 0 or end < start:
        raise ValueError("reviewer response does not contain a JSON object")
    data = json.loads(text[start : end + 1])
    if not isinstance(data, dict):
        raise ValueError("reviewer response JSON is not an object")
    return data


def _parse_issues(raw: str) -> list[ReviewIssue]:
    data = _extract_json(raw)
    raw_issues = data.get("issues")
    if not isinstance(raw_issues, list):
        raise ValueError("reviewer JSON missing 'issues' list")
    issues: list[ReviewIssue] = []
    for item in raw_issues:
        if not isinstance(item, dict):
            raise ValueError("reviewer issue entry is not an object")
        kind_value = item.get("kind", "other")
        if isinstance(kind_value, str) and kind_value in _ALLOWED_KINDS:
            kind = kind_value
        else:
            kind = "other"
        quote_value = item.get("quote", "")
        fix_value = item.get("fix", "")
        quote = quote_value if isinstance(quote_value, str) else str(quote_value)
        fix = fix_value if isinstance(fix_value, str) else str(fix_value)
        issues.append(ReviewIssue(kind, quote, fix))
    return issues


def _review_message(
    content: str,
    topic: str,
    source_content: str,
    violations: list[str] | None = None,
) -> str:
    message = f"选题：{topic}\n\n请审校以下稿件：\n---\n{content}\n---"
    if violations:
        rendered = "\n".join(f"- {violation}" for violation in violations)
        message += (
            "\n\n确定性质量违规（必须一并处理，给出具体 quote 与 fix）：\n"
            f"{rendered}"
        )
    if (source_content or "").strip():
        message += (
            "\n\n参考资料（判断是否有据时以它为准）：\n"
            f"{source_content[:3500]}"
        )
    return message


def _rewrite_message(
    content: str,
    topic: str,
    issues: list[ReviewIssue],
    source_content: str,
    violations: list[str] | None = None,
) -> str:
    payload = {
        "issues": [
            {"kind": issue.kind, "quote": issue.quote, "fix": issue.fix}
            for issue in issues
        ]
    }
    rendered_issues = json.dumps(payload, ensure_ascii=False)
    message = (
        f"选题：{topic}\n\n"
        "请根据下面的审校问题清单定向修订原文，只修改问题点到的地方，"
        "其余表述保持不变。输出完整修订稿本身，不要输出解释、问题清单或 Markdown 代码围栏。\n\n"
    )
    if violations:
        rendered_violations = "\n".join(f"- {violation}" for violation in violations)
        message += (
            "硬性约束（必须全部修掉）：\n"
            f"{rendered_violations}\n\n"
        )
    message += (
        f"审校问题清单：\n{rendered_issues}\n\n"
        f"原文：\n---\n{content}\n---"
    )
    if (source_content or "").strip():
        message += (
            "\n\n参考资料（只允许使用其中的事实和数字）：\n"
            f"{source_content[:3500]}"
        )
    return message


def _violation_rewrite_message(
    content: str,
    topic: str,
    violations: list[str],
    source_content: str,
) -> str:
    rendered = "\n".join(f"- {violation}" for violation in violations)
    message = (
        f"选题：{topic}\n\n"
        "请按下面硬性约束逐条修掉，其余不变；输出完整修订稿本身，"
        "不要输出解释、问题清单或 Markdown 代码围栏。\n\n"
        f"硬性约束（必须全部修掉）：\n{rendered}\n\n"
        f"原文：\n---\n{content}\n---"
    )
    if (source_content or "").strip():
        message += (
            "\n\n参考资料（只允许使用其中的事实和数字）：\n"
            f"{source_content[:3500]}"
        )
    return message


def _rewrite_accepted(rewritten: str, current: str) -> bool:
    if not rewritten.strip():
        return False
    return len(rewritten) <= 1.2 * len(current)


def _writer_system_prompt(config: dict[str, Any] | None) -> str:
    prompt = load_prompt("content_writer")
    if isinstance(config, dict):
        llm_cfg = config.get("llm")
        if isinstance(llm_cfg, dict):
            writer_cfg = llm_cfg.get("writer")
            if isinstance(writer_cfg, dict):
                writer_sys = writer_cfg.get("system_prompt")
                if isinstance(writer_sys, str) and writer_sys:
                    prompt = writer_sys
    return prompt


def _finalize(content: str) -> str:
    content = normalize_timecodes(content)
    return correct_footer_stats(content)


def _issue_description(issue: ReviewIssue) -> str:
    return f"{issue.kind}: {issue.quote} -> {issue.fix}"


def _violation_hint(kind: str, detail: str) -> str:
    if kind == "shot_numbering":
        match = re.search(r"1\.\.(\d+)", detail)
        end = match.group(1) if match else "N"
        return f"镜头编号必须 1..{end}，从 1 起连续递增，不跳号不重复"
    if kind == "speech_rate":
        return (
            f"该场景口播字数÷时长 ≤ {SPEECH_RATE_MAX} 字/秒（每镜至少 1 字/秒，避免空镜）"
        )
    if kind == "timeline_chars_per_second":
        return (
            f"只许调整该段时间轴时长或删减口播字数（不得新增事实），把改动后的时间码/字数"
            f"写进该段，使其落在 "
            f"{TIMELINE_CHARS_PER_SECOND_MIN}-{TIMELINE_CHARS_PER_SECOND_MAX} 字/秒"
        )
    if kind == "stats_mismatch":
        return "页脚口播字数/分镜数/目标时长必须与正文实际结构一致"
    if kind == "shot_count_mismatch":
        return "页脚分镜数必须等于正文 [画面：…] 的实际数量"
    if kind == "invalid_timecode":
        return "时间码秒位必须小于 60，按 M:SS 书写"
    if kind == "placeholder_brand":
        return "不得保留占位品牌名，使用真实品牌或改写为中性表述"
    if kind == "repeated_template_frame":
        return "不得重复套用「…的做法，是…」模板句式"
    if kind == "unsourced_evidence":
        if detail.startswith("我们"):
            return "改为客观陈述或标出数据来源，不要用「我们发现」做经验断言"
        return "不得声称没有来源依据的实测/数据/研究结论"
    if kind == "comparison_count_mismatch":
        return "比较数量不得超过正文实际点名的对象数"
    if kind == "step_list_mismatch":
        return "屏幕文字步骤与口播列举必须一致"
    if kind == "narration_wording":
        return "修正口播中的错字与病句"
    return "按该约束修正正文"


def _violation_descriptions(content: str, source_content: str) -> list[str]:
    hits = [
        *draft_quality_violations(content, source_content),
        *timeline_chars_per_second_hits(content),
    ]
    return [
        f"{hit.kind}[{hit.text}]({hit.detail})：{_violation_hint(hit.kind, hit.detail)}"
        if hit.kind == "timeline_chars_per_second" and hit.text
        else f"{hit.kind}({hit.detail})：{_violation_hint(hit.kind, hit.detail)}"
        for hit in hits
    ]


def _resolve_max_rounds(max_rounds: int, config: dict[str, Any] | None) -> int:
    if isinstance(config, dict):
        quality_cfg = config.get("quality")
        if isinstance(quality_cfg, dict):
            override = quality_cfg.get("review_rounds")
            if isinstance(override, int) and not isinstance(override, bool):
                return override
    return max_rounds


def _llm_complete_with_retry(
    message: str, *, config: dict[str, Any] | None, system_prompt: str
) -> str:
    with agent_stage("review_pass"):
        try:
            return llm_complete(message, config=config, system_prompt=system_prompt)
        except Exception as exc:
            if "429" not in str(exc):
                raise
            log.warning("review_pass.rate_limited", error=str(exc))
            time.sleep(35)
            return llm_complete(message, config=config, system_prompt=system_prompt)


def review_and_revise(
    content: str,
    *,
    topic: str,
    config: dict[str, Any] | None = None,
    source_content: str = "",
    max_rounds: int = 2,
) -> tuple[str, list[str]]:
    """Run a bounded review -> targeted rewrite -> recheck loop.

    Returns ``(content, unresolved_issues)``.  Never raises on LLM or JSON
    failures: logs the error, returns the last accepted draft (the original
    when no rewrite landed), and reports an ``review_pass_error`` entry so the
    deterministic quality gate still runs.
    """
    original = content or ""
    max_rounds = _resolve_max_rounds(max_rounds, config)
    if max_rounds <= 0 or not original.strip():
        return original, []

    reviewer_prompt = _load_reviewer_prompt()
    writer_prompt = _writer_system_prompt(config)
    current = original
    unresolved: list[str] = []

    try:
        for round_index in range(max_rounds):
            violations = _violation_descriptions(current, source_content)
            if violations:
                rewritten = _llm_complete_with_retry(
                    _violation_rewrite_message(
                        current, topic, violations, source_content
                    ),
                    config=config,
                    system_prompt=writer_prompt,
                )
                if not _rewrite_accepted(rewritten, current):
                    log.warning(
                        "review_pass.rewrite_rejected",
                        reason="empty" if not rewritten.strip() else "too_long",
                        old_len=len(current),
                        new_len=len(rewritten),
                        violations=violations[:5],
                    )
                    unresolved = violations
                    continue
                current = _finalize(rewritten)
                remaining = _violation_descriptions(current, source_content)
                if not remaining:
                    log.info(
                        "review_pass.violation_rewrite_applied",
                        old_len=len(original),
                        new_len=len(current),
                        fixed=violations[:5],
                    )
                    return current, []
                unresolved = remaining
                continue

            raw_review = _llm_complete_with_retry(
                _review_message(current, topic, source_content),
                config=config,
                system_prompt=reviewer_prompt,
            )
            try:
                issues = _parse_issues(raw_review)
            except Exception as exc:
                log.warning("review_pass.review_json_error", error=str(exc))
                return _finalize(current), []

            if issues:
                rewritten = _llm_complete_with_retry(
                    _rewrite_message(current, topic, issues, source_content),
                    config=config,
                    system_prompt=writer_prompt,
                )
                if not _rewrite_accepted(rewritten, current):
                    log.warning(
                        "review_pass.rewrite_rejected",
                        reason="empty" if not rewritten.strip() else "too_long",
                        old_len=len(current),
                        new_len=len(rewritten),
                        issues=[_issue_description(issue) for issue in issues][:5],
                    )
                    unresolved = [_issue_description(issue) for issue in issues]
                    continue
                current = _finalize(rewritten)
                remaining = _violation_descriptions(current, source_content)
                if not remaining:
                    unresolved = []
                    if round_index == max_rounds - 1:
                        return current, []
                    continue
                unresolved = [
                    *(_issue_description(issue) for issue in issues),
                    *remaining,
                ]
                continue

            current = _finalize(current)
            remaining = _violation_descriptions(current, source_content)
            if not remaining:
                return current, []
            unresolved = remaining
        return current, unresolved
    except Exception as exc:
        log.warning("review_pass.error", error=str(exc))
        return current, [f'review_pass_error:"{exc}"']


__all__ = ["ReviewIssue", "review_and_revise"]
