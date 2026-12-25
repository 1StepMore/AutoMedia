"""Tests for ``scripts/srt_quality_gate.py``.

The gate catches structural SRT issues and caption word-splits (a cue boundary
that cuts mid-word/mid-phrase).  Tests drive the script through a subprocess
with the current interpreter so the CLI contract (args, exit codes, JSON) is
exercised end-to-end.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "srt_quality_gate.py"
FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "srt" / "am__narration-20261219.srt"


def _run(*args: str | Path, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *(str(a) for a in args)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=cwd or Path(__file__).resolve().parents[2],
        check=False,
    )


def _write_srt(tmp_path: Path, name: str, content: str) -> Path:
    path = tmp_path / name
    path.write_text(content, encoding="utf-8", newline="\n")
    return path


GOOD_SRT = """\
1
00:00:00,000 --> 00:00:02,000
你好，这是第一句。

2
00:00:02,000 --> 00:00:04,500
这是第二句，完整收尾。

3
00:00:04,500 --> 00:00:06,000
第三句也正常！
"""


def test_real_negative_sample_has_split_mid_phrase() -> None:
    """The real 2026-12-19 narration SRT contains a known mid-phrase split."""
    assert FIXTURE.is_file(), f"fixture missing: {FIXTURE}"
    result = _run(FIXTURE, "--json")

    assert result.returncode == 1, result.stdout + result.stderr
    payload = json.loads(result.stdout)
    kinds = [d["kind"] for d in payload["defects"]]
    assert "SPLIT_MID_PHRASE" in kinds

    # The known defect: "做内" / "容，" (内容 split across cue 1->2).
    messages = "\n".join(d.get("message", "") for d in payload["defects"])
    tails = "\n".join(d.get("tail", "") for d in payload["defects"])
    heads = "\n".join(d.get("head", "") for d in payload["defects"])
    assert "做内" in tails
    assert "容，" in heads
    # Also surfaced in the human-readable message.
    assert "做内" in messages
    assert "容，" in messages


def test_good_srt_exits_zero(tmp_path: Path) -> None:
    good = _write_srt(tmp_path, "good.srt", GOOD_SRT)
    result = _run(good, "--json")

    assert result.returncode == 0, result.stdout + result.stderr
    payload = json.loads(result.stdout)
    assert payload["defects"] == []
    assert payload["files"][0]["defects"] == 0


def test_canary_fixed_inline_is_clean(tmp_path: Path) -> None:
    """Same content as the real defect but not split: must pass (not always-red)."""
    fixed = _write_srt(
        tmp_path,
        "fixed.srt",
        """\
1
00:00:00,000 --> 00:00:03,447
很多 solo founder 做内容，

2
00:00:03,447 --> 00:00:06,129
问题往往不是工具不够多，

3
00:00:06,129 --> 00:00:08,236
而是选题、生产、分发。
""",
    )
    result = _run(fixed, "--json")

    assert result.returncode == 0, result.stdout + result.stderr
    payload = json.loads(result.stdout)
    assert payload["defects"] == []


def test_english_word_split_detected(tmp_path: Path) -> None:
    broken = _write_srt(
        tmp_path,
        "latin.srt",
        """\
1
00:00:00,000 --> 00:00:01,000
This is inter

2
00:00:01,000 --> 00:00:02,000
national news.
""",
    )
    result = _run(broken, "--json")

    assert result.returncode == 1, result.stdout + result.stderr
    payload = json.loads(result.stdout)
    kinds = [d["kind"] for d in payload["defects"]]
    assert "SPLIT_LATIN_WORD" in kinds
    assert any("inter" in d.get("tail", "") for d in payload["defects"])
    assert any("national" in d.get("head", "") for d in payload["defects"])


def test_structural_time_reversed(tmp_path: Path) -> None:
    bad = _write_srt(
        tmp_path,
        "reversed.srt",
        """\
1
00:00:05,000 --> 00:00:06,000
后面一句。

2
00:00:02,000 --> 00:00:03,000
时间倒退了。
""",
    )
    result = _run(bad, "--json")

    assert result.returncode == 1, result.stdout + result.stderr
    payload = json.loads(result.stdout)
    kinds = [d["kind"] for d in payload["defects"]]
    assert "TIME_REVERSED" in kinds


def test_structural_end_not_after_start(tmp_path: Path) -> None:
    bad = _write_srt(
        tmp_path,
        "bad_duration.srt",
        """\
1
00:00:02,000 --> 00:00:02,000
零时长。

2
00:00:03,000 --> 00:00:02,500
结束早于开始。
""",
    )
    result = _run(bad, "--json")

    assert result.returncode == 1, result.stdout + result.stderr
    payload = json.loads(result.stdout)
    kinds = [d["kind"] for d in payload["defects"]]
    assert "NON_POSITIVE_DURATION" in kinds
    # both cues are bad
    assert kinds.count("NON_POSITIVE_DURATION") == 2


def test_structural_empty_text(tmp_path: Path) -> None:
    bad = _write_srt(
        tmp_path,
        "empty.srt",
        """\
1
00:00:00,000 --> 00:00:01,000

2
00:00:01,000 --> 00:00:02,000
有内容。
""",
    )
    result = _run(bad, "--json")

    assert result.returncode == 1, result.stdout + result.stderr
    payload = json.loads(result.stdout)
    kinds = [d["kind"] for d in payload["defects"]]
    assert "EMPTY_TEXT" in kinds
