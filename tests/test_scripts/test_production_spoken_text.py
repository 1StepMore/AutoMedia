"""Tests for ``scripts/production_spoken_text.py``.

The script projects a storyboard draft onto the lines the narrator actually
reads, so a subtitle can be compared with what was spoken instead of the whole
draft (stage directions included).  These tests drive it through a subprocess
with the current interpreter, mirroring ``test_production_artifact.py``.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "production_spoken_text.py"

DRAFT = """\
## 抖音短视频脚本｜主题：播客音频｜品牌：my-brand

**黄金开头（0:00–0:03）**

旁白：「做品牌，视频拍一堆，刷完就忘。」

[画面：竖屏，创作者对着镜头直接开说]
[文字：拍一堆=被忘]
[音效：一声短促的“嗖”]

**镜2（0:03–0:10）**
旁白：「不过有个东西不太一样——播客。」

[画面：地铁上戴耳机的侧脸 → 切到手机播客播放界面滑动]
[音效：耳机插入的“咔哒”声]
"""


def _run(*args: str | Path, cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *(str(arg) for arg in args)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=cwd,
        check=False,
    )


def test_keeps_only_spoken_lines(tmp_path: Path) -> None:
    draft = tmp_path / "script.md"
    draft.write_text(DRAFT, encoding="utf-8")
    out = tmp_path / "spoken.txt"

    result = _run(draft, out, cwd=tmp_path)

    assert result.returncode == 0, result.stderr
    text = out.read_text(encoding="utf-8")
    assert "做品牌，视频拍一堆，刷完就忘。" in text
    assert "不过有个东西不太一样——播客。" in text
    assert "[画面" not in text
    assert "[文字" not in text
    assert "[音效" not in text
    assert "镜2" not in text
    lines = text.splitlines()
    assert len(lines) == 2
    assert result.stdout.strip() == f"spoken_chars={sum(len(line) for line in lines)}"


def test_no_spoken_lines_exits_two_and_writes_nothing(tmp_path: Path) -> None:
    draft = tmp_path / "script.md"
    draft.write_text("[画面：只有舞台指示]\n[音效：叮]\n", encoding="utf-8")
    out = tmp_path / "spoken.txt"

    result = _run(draft, out, cwd=tmp_path)

    assert result.returncode == 2
    assert not out.exists()
    assert "no spoken lines" in result.stderr
