"""Runner-layer draft writer — minimal content generation for text-producing modes.

This is NOT a gate. It restores the draft-writing responsibility that used to
live in the (removed) CW gate, but as a plain runner step so the gate plan /
count / DAG stay unchanged (issue #869).

Fail-closed: any LLM error or empty response raises; callers must not fall back
to a placeholder draft.
"""

from __future__ import annotations

import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from structlog import get_logger

from automedia.core.layout import CONTENT
from automedia.core.llm_client import LLMError, agent_stage, llm_complete
from automedia.pipelines.review_pass import review_and_revise
from automedia.prompts import load_prompt
from automedia.prompts.draft_quality import (
    DraftQualityError,
    correct_footer_stats,
    draft_quality_violations,
    is_placeholder_brand,
    normalize_timecodes,
)

log = get_logger(__name__)

# Generation-side hard constraint (issue #219): the writer may only use numbers
# that appear in the provided source material.  The injected block is capped so
# a large source document cannot blow up the prompt / token budget.
_SOURCE_CONTENT_MAX_CHARS: int = 3500
_SOURCE_TRUNCATION_MARKER: str = "\n...[SOURCE MATERIAL TRUNCATED]..."

_SOURCED_NUMBERS_RULE: str = (
    "SOURCED NUMBERS ONLY — hard constraint:\n"
    "- Use a specific number, statistic, percentage, date, or monetary figure ONLY "
    "when that exact figure appears in the SOURCE MATERIAL above. Cite it inline "
    "with its source reference, e.g. [Source: <reference>].\n"
    "- If the figure is not in the SOURCE MATERIAL, do NOT invent, estimate, or "
    'recall one from memory. Use qualitative phrasing instead (e.g. "significantly '
    'more", "many users", "a large share") with no precise value.\n'
    "- This constraint overrides any platform instruction demanding data, statistics, "
    "or concrete numbers: satisfy it only with sourced figures, otherwise answer "
    "qualitatively.\n"
    "- Do not fabricate citations."
)


def _review_pass_enabled(config: dict[str, Any] | None) -> bool:
    if not isinstance(config, dict):
        return True
    quality = config.get("quality")
    if not isinstance(quality, dict):
        return True
    return bool(quality.get("review_pass", True))


def _build_source_material_block(source_content: str, source_reference: str) -> str:
    snippet = source_content[:_SOURCE_CONTENT_MAX_CHARS]
    if len(source_content) > _SOURCE_CONTENT_MAX_CHARS:
        snippet += _SOURCE_TRUNCATION_MARKER
    reference = source_reference.strip() or "provided source material"
    return (
        "\n\n=== SOURCE MATERIAL (only permitted source of facts and numbers) ===\n"
        f"Source reference: {reference}\n"
        "---\n"
        f"{snippet}\n"
        "=== END SOURCE MATERIAL ===\n\n"
        f"{_SOURCED_NUMBERS_RULE}"
    )


def _build_user_message(gate_context: dict[str, Any]) -> str:
    """Build the writer user message, mirroring the former CW gate's wording."""
    topic: str = str(gate_context.get("topic", "") or "")
    brand: str = str(gate_context.get("brand", "") or "")
    brand_profile: dict[str, Any] = gate_context.get("brand_profile") or {}
    pipeline_mode: str = str(gate_context.get("mode", "") or "")
    is_short_video: bool = pipeline_mode == "short-video"

    # #878: a brand that never resolved is a placeholder (``my-brand``).  Do
    # not hand it to the writer as if it were the real name, or the placeholder
    # is published verbatim.  A real brand still gets the normal Brand: line.
    user_message = f"Topic: {topic}"
    if brand.strip() and not is_placeholder_brand(brand):
        user_message += f"\nBrand: {brand}"
    if brand_profile:
        voice = brand_profile.get("tone_guidelines", "") or brand_profile.get("voice", "")
        if voice:
            user_message += f"\nBrand tone/voice: {voice}"
        primary_name = (brand_profile.get("brand_name") or "").strip()
        if not primary_name:
            aliases = brand_profile.get("aliases") or []
            if isinstance(aliases, list):
                for alias in aliases:
                    if isinstance(alias, str) and alias.strip():
                        primary_name = alias.strip()
                        break
        if primary_name and not is_placeholder_brand(primary_name):
            user_message += (
                "\nBrand name — the exact brand name must appear naturally "
                "exactly once in the body, "
                f"and must not be repeated in any other paragraph: {primary_name}"
            )
        identity = brand_profile.get("brand_identity", "")
        if identity:
            user_message += (
                "\nBrand identity — the exact phrase must appear exactly once, "
                "in the first paragraph (the opening positioning sentence), and "
                f"must not be repeated in any other paragraph: {identity}"
            )
        principles = brand_profile.get("cta_principles", [])
        rendered: list[str] = []
        if isinstance(principles, list):
            for item in principles:
                if isinstance(item, str) and item.strip():
                    rendered.append(item.strip())
                elif isinstance(item, dict):
                    for key, value in item.items():
                        rendered.append(f"{key}: {value}" if value else str(key))
        if rendered:
            user_message += (
                "\nBrand CTA principles (follow when writing the call-to-action): "
                + "; ".join(rendered)
            )
        user_message += (
            "\nCTA requirement: the closing call-to-action MUST include at least "
            "one of these forms — 立即注册 / 立即体验 / 免费试用 / 免费领取 / "
            "扫码…了解更多 / 点击…注册 / 联系我们 / 了解更多详情 / "
            "sign up / learn more / get started."
        )

    # Issue #219: the writer may only use numbers present in source material.
    source_content = str(gate_context.get("source_content", "") or "").strip()
    if source_content:
        source_material = gate_context.get("source_material") or {}
        source_reference = (
            str(source_material.get("path") or source_material.get("url") or "")
            if isinstance(source_material, dict)
            else ""
        )
        user_message += _build_source_material_block(source_content, source_reference)

    # Inject format hint for social-thread mode
    content_format = gate_context.get("content_format", "")
    if content_format == "social_thread":
        user_message += (
            "\n\nIMPORTANT: Write this content as a social media thread "
            "with 5-8 numbered posts. Each post must have its own hook "
            "and contain 2-4 short paragraphs. Format each post with\n"
            "'## Post N: <hook>' headers. The thread should flow "
            "logically from post to post, building a complete narrative."
        )
    if is_short_video:
        user_message += (
            "\n\nIMPORTANT: This is for a SHORT VIDEO format. "
            "Write concise, punchy content (200–400 characters Chinese). "
            "Use short sentences, a hook at the start, and a strong CTA. "
            "Avoid long paragraphs — this is optimized for 30–60 second video narration."
        )

    return user_message


