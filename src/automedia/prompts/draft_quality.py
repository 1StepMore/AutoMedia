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


#: First-person observation/statistics claims (「我们发现」/「我们观察到」/…) that
#: present lived experience as evidence without citing a source (#M5.4 B).
_ATTRIBUTION_CLAIM_RE = re.compile(
    r"我们(?:发现|观察到|观察|看到|注意到|统计|调研)"
)

#: Source / statistics-scope markers that excuse an attribution claim when they
#: appear in the same sentence (#M5.4 B).
_ATTRIBUTION_SOURCE_TOKENS: tuple[str, ...] = (
    "据",
    "来源",
    "报告",
    "调查显示",
    "样本",
    "数据来自",
    "引自",
)

#: Sentence boundary used to scope the same-sentence source exception.
_SENTENCE_BOUNDARY_RE = re.compile(r"[。！？!?；;\n]")


def _sentence_around(text: str, start: int, end: int) -> str:
    left = 0
    for match in _SENTENCE_BOUNDARY_RE.finditer(text, 0, start):
        left = match.end()
    right_match = _SENTENCE_BOUNDARY_RE.search(text, end)
    right = right_match.start() if right_match else len(text)
    return text[left:right]


def attribution_claim_hits(content: str) -> list[DraftQualityHit]:
    """First-person experience assertions with no source in the sentence (#M5.4 B).

    「我们发现一些能持续做下去的品牌…」 reads as an empirical claim but names no
    sample or source.  A sentence that pairs the claim with a source marker
    (「据…报告」/「样本」/「引自…」) is left alone so legitimately sourced prose
    does not false-positive.
    """
    text = content or ""
    hits: list[DraftQualityHit] = []
    for match in _ATTRIBUTION_CLAIM_RE.finditer(text):
        sentence = _sentence_around(text, match.start(), match.end())
        if any(token in sentence for token in _ATTRIBUTION_SOURCE_TOKENS):
            continue
        hits.append(
            DraftQualityHit("unsourced_evidence", match.group(0), match.group(0))
        )
    return hits


#: Universal-quantifier claim tokens (「大部分」/「大多数」/…) that assert a
#: population-wide fact with no source in the same sentence (#904).
UNIVERSAL_CLAIM_TOKENS: tuple[str, ...] = (
    "大部分",
    "大多数",
    "绝大多数",
    "几乎所有",
    "不少",
)

#: Concrete fabricated numbers — episode/issue ordinal (「第7期」) and recency
#: duration (「8个月前」/「半年前」/「3年前」) with no source in the same sentence (#904).
_FABRICATED_NUMBER_RE = re.compile(
    r"第\s*[0-9一二三四五六七八九十百千]+\s*期|\d+\s*个?月前|半年前|\d+\s*年?前"
)


def _has_source_marker(sentence: str) -> bool:
    return any(token in sentence for token in _ATTRIBUTION_SOURCE_TOKENS)


def unsourced_universal_claim_hits(content: str) -> list[DraftQualityHit]:
    """Universal-quantifier assertions with no source in the same sentence (#904).

    「大部分品牌播客，做了几期就停了」 reads as a statistic but names no sample
    or report; a sentence carrying a source marker is left alone.
    """
    text = content or ""
    hits: list[DraftQualityHit] = []
    for token in UNIVERSAL_CLAIM_TOKENS:
        for match in re.finditer(re.escape(token), text):
            sentence = _sentence_around(text, match.start(), match.end())
            if _has_source_marker(sentence):
                continue
            hits.append(DraftQualityHit("unsourced_evidence", token, token))
    return hits


def fabricated_number_hits(content: str) -> list[DraftQualityHit]:
    """Concrete episode/recency numbers with no source in the same sentence (#904).

    「第7期」 / 「最后更新：8个月前」 assert specific facts with no material behind
    them; a sentence carrying a source marker is left alone.
    """
    text = content or ""
    hits: list[DraftQualityHit] = []
    for match in _FABRICATED_NUMBER_RE.finditer(text):
        sentence = _sentence_around(text, match.start(), match.end())
        if _has_source_marker(sentence):
            continue
        hits.append(
            DraftQualityHit("unsourced_evidence", match.group(0), match.group(0))
        )
    return hits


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


