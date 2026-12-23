"""One definition for the CN officialese word list (#442)."""

from __future__ import annotations

from pathlib import Path

from automedia.gates.lexicon import CN_OFFICIALESE_RE


def test_word_list_is_defined_once() -> None:
    root = Path(__file__).resolve().parents[2] / "src" / "automedia"
    hits = sorted(p.name for p in root.rglob("*.py") if "闭环" in p.read_text(encoding="utf-8"))
    assert hits == ["lexicon.py"]


def test_detector_uses_the_shared_patterns() -> None:
    assert CN_OFFICIALESE_RE.search("形成闭环")
    assert CN_OFFICIALESE_RE.search("生态")
    assert not CN_OFFICIALESE_RE.search("生态系统")
