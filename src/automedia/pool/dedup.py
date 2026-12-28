"""TopicDeduplicator — title-based deduplication for the topic pool.

The matcher combines a lexical similarity score (``difflib.SequenceMatcher``
on a normalized/canonical representation) with a small set of semantic rules
derived from the topic-identity rubric:

* R5 — pure surface differences (case, fullwidth/halfwidth, punctuation,
  spacing, modal/filler words, synonym word order) collapse to the same
  canonical form and count as the same topic.
* R4 — different numbers / version numbers / years identify different events,
  so conflicting numeric tokens veto a match (unless one side merely adds an
  extra detail number on top of the other's numbers).
* R2 — same subject but a different action (release vs evaluation vs pricing
  vs security vs funding …) is a different topic; action keyword groups are
  compared and incompatible sets veto a match.
* R6 — an empty title or a title made of generic words only (e.g. "AI") is
  never considered a duplicate of a more specific title.
* R1/R5 — containment: when the content of one canonical title is fully
  present in the other (reordering, added qualifier/detail, alternate
  wording), they describe the same subject-and-action event.

Threshold: content similarity > threshold → duplicate; the default threshold
comes from the runtime registry ``rules/AM-H3-1.yaml`` (rule AM-H3-1).
"""

from __future__ import annotations

import re
import unicodedata
from collections import Counter
from difflib import SequenceMatcher

from structlog import get_logger

from automedia.pool.decision_rules import rule_param

log = get_logger(__name__)

# Words that carry no topic identity on their own (R5 filler / R6 generic).
_FILLER_WORDS = (
    "大模型",
    "模型",
    "正式",
    "最新",
    "版本",
    "功能",
    "完成",
    "美元",
    "啦",
    "了",
)

# Generic vocabulary: a title reducible to only these words is not specific (R6).
_GENERIC_WORDS = (
    "aigc",
    "人工智能",
    "编程",
    "工具",
    "技术",
    "科技",
    "视频",
    "生成",
    "智能体",
    "agent",
    "ai",
)

# Domain/presentation vocabulary ignored when computing the residual content
# similarity, so that shared boilerplate ("AI 工具对比") cannot alone make two
# different subjects look like duplicates (R3).
_GLOSSARY_WORDS = (
    "人工智能",
    "编程",
    "工具",
    "视频",
    "生成",
    "技术",
    "科技",
    "大模型",
    "模型",
    "智能体",
    "指南",
    "对比",
    "评测",
    "测评",
    "横评",
    "排行",
    "框架",
    "应用",
    "领域",
    "行业",
    "助手",
    "模式",
    "aigc",
    "agent",
    "ai",
)

# Action keyword groups (R2). Synonyms map to the same group so that
# "发布"/"推出"/"上线" are treated as the same action, while e.g. release vs
# evaluation vs pricing are different actions.
_ACTION_GROUPS: dict[str, tuple[str, ...]] = {
    "release": ("发布", "推出", "上线", "开源", "宣布", "发售", "公开"),
    "update": ("更新", "升级"),
    "eval": ("评测", "测评", "实测", "横评", "对比"),
    "price": ("涨价", "降价", "定价", "价格", "提价"),
    "funding": ("融资", "投资"),
    "valuation": ("估值",),
    "security": ("安全", "漏洞"),
    "report": ("报告",),
    "join": ("加入", "纳入"),
    "guide": ("指南", "教程"),
}

_BRACKET_RE = re.compile(r"[（(][^）)]*[）)]")
_NON_TOKEN_RE = re.compile(r"[^\w\u4e00-\u9fff.]+")
_BAD_DOT_RE = re.compile(r"(?<!\d)\.|\.(?!\d)")
_NUMBER_RE = re.compile(r"\d+(?:\.\d+)?")
_DA_BEFORE_NUMBER_RE = re.compile(r"达(?=\s*\d)")
_SPACES_RE = re.compile(r"\s+")


class TopicDeduplicator:
    """Deduplicate topics by title similarity.

    Parameters
    ----------
    threshold : float | None
        Similarity threshold above which two titles are considered duplicates.
        ``None`` reads the default from the ``AM-H3-1`` decision rule registry.
    """

    def __init__(self, threshold: float | None = None) -> None:
        """Initialize the deduplicator with a similarity threshold."""
        if threshold is None:
            threshold = float(rule_param("AM-H3-1", "threshold"))
        self._threshold = threshold

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def is_duplicate(self, title: str, pool_topics: list[str]) -> bool:
        """Check whether *title* is a duplicate of any title in *pool_topics*.

        The decision follows the topic-identity rubric (R1–R6): after
        canonicalization, surface-only differences count as the same topic,
        while conflicting numeric/version tokens (R4), incompatible actions
        (R2), empty/generic-only titles (R6), or different subjects (R3) veto
        a match. Containment (reordering / extra qualifiers) and residual
        similarity above ``threshold`` establish a duplicate.

        Parameters
        ----------
        title : str
            The candidate title.
        pool_topics : list[str]
            Existing titles in the pool.

        Returns
        -------
        bool
            ``True`` if *title* describes the same topic as any pool title.
        """
        if not title or not pool_topics:
            return False
        return any(_is_same_topic(title, existing, self._threshold) for existing in pool_topics)

    def mark_cluster_duplicates(self, topics: list[dict]) -> list[str]:
        """Identify cluster-level duplicates in a list of topics.

        Scans pairwise and collects titles that are duplicates of an
        earlier (kept) topic.  The first occurrence is always kept.

        Parameters
        ----------
        topics : list[dict]
            Each dict must have a ``title`` key.

        Returns
        -------
        list[str]
            Titles that should be **removed** (duplicates).
        """
        if not topics:
            return []

        kept: list[str] = []
        duplicates: list[str] = []

        for t in topics:
            title = t.get("title", "")
            if self.is_duplicate(title, kept):
                duplicates.append(title)
            else:
                kept.append(title)

        return duplicates

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def threshold(self) -> float:
        """Return the current similarity threshold."""
        return self._threshold