#: A colon timecode token — ``0:60`` / ``1:75``.  Seconds must stay below 60:
#: 60 s carries into the next minute (``0:60`` → ``1:00``, issue #886).
_TIMECODE_RE = re.compile(r"(?<![\d:])(\d{1,2}):(\d{2})(?![\d:])")

#: An on-screen step list cue — ``[文字：A → B → C]`` / ``[文字贴纸：…]`` /
#: ``[TEXT: A -> B -> C]`` (issue #887).
_STEP_CUE_RE = re.compile(
    r"[\[【]\s*(?:文字贴纸|文字|text)\s*[:：]\s*([^\]】]*)[\]】]", re.IGNORECASE
)
_STEP_ARROW_RE = re.compile(r"\s*(?:→|⟶|➜|->|=>)\s*")
_STEP_SPOKEN_RE = re.compile(
    r"^\s*(?:[-*]\s*)?\*{0,2}[\[【]?\s*(?:口播|旁白|画外音)(?:文案)?\s*[\]】]?\*{0,2}\s*[:：]\s*(.*)$"
)
_STEP_ENUM_ITEM = r"[^\s，。！？；：、,.;:!?\"'“”‘’「」『』()（）【】\[\]<>《》—–]{1,12}"
_STEP_ENUM_RE = re.compile(rf"(?:{_STEP_ENUM_ITEM}、){{2,}}{_STEP_ENUM_ITEM}")


def normalize_timecodes(text: str) -> str:
    """Carry overflow seconds into minutes so every timecode is ``M:SS`` (#886)."""
    def _fix(match: re.Match[str]) -> str:
        minutes = int(match.group(1))
        seconds = int(match.group(2))
        if seconds < 60:
            return match.group(0)
        return f"{minutes + seconds // 60}:{seconds % 60:02d}"

    return _TIMECODE_RE.sub(_fix, text or "")


def timecode_hits(content: str) -> list[DraftQualityHit]:
    """Illegal ``M:SS`` timecodes whose seconds are 60 or more (#886)."""
    return [
        DraftQualityHit(
            "invalid_timecode",
            f"秒位必须小于 60：{match.group(0)}",
            match.group(0),
        )
        for match in _TIMECODE_RE.finditer(content or "")
        if int(match.group(2)) >= 60
    ]


def _clean_step(token: str) -> str:
    return token.strip().strip(" \t「」『』\"'“”‘’")


def _arrow_step_lists(content: str) -> list[list[str]]:
    lists: list[list[str]] = []
    for match in _STEP_CUE_RE.finditer(content or ""):
        body = match.group(1)
        if not _STEP_ARROW_RE.search(body):
            continue
        items = [_clean_step(part) for part in _STEP_ARROW_RE.split(body)]
        items = [item for item in items if item]
        if len(items) >= 2:
            lists.append(items)
    return lists


def _spoken_step_lists(content: str) -> list[list[str]]:
    lists: list[list[str]] = []
    for line in (content or "").splitlines():
        match = _STEP_SPOKEN_RE.match(line)
        if not match:
            continue
        for run in _STEP_ENUM_RE.findall(match.group(1)):
            items = [_clean_step(part) for part in run.split("、") if _clean_step(part)]
            if len(items) >= 3:
                lists.append(items)
    return lists