def write_draft(gate_context: dict[str, Any]) -> Path:
    """Generate a draft article via LLM and write it into the project.

    Mutates *gate_context* in place to set ``content``, ``draft``,
    ``content_source_path`` and to append an ``{"type": "article", ...}`` entry
    to ``output_files`` — the shape downstream gates / helpers expect.

    Returns the written draft path.

    Raises:
        ValueError: when required context (topic/project_dir) is missing.
        LLMError: when the LLM call fails.
        RuntimeError: when the LLM returns empty/whitespace-only content.
    """
    topic: str = str(gate_context.get("topic", "") or "")
    project_dir: str = str(gate_context.get("project_dir", "") or "")
    config: dict[str, Any] | None = gate_context.get("config")

    if not topic:
        raise ValueError("write_draft: 'topic' is required in gate_context")
    if not project_dir:
        raise ValueError("write_draft: 'project_dir' is required in gate_context")

    brand_platforms: list[str] = gate_context.get("brand_platforms") or []
    platform: str = brand_platforms[0] if brand_platforms else ""

    writer_prompt = load_prompt(
        "content_writer",
        platform=platform,
        workflow_prompts=gate_context.get("workflow_prompts"),
    )
    # Allow per-call override from model_config.yaml → llm.writer.system_prompt
    if config:
        llm_cfg = config.get("llm", {})
        writer_sys = llm_cfg.get("writer", {}).get("system_prompt")
        if writer_sys:
            writer_prompt = writer_sys

    user_message = _build_user_message(gate_context)

    # Fail-closed: let LLMError propagate (no placeholder fallback).
    try:
        with agent_stage("draft"):
            content: str = llm_complete(
                user_message,
                config=config,
                system_prompt=writer_prompt,
            )
    except LLMError:
        log.error("draft_writer.llm_failed", topic=topic)
        raise

    if not content.strip():
        raise RuntimeError("write_draft: LLM returned empty content")

    # #886: carry overflow seconds so every script timecode is M:SS (SS < 60).
    content = normalize_timecodes(content)

    # #890: footer stats (口播字数 / 分镜数 / 目标时长) are deterministic
    # functions of the script; rewrite any LLM claim to the computed value
    # before the quality check can see a stale number.
    content = correct_footer_stats(content)

    source_content = str(gate_context.get("source_content", "") or "")
    if _review_pass_enabled(config):
        content, review_issues = review_and_revise(
            content,
            topic=topic,
            config=config,
            source_content=source_content,
        )
        if review_issues:
            log.info(
                "draft_writer.review_unresolved",
                topic=topic,
                issues=review_issues[:5],
            )

    # #878: deterministic draft-quality enforcement.  A draft carrying a
    # placeholder brand, a repeated template frame, an unsourced evidence
    # claim, or a comparison count it does not enumerate is not publishable.
    # Fail closed rather than writing it — the module contract forbids a
    # placeholder fallback.
    violations = draft_quality_violations(content, source_content)
    if violations:
        detail = "; ".join(f"{hit.kind}({hit.detail})" for hit in violations[:5])
        log.error("draft_writer.quality_violation", topic=topic, detail=detail)
        raise DraftQualityError(f"write_draft: draft failed quality constraints: {detail}")

    content_dir = os.path.join(project_dir, CONTENT, "drafts")
    os.makedirs(content_dir, exist_ok=True)

    ts = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
    filename = f"{ts}_draft.md"
    output_path = os.path.join(content_dir, filename)

    with open(output_path, "w", encoding="utf-8") as fh:
        fh.write(content)

    # Back-fill context for downstream gates / helpers.
    gate_context["content"] = content
    gate_context["draft"] = content
    gate_context["content_source_path"] = str(output_path)
    gate_context.setdefault("output_files", []).append(
        {"type": "article", "path": str(output_path)}
    )

    log.info(
        "draft_writer.written",
        path=str(output_path),
        chars=len(content),
        topic=topic,
    )

    return Path(output_path)
