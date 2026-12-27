"""Subtitles must never carry script scaffolding (#878).

The blind-review SRT (``verify-runs/20261125/04_subtitle/narration.srt``)
carried the writer's script structure straight into the captions:
``【黄金开头】[口播]：…`` / ``改稿。【正文】`` / ``判断留给人]【高潮/反转】`` /
``【引导互动】[文字：…]``.  Two gaps let that through:

- the writer wrapped the spoken label in brackets (``[口播]：``), so the plain
  ``口播：`` label regex missed it and the whole script fell back to the
  word-level cleaner, which did not know the inline ``【…】`` section tags;
- the transcript fallback (``AudioPipeline.generate_srt``) applied no cleaning
  at all.

These tests pin the fix: both SRT paths, and the shared cleaner, leave only the
spoken words.  The fixture is synthetic — the production sample is reference
only and never copied into the suite (red line 4).
"""

from __future__ import annotations

import re
from pathlib import Path

from automedia.core.text_cleaning import strip_narration_markup
from automedia.pipelines.audio_pipeline import (
    AudioPipeline,
    extract_spoken_lines,
    has_spoken_labels,
)

#: The marker inventory the DoD requires to be zero in the SRT text.
_MARKER_PATTERNS = {
    "section_tag": r"【[^】\n]*】",
    "bracketed_cue": r"\[(?:口播|旁白|画外音|文字|画面|音效|切|转场)[^\]\n]*\]",
    "colon_label": r"(?:口播|旁白|画外音)\s*[:：]",
    "heading_word": r"黄金开头|正文|高潮|反转|引导互动|开场|收尾",
}

#: A storyboard in the blind-review dialect: inline ``【section】`` tags and a
#: bracketed ``[口播]：`` label.  Synthetic content, same shape as the sample.
SCRIPT = """\
【黄金开头】[口播]：小团队做内容，最拖垮效率的就是重复排版。
【正文】[口播]：把排版、找素材这类重复活儿，全部交给固定流程。
[文字：重复交流程，判断留给人]
【高潮/反转】[口播]：流程只负责把活干顺，判断还得靠人。
【引导互动】[口播]：想让内容生产更顺，评论区聊聊。
"""


def _marker_hits(text: str) -> dict[str, int]:
    return {name: len(re.findall(pat, text)) for name, pat in _MARKER_PATTERNS.items()}


def _srt_words(path: str) -> str:
    """The caption words of an SRT file (sequence numbers / timestamps removed)."""
    return "".join(
        line
        for line in Path(path).read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().isdigit() and "-->" not in line
    )


class TestCleanerStripsInlineTags:
    def test_bracketed_spoken_label_is_recognised(self) -> None:
        assert has_spoken_labels(SCRIPT) is True

    def test_spoken_lines_are_marker_free(self) -> None:
        joined = "".join(extract_spoken_lines(SCRIPT))
        assert _marker_hits(joined) == dict.fromkeys(_MARKER_PATTERNS, 0)
        assert "小团队做内容" in joined
        assert "流程只负责把活干顺" in joined

    def test_freeform_inline_section_tags_are_stripped(self) -> None:
        freeform = "【黄金开头】先跑通流程。\n【正文】再谈产量。"
        cleaned = strip_narration_markup(freeform)
        assert "黄金开头" not in cleaned and "正文" not in cleaned
        assert cleaned.splitlines() == ["先跑通流程。", "再谈产量。"]

    def test_ordinary_bracket_tag_survives(self) -> None:
        """The inline rule is an allowlist — a non-heading tag is kept (#693)."""
        assert strip_narration_markup("【重点】这件事很重要。") == "【重点】这件事很重要。"


class TestSrtIsMarkerFree:
    def test_script_derived_srt_has_no_markers(self, tmp_path: Path) -> None:
        path = AudioPipeline().generate_srt_from_script(
            SCRIPT, 40.0, str(tmp_path / "narration.srt")
        )
        assert path
        words = _srt_words(path)
        assert _marker_hits(words) == dict.fromkeys(_MARKER_PATTERNS, 0)
        assert "小团队做内容" in words

    def test_transcript_srt_has_no_markers(self, tmp_path: Path) -> None:
        """The transcript fallback must clean too (#878)."""
        transcription = {
            "segments": [
                {"start": 0.0, "end": 3.0, "text": "【黄金开头】[口播]：小团队做内容，"},
                {"start": 3.0, "end": 6.0, "text": "最拖垮效率的，就是重复排版、【正文】"},
                {"start": 6.0, "end": 9.0, "text": "【引导互动】"},
            ]
        }
        path = AudioPipeline().generate_srt(transcription, str(tmp_path / "t.srt"))
        words = _srt_words(path)
        assert _marker_hits(words) == dict.fromkeys(_MARKER_PATTERNS, 0)
        assert "小团队做内容" in words