def step_list_consistency_hits(content: str) -> list[DraftQualityHit]:
    """Cross-section step/keyword lists that disagree (#887).

    Blind review saw one section's ``[文字：搜集 → 归类 → 排队]`` (3 steps)
    contradicted by another section's 口播 「搜集、归类、出初稿、标重点」
    (4 keywords).  The on-screen list and the spoken enumeration must be the
    same ordered list.  Only lists sharing their first two items are compared,
    so unrelated enumerations elsewhere in the script do not false-positive.
    """
    step_lists = _arrow_step_lists(content)
    spoken_lists = _spoken_step_lists(content)
    hits: list[DraftQualityHit] = []
    seen: set[tuple[str, str]] = set()
    for steps in step_lists:
        for spoken in spoken_lists:
            if spoken == steps:
                continue
            if spoken[:2] != steps[:2]:
                continue
            key = ("、".join(steps), "、".join(spoken))
            if key in seen:
                continue
            seen.add(key)
            hits.append(
                DraftQualityHit(
                    "step_list_mismatch",
                    f"文字 {len(steps)} 步 vs 口播 {len(spoken)} 步",
                    "、".join(spoken),
                )
            )
    return hits


#: A spoken line marker — ``口播：…`` / ``**旁白**：“…”`` / ``画外音：…`` (#890).
_SPOKEN_LINE_RE = re.compile(
    r"^\s*[>\-*]*\s*\*{0,2}\s*(?:口播(?:文案)?|旁白|画外音)\s*\*{0,2}\s*[:：]\s*\*{0,2}\s*(.*)$"
)

#: Characters that count toward 口播字数: CJK and ASCII letters/digits (#890).
_WORD_CHAR_RE = re.compile(r"[\u4e00-\u9fffA-Za-z0-9]")

#: A storyboard cue — ``[画面：…]`` / ``[VISUAL: …]`` (#890).
_SHOT_CUE_RE = re.compile(
    r"[\[【]\s*(?:画面|visual)(?:\s*[:：]|\s*[\]】])", re.IGNORECASE
)

#: A timeline segment — ``0:00-0:03`` / ``0:53-1:00`` (#890).
_DURATION_RANGE_RE = re.compile(
    r"(?<![\d:])(\d{1,2}):(\d{2})\s*[-–—~至]\s*(\d{1,2}):(\d{2})(?![\d:])"
)

#: Footer-stat label wrapper + separator: bold/【】 around the label and either a
#: colon or plain whitespace before the value (#892).
_LABEL_SEP = r"\*{0,2}\s*[【\[]?\s*"
_LABEL_END = r"\s*[】\]]?\s*\*{0,2}\s*(?:[:：]\s*|\s+)\*{0,2}\s*"

#: Claimed footer stats (value group is group 2; swapped for the real value).
#: The unit suffix is optional: a footer may write ``分镜数：6`` (no 个) or
#: ``口播字数：120`` (no 字) as well as the fuller ``**分镜数**：6 个`` form.
_SPOKEN_TOTAL_RE = re.compile(
    r"(" + _LABEL_SEP + r"口播(?:文案|总)?字数" + _LABEL_END + r"(?:约\s*)?)"
    r"(\d+)(\s*字)?"
)
_SHOT_TOTAL_RE = re.compile(
    r"(" + _LABEL_SEP + r"(?:分镜(?:数量|数)?)" + _LABEL_END + r"(?:约\s*)?)"
    r"(\d+)(\s*个(?:镜头)?)?"
)
_SHOT_CLAIM_RE = re.compile(
    r"(" + _LABEL_SEP + r"(?:分镜(?:数量|数)?)" + _LABEL_END + r"(?:约\s*)?)"
    r"(\d+)?"
)
_DURATION_TOTAL_RE = re.compile(
    r"(" + _LABEL_SEP + r"(?:目标)?时长" + _LABEL_END + r"(?:约\s*)?)"
    r"(\d{1,2}:\d{2}(?::\d{2})?|\d+)(\s*(?:秒|s)?)"
)

#: Maximum plausible narration rate in characters per second.  Calibrated
#: from measured outputs: the normal playable band is 4-7 chars/s, so >7.5 is
#: unplayable; blind6's genuine defects were 11-16 chars/s (48 chars in 3
#: seconds = 16.0, 33 chars in 3 seconds = 11.0).  The older 6.5 line rejected
#: playable-but-fast drafts (6.6-7.7 chars/s) at post-production.
SPEECH_RATE_MAX: float = 7.5

#: Below one character per second a shot is effectively an empty shot.
_SPEECH_RATE_MIN: float = 1.0