# ------------------------------------------------------------------
# Module-level helpers
# ------------------------------------------------------------------


def _normalize(text: str) -> str:
    """Normalize text for comparison: strip, lowercase, collapse whitespace."""
    return " ".join(text.strip().lower().split())


def _canonicalize(text: str) -> str:
    """Canonical form used by the rubric rules.

    Applies NFKC (fullwidth/halfwidth folding), case folding, removes
    bracketed annotations (e.g. "(更正)", "(2026 版)" — they annotate the same
    topic rather than creating a new one), turns punctuation into spaces while
    preserving dots inside version numbers, and drops filler/modal words
    (R5). A verb "达" immediately before a number is also dropped as filler.
    """
    normalized = unicodedata.normalize("NFKC", text).strip().lower()
    normalized = _BRACKET_RE.sub(" ", normalized)
    normalized = _NON_TOKEN_RE.sub(" ", normalized)
    normalized = _BAD_DOT_RE.sub(" ", normalized)
    for filler in _FILLER_WORDS:
        normalized = normalized.replace(filler, " ")
    normalized = _DA_BEFORE_NUMBER_RE.sub(" ", normalized)
    return _SPACES_RE.sub(" ", normalized).strip()


def _strip_words(text: str, words: tuple[str, ...]) -> str:
    """Remove vocabulary *words* from *text* using word boundaries for ASCII."""
    result = text
    for word in words:
        if word.isascii():
            result = re.sub(
                rf"(?<![a-z0-9]){re.escape(word)}(?![a-z0-9])", " ", result
            )
        else:
            result = result.replace(word, " ")
    return _SPACES_RE.sub(" ", result).strip()


def _numbers(text: str) -> set[str]:
    """Extract numeric tokens (including version/year fragments)."""
    return set(_NUMBER_RE.findall(text))


def _action_groups(text: str) -> set[str]:
    """Return the set of action groups mentioned in *text*."""
    return {
        group
        for group, keywords in _ACTION_GROUPS.items()
        if any(keyword in text for keyword in keywords)
    }


def _char_contained(left: str, right: str) -> bool:
    """Return True if one title's characters are a multiset subset of the other.

    This captures reordering and added qualifiers/details (R1/R5): the shorter
    text is the same topic with words rearranged or extra detail appended.
    """
    left_counter = Counter(left.replace(" ", ""))
    right_counter = Counter(right.replace(" ", ""))
    return left_counter <= right_counter or right_counter <= left_counter


def _strip_actions(text: str) -> str:
    """Remove action keywords (their compatibility is checked separately)."""
    result = text
    for keywords in _ACTION_GROUPS.values():
        for keyword in keywords:
            result = result.replace(keyword, " ")
    return _SPACES_RE.sub(" ", result).strip()


def _content_similarity(left: str, right: str) -> float:
    """SequenceMatcher similarity on residual content.

    Glossary/boilerplate words and action verbs are stripped first so shared
    framing cannot mask a different subject (R3); action compatibility is
    already enforced separately (R2).
    """
    left_core = _strip_words(_strip_actions(left), _GLOSSARY_WORDS)
    right_core = _strip_words(_strip_actions(right), _GLOSSARY_WORDS)
    if not left_core or not right_core:
        return 0.0
    return SequenceMatcher(None, left_core, right_core).ratio()


def _is_same_topic(title: str, existing: str, threshold: float) -> bool:
    """Decide whether two titles describe the same topic under rubric R1–R6."""
    left = _canonicalize(title)
    right = _canonicalize(existing)
    if not left or not right:
        return False

    # R5: identical after canonicalization.
    if left == right:
        return True

    # R4: conflicting numbers / versions / years mean different events.
    left_numbers = _numbers(left)
    right_numbers = _numbers(right)
    if left_numbers != right_numbers:
        subset_only = (
            bool(left_numbers)
            and bool(right_numbers)
            and (left_numbers < right_numbers or right_numbers < left_numbers)
        )
        if not subset_only:
            return False

    # R6: a generic-only title is not the same topic as a more specific one.
    left_generic = not _strip_words(left, _GENERIC_WORDS)
    right_generic = not _strip_words(right, _GENERIC_WORDS)
    if left_generic != right_generic:
        return False

    # R1/R5: containment — reordering, added qualifier or appended detail.
    if _char_contained(left, right):
        return True

    # R2: same subject but incompatible actions (release vs eval vs price …).
    left_actions = _action_groups(left)
    right_actions = _action_groups(right)
    if left_actions and right_actions and left_actions != right_actions:
        return False

    # R3 fallback: residual similarity on content words.
    return _content_similarity(left, right) > threshold
