"""Draft-quality constraints shared by the writer prompt and the deterministic checks.

Blind review (issue #878) judged four shipped samples FAIL.  Three of them are
generation-side defects in the CW draft, all traceable to
:func:`automedia.pipelines.draft_writer.write_draft`:

1. **placeholder brand** — the draft carried the ``my-brand`` default verbatim,
   because the writer injected ``Brand: my-brand`` and told the model to use it
   as the brand name.  A brand that never resolved must not be published as a
   placeholder.
2. **template phrasing** — sections repeated the same prescriptive frame
   (「更稳的做法，是把…」 / 「更常见的做法，是把…」 / 「更稳的表达，是把…」).
3. **unsourced data / comparison claims** — 「实测」/「一半时间」/「三个月后反超」
   with no method or data, and 「三款里最贵」 while only two tools are named.

This module is the ONE copy of those constraints:

- :func:`prompt_vars` feeds the writer template (``content_writer.j2``) through
  :func:`automedia.prompts.load_prompt`, in the same way
  :mod:`automedia.prompts.hook_claims` feeds the HOOK CLAIMS list.
- :func:`draft_quality_violations` is the deterministic enforcement the runner
  applies to the generated draft (fail-closed, no placeholder fallback).

The token lists are curated ban lists in the same spirit as
:mod:`automedia.prompts.hook_claims`.
"""

from __future__ import annotations

import re
from typing import NamedTuple

from automedia.exceptions import AutoMediaError

#: Default brand values that are scaffolding, never a real brand name.  The
#: shipped ``AUTOMEDIA_DEFAULT_BRAND`` is ``my-brand``; a run that never
#: resolved a brand profile still passes it through, and the model then wrote
#: it into the article.  A draft that carries one of these tokens is not
#: publishable (#878).
PLACEHOLDER_BRAND_TOKENS: tuple[str, ...] = (
    "my-brand",
    "your-brand",
    "my_brand",
    "your_brand",
    "brand-name",
    "brand_name",
    "<brand>",
    "{{brand}}",
    "${brand}",
    "示例品牌",
)

#: Prescriptive meta-writing frames — the writer narrating its own advice
#: (「更稳的做法，是把…」).  Repeating one across sections reads as template
#: copy; the blind-review drafts repeated this family 2-3 times (#878).  The
#: list is deliberately the *modifier + 的 + noun + comma* shape only, so an
#: ordinary 「一个可行的办法」 without the comma-frame does not match.
PRESCRIPTIVE_FRAME_RE = re.compile(
    r"(?:更|比较|相对|通常|一般|最)?"
    r"(?:稳|稳妥|常见|好|更好|佳|直接|简单|有效|进一步|合理|推荐|省心)?"
    r"的(?:做法|表达|方式|思路|写法|办法|选择|处理|安排)"
    r"\s*[，,：:]\s*(?:是|就|可以|应该|需要|要|不如|最好)?"
)

#: Empirical-evidence claim tokens.  They assert that a test / study was run;
#: without the source material carrying the same claim the draft is asserting
#: evidence it does not have (#878).
UNSOURCED_EVIDENCE_TOKENS: tuple[str, ...] = (
    "实测",
    "实验证明",
    "实验表明",
    "数据显示",
    "数据表明",
    "研究表明",
    "研究显示",
    "据统计",
    "调查发现",
    "调研发现",
)

#: Narration wording defects (#880): homophone slips and broken spoken clauses
#: that reach the 口播 / SRT track verbatim.  Each entry is
#: ``(pattern, human-readable reason)``.
_NARRATION_WORDING_CHECKS: tuple[tuple[re.Pattern[str], str], ...] = (
    (
        re.compile(r"(?:品牌|企业|公司|商家)\s*听\s*(?:播客|电台|节目|广播)"),
        "同音错字：品牌「听播客」应为「做播客」",
    ),
    (
        re.compile(r"更没(?:更新|上线|变化|动静)"),
        "口播病句：比较句「更没更新」不通顺",
    ),
)

#: A count claim over comparable products — ``三款`` / ``两款`` / ``5 款``.
_COUNT_CLAIM_RE = re.compile(r"([一二两三四五六七八九十\d]+)\s*款")

#: A named comparable — ``工具A`` / ``产品 B`` / ``方案3``.
_NAMED_ENTITY_RE = re.compile(
    r"(?:工具|产品|方案|平台|软件|应用|服务)\s*([A-Za-z0-9]+)"
    r"|([A-Za-z])\s*(?:工具|产品|方案|平台|软件|应用)"
)

_CN_NUMERALS: dict[str, int] = {
    "一": 1,
    "二": 2,
    "两": 2,
    "三": 3,
    "四": 4,
    "五": 5,
    "六": 6,
    "七": 7,
    "八": 8,
    "九": 9,
    "十": 10,
}

#: How many times a prescriptive frame may appear before the draft reads as
#: template copy.  Two is enough for the blind-review drafts (#878) and still
#: leaves a single, deliberate use of the frame alone.
_REPEATED_FRAME_THRESHOLD: int = 2


