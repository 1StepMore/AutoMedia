"""Bounded semantic review-and-revise pass for generated drafts (M5.4 B).

A reviewer LLM call returns a structured issue list; a writer LLM call applies
a targeted rewrite; deterministic draft-quality checks then re-run.  The pass
is an enhancement, never a replacement for the fail-closed deterministic gate:
parse errors or LLM failures are logged and the original draft is returned so
the downstream quality gate still decides.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, NamedTuple

from structlog import get_logger

from automedia.core.llm_client import llm_complete
from automedia.prompts import load_prompt
from automedia.prompts.draft_quality import (
    correct_footer_stats,
    draft_quality_violations,
    normalize_timecodes,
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


def _violation_descriptions(content: str, source_content: str) -> list[str]:
    return [
        f"{hit.kind}({hit.detail})"
        for hit in draft_quality_violations(content, source_content)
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
    failures: logs the error, returns the original draft, and reports an
    ``review_pass_error`` entry so the deterministic quality gate still runs.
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
            raw_review = _llm_complete_with_retry(
                _review_message(current, topic, source_content, violations),
                config=config,
                system_prompt=reviewer_prompt,
            )
            issues = _parse_issues(raw_review)
            if issues or violations:
                rewritten = _llm_complete_with_retry(
                    _rewrite_message(current, topic, issues, source_content, violations),
                    config=config,
                    system_prompt=writer_prompt,
                )
                if not rewritten.strip():
                    raise ValueError("rewrite returned empty content")
                current = _finalize(rewritten)
                remaining = _violation_descriptions(current, source_content)
                if not remaining:
                    unresolved = []
                    if not issues or round_index == max_rounds - 1:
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
        return original, [f'review_pass_error:"{exc}"']


__all__ = ["ReviewIssue", "review_and_revise"]