#: A storyboard shot number — ``镜头1`` / ``镜头 2``.
_SHOT_NUMBER_RE = re.compile(r"镜头\s*(\d+)")


def _duration_token_seconds(token: str) -> int | None:
    """Parse ``N`` / ``m:ss`` / ``h:mm:ss`` into seconds (#892)."""
    if ":" not in token:
        return int(token) if token.isdigit() else None
    parts = token.split(":")
    if len(parts) not in (2, 3):
        return None
    try:
        nums = [int(part) for part in parts]
    except ValueError:
        return None
    if len(nums) == 2:
        return nums[0] * 60 + nums[1]
    return nums[0] * 3600 + nums[1] * 60 + nums[2]


def _format_duration_like(original: str, seconds: int) -> str:
    """Render *seconds* in the same shape as *original* (#892)."""
    if ":" not in original:
        return str(seconds)
    if original.count(":") == 2:
        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        return f"{hours}:{minutes:02d}:{seconds % 60:02d}"
    return f"{seconds // 60}:{seconds % 60:02d}"


def _spoken_text(content: str) -> str:
    lines = (content or "").splitlines()
    parts: list[str] = []
    index = 0
    while index < len(lines):
        match = _SPOKEN_LINE_RE.match(lines[index])
        if not match:
            index += 1
            continue
        body = match.group(1).strip()
        if not body:
            next_index = index + 1
            while next_index < len(lines) and not lines[next_index].strip():
                next_index += 1
            if next_index < len(lines):
                body = lines[next_index].strip()
                index = next_index
        if body:
            parts.append(body)
        index += 1
    return "".join(parts)


def spoken_char_count(content: str) -> int:
    """Deterministic 口播字数: CJK + alphanumeric characters in spoken lines (#890)."""
    return len(_WORD_CHAR_RE.findall(_spoken_text(content)))


def shot_count(content: str) -> int:
    """Deterministic 分镜数: number of ``[画面：…]`` cues (#890)."""
    return len(_SHOT_CUE_RE.findall(content or ""))


def timeline_duration_seconds(content: str) -> int | None:
    """Deterministic 总时长: end second of the last timeline segment (#890)."""
    ends = [
        int(match.group(3)) * 60 + int(match.group(4))
        for match in _DURATION_RANGE_RE.finditer(content or "")
    ]
    if not ends:
        return None
    return max(ends)


def footer_stats_hits(content: str) -> list[DraftQualityHit]:
    """Claimed footer stats that disagree with the draft structure (#890).

    The writer template lets the model state 口播字数 / 分镜数 / 目标时长 in the
    footer, but those numbers are derived from the script itself.  Each claim is
    recomputed deterministically and compared here.
    """
    text = content or ""
    hits: list[DraftQualityHit] = []
    spoken = spoken_char_count(text)
    if spoken > 0:
        for match in _SPOKEN_TOTAL_RE.finditer(text):
            claimed = int(match.group(2))
            if claimed != spoken:
                hits.append(
                    DraftQualityHit(
                        "stats_mismatch",
                        f"口播字数 {claimed} != {spoken}",
                        match.group(0),
                    )
                )
    shots = shot_count(text)
    if shots > 0:
        for match in _SHOT_TOTAL_RE.finditer(text):
            claimed = int(match.group(2))
            if claimed != shots:
                hits.append(
                    DraftQualityHit(
                        "stats_mismatch",
                        f"分镜数 {claimed} != {shots}",
                        match.group(0),
                    )
                )
    duration = timeline_duration_seconds(text)
    if duration is not None:
        for match in _DURATION_TOTAL_RE.finditer(text):
            claimed = _duration_token_seconds(match.group(2))
            if claimed is not None and claimed != duration:
                hits.append(
                    DraftQualityHit(
                        "stats_mismatch",
                        f"目标时长 {claimed} != {duration}",
                        match.group(0),
                    )
                )
    return hits