class DraftQualityError(AutoMediaError):
    """Raised when a generated draft violates a draft-quality constraint."""


class DraftQualityHit(NamedTuple):
    """One draft-quality violation."""

    kind: str
    detail: str
    text: str


def is_placeholder_brand(name: str) -> bool:
    """True when *name* is a scaffolding brand value, not a real brand (#878)."""
    return (name or "").strip().lower() in {token.lower() for token in PLACEHOLDER_BRAND_TOKENS}


def placeholder_brand_hits(content: str) -> list[DraftQualityHit]:
    """Placeholder brand tokens present in the draft."""
    lowered = (content or "").lower()
    return [
        DraftQualityHit("placeholder_brand", token, token)
        for token in PLACEHOLDER_BRAND_TOKENS
        if token.lower() in lowered
    ]


def repeated_frame_hits(
    content: str, threshold: int = _REPEATED_FRAME_THRESHOLD
) -> list[DraftQualityHit]:
    """Prescriptive frames repeated *threshold* or more times (#878)."""
    matches = PRESCRIPTIVE_FRAME_RE.findall(content or "")
    if len(matches) < threshold:
        return []
    first = PRESCRIPTIVE_FRAME_RE.search(content or "")
    return [
        DraftQualityHit(
            "repeated_template_frame",
            f"{len(matches)}x",
            first.group(0) if first else "",
        )
    ]


def unsourced_evidence_hits(content: str, source_content: str = "") -> list[DraftQualityHit]:
    """Empirical-evidence tokens claimed with no source material at all (#878).

    When no source material was supplied, an 「实测」 / 「数据显示」 claim is
    fabricated by construction — there is nothing it could be citing.  When
    source material *is* supplied, the writer template's SOURCED EVIDENCE ONLY
    rule governs (the model must cite it), so this deterministic check stays
    out of the way rather than blocking a legitimate cited claim.
    """
    if (source_content or "").strip():
        return []
    return [
        DraftQualityHit("unsourced_evidence", token, token)
        for token in UNSOURCED_EVIDENCE_TOKENS
        if token in (content or "")
    ]


def comparison_count_hits(content: str) -> list[DraftQualityHit]:
    """A count claim larger than the number of comparables actually named (#878).

    「三款里最贵」 with only ``工具A`` / ``工具C`` present claims a third object
    the article never introduces.
    """
    entities = {left or right for left, right in _NAMED_ENTITY_RE.findall(content or "")}
    hits: list[DraftQualityHit] = []
    for token in _COUNT_CLAIM_RE.findall(content or ""):
        number = _to_int(token)
        if number is not None and number > len(entities):
            hits.append(
                DraftQualityHit(
                    "comparison_count_mismatch",
                    f"{token}款 claimed, {len(entities)} named",
                    token,
                )
            )
    return hits


def narration_wording_hits(content: str) -> list[DraftQualityHit]:
    """Homophone slips / broken spoken clauses in the narration (#880).

    Blind review of the short-video line judged both the draft and its SRT FAIL
    on 「品牌听播客」（应为「品牌做播客」) and 「这个点，它更没更新」.  These read
    aloud as wrong or broken, so they cannot be shipped in any 口播 line.
    """
    text = content or ""
    hits: list[DraftQualityHit] = []
    for pattern, reason in _NARRATION_WORDING_CHECKS:
        match = pattern.search(text)
        if match:
            hits.append(DraftQualityHit("narration_wording", reason, match.group(0)))
    return hits


def _to_int(token: str) -> int | None:
    if token.isdigit():
        return int(token)
    return _CN_NUMERALS.get(token)


def draft_quality_violations(content: str, source_content: str = "") -> list[DraftQualityHit]:
    """All draft-quality violations in *content*, in a stable order."""
    return [
        *placeholder_brand_hits(content),
        *repeated_frame_hits(content),
        *unsourced_evidence_hits(content, source_content),
        *comparison_count_hits(content),
        *narration_wording_hits(content),
    ]


def prompt_vars() -> dict[str, str]:
    """Variables :func:`automedia.prompts.load_prompt` injects for the
    content-writer template — the same values the deterministic checks use."""
    return {
        "draft_quality_placeholder_brand_tokens": "、".join(PLACEHOLDER_BRAND_TOKENS),
        "draft_quality_unsourced_evidence_tokens": "、".join(UNSOURCED_EVIDENCE_TOKENS),
        "draft_quality_narration_banned_examples": (
            "「品牌听播客」（应为「品牌做播客」）；「这个点，它更没更新」（比较句缺中心语，应为「这个点它更新了没有」）"
        ),
    }


__all__ = [
    "PLACEHOLDER_BRAND_TOKENS",
    "PRESCRIPTIVE_FRAME_RE",
    "UNSOURCED_EVIDENCE_TOKENS",
    "DraftQualityError",
    "DraftQualityHit",
    "comparison_count_hits",
    "draft_quality_violations",
    "is_placeholder_brand",
    "narration_wording_hits",
    "placeholder_brand_hits",
    "prompt_vars",
    "repeated_frame_hits",
    "unsourced_evidence_hits",
]