def correct_footer_stats(content: str) -> str:
    """Rewrite claimed footer stats to the deterministically computed values (#890)."""
    text = content or ""
    spoken = spoken_char_count(text)
    if spoken > 0:
        text = _SPOKEN_TOTAL_RE.sub(
            lambda match: f"{match.group(1)}{spoken}{match.group(3) or ''}", text
        )
    shots = shot_count(text)
    if shots > 0:
        text = _SHOT_TOTAL_RE.sub(
            lambda match: f"{match.group(1)}{shots}{match.group(3) or ''}", text
        )
    duration = timeline_duration_seconds(text)
    if duration is not None:
        text = _DURATION_TOTAL_RE.sub(
            lambda match: (
                f"{match.group(1)}"
                f"{_format_duration_like(match.group(2), duration)}"
                f"{match.group(3)}"
            ),
            text,
        )
    return text


def shot_count_mismatch_hits(content: str) -> list[DraftQualityHit]:
    """Footer 分镜数 claim disagrees with the ``[画面：…]`` shot count.

    A missing number after the label (``分镜数：``) is reported too.
    """
    text = content or ""
    shots = shot_count(text)
    hits: list[DraftQualityHit] = []
    for match in _SHOT_CLAIM_RE.finditer(text):
        token = match.group(2)
        if token is None:
            hits.append(
                DraftQualityHit(
                    "shot_count_mismatch",
                    f"分镜数缺失（正文 {shots} 个）",
                    match.group(0),
                )
            )
            continue
        claimed = int(token)
        if claimed != shots:
            hits.append(
                DraftQualityHit(
                    "shot_count_mismatch",
                    f"分镜数 {claimed} != {shots}",
                    match.group(0),
                )
            )
    return hits


def shot_numbering_hits(content: str) -> list[DraftQualityHit]:
    """Shot numbers (``镜头N``) must run 1..N without gaps or repeats."""
    text = content or ""
    numbers = [int(match.group(1)) for match in _SHOT_NUMBER_RE.finditer(text)]
    if not numbers:
        return []
    shots = shot_count(text)
    expected_n = shots if shots > 0 else len(numbers)
    expected = list(range(1, expected_n + 1))
    if numbers == expected:
        return []
    return [
        DraftQualityHit(
            "shot_numbering",
            f"镜头编号应为 1..{expected_n}，实际 {numbers}",
            ",".join(str(number) for number in numbers),
        )
    ]


def speech_rate_hits(content: str) -> list[DraftQualityHit]:
    """Narration characters-per-second outside the speakable range.

    Uses each timeline segment's ``m:ss-m:ss`` range (the same parser as
    :func:`timeline_duration_seconds`).  Too fast (> :data:`SPEECH_RATE_MAX`)
    is unplayable; a visual shot below 1 char/s is an empty shot.  The whole
    script is also checked against the total timeline duration.
    """
    text = content or ""
    hits: list[DraftQualityHit] = []
    ranges = list(_DURATION_RANGE_RE.finditer(text))
    for index, match in enumerate(ranges):
        start = int(match.group(1)) * 60 + int(match.group(2))
        end = int(match.group(3)) * 60 + int(match.group(4))
        duration = end - start
        if duration <= 0:
            continue
        segment_end = ranges[index + 1].start() if index + 1 < len(ranges) else len(text)
        segment = text[match.end() : segment_end]
        chars = spoken_char_count(segment)
        rate = chars / duration
        if rate > SPEECH_RATE_MAX:
            hits.append(
                DraftQualityHit(
                    "speech_rate",
                    f"{chars}字/{duration}秒={rate:.1f}字/秒 > {SPEECH_RATE_MAX}",
                    match.group(0),
                )
            )
        elif rate < _SPEECH_RATE_MIN and _SHOT_CUE_RE.search(segment):
            hits.append(
                DraftQualityHit(
                    "speech_rate",
                    f"{chars}字/{duration}秒={rate:.1f}字/秒 < {_SPEECH_RATE_MIN}（空镜）",
                    match.group(0),
                )
            )
    total_duration = timeline_duration_seconds(text)
    if total_duration is not None and total_duration > 0:
        total_chars = spoken_char_count(text)
        total_rate = total_chars / total_duration
        if total_rate > SPEECH_RATE_MAX:
            hits.append(
                DraftQualityHit(
                    "speech_rate",
                    f"全片 {total_chars}字/{total_duration}秒={total_rate:.1f}字/秒 > {SPEECH_RATE_MAX}",
                    "全片",
                )
            )
    return hits


#: Speakable narration band for a single timeline segment (#908).  Normal
#: Chinese narration runs 4-5 chars/s; below 2 reads as a stalled/empty shot
#: and above 5.5 is a drift from a mis-sized timeline.
TIMELINE_CHARS_PER_SECOND_MIN: float = 2.0
TIMELINE_CHARS_PER_SECOND_MAX: float = 5.5


def timeline_chars_per_second_hits(content: str) -> list[DraftQualityHit]:
    """Per-segment narration rate outside the normal 2-5.5 chars/s band (#908).

    Parses each ``m:ss-m:ss`` timeline range and counts the spoken characters
    in its paragraph.  Blind9r2 am02 had 178 chars over 0:04-0:30 (6.8 chars/s),
    a timeline whose durations no longer matched its text.
    """
    text = content or ""
    hits: list[DraftQualityHit] = []
    ranges = list(_DURATION_RANGE_RE.finditer(text))
    for index, match in enumerate(ranges):
        start = int(match.group(1)) * 60 + int(match.group(2))
        end = int(match.group(3)) * 60 + int(match.group(4))
        duration = end - start
        if duration <= 0:
            continue
        segment_end = ranges[index + 1].start() if index + 1 < len(ranges) else len(text)
        segment = text[match.end() : segment_end]
        chars = spoken_char_count(segment)
        if chars == 0:
            continue
        rate = chars / duration
        if rate > TIMELINE_CHARS_PER_SECOND_MAX:
            hits.append(
                DraftQualityHit(
                    "timeline_chars_per_second",
                    f"{chars}字/{duration}秒={rate:.1f}字/秒 > {TIMELINE_CHARS_PER_SECOND_MAX}",
                    match.group(0),
                )
            )
        elif rate < TIMELINE_CHARS_PER_SECOND_MIN:
            hits.append(
                DraftQualityHit(
                    "timeline_chars_per_second",
                    f"{chars}字/{duration}秒={rate:.1f}字/秒 < {TIMELINE_CHARS_PER_SECOND_MIN}",
                    match.group(0),
                )
            )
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
        *attribution_claim_hits(content),
        *unsourced_universal_claim_hits(content),
        *fabricated_number_hits(content),
        *comparison_count_hits(content),
        *narration_wording_hits(content),
        *timecode_hits(content),
        *step_list_consistency_hits(content),
        *footer_stats_hits(content),
        *shot_count_mismatch_hits(content),
        *shot_numbering_hits(content),
        *speech_rate_hits(content),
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
    "SPEECH_RATE_MAX",
    "TIMELINE_CHARS_PER_SECOND_MAX",
    "TIMELINE_CHARS_PER_SECOND_MIN",
    "UNIVERSAL_CLAIM_TOKENS",
    "UNSOURCED_EVIDENCE_TOKENS",
    "DraftQualityError",
    "DraftQualityHit",
    "attribution_claim_hits",
    "comparison_count_hits",
    "correct_footer_stats",
    "draft_quality_violations",
    "fabricated_number_hits",
    "footer_stats_hits",
    "is_placeholder_brand",
    "narration_wording_hits",
    "normalize_timecodes",
    "placeholder_brand_hits",
    "prompt_vars",
    "repeated_frame_hits",
    "shot_count",
    "shot_count_mismatch_hits",
    "shot_numbering_hits",
    "speech_rate_hits",
    "spoken_char_count",
    "step_list_consistency_hits",
    "timecode_hits",
    "timeline_chars_per_second_hits",
    "timeline_duration_seconds",
    "unsourced_evidence_hits",
    "unsourced_universal_claim_hits",
]
