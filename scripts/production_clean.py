#!/usr/bin/env python3
"""Clean a raw/dirty source into clean/<source>.md (G2 production cell).

Reads a raw JSON list (G1 output) and/or a dirty HTML/text fixture, strips
HTML tags, collapses consecutive duplicate lines, and writes a Markdown file.

Usage:
    python3 scripts/production_clean.py <raw_json> <dirty_html> <out_md>

Exit status: 0 on success, 1 on error.
"""

from __future__ import annotations

import json
import re
import sys
from html import unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from automedia.core.text_cleaning import clean_publishable_copy  # noqa: E402

_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"[ \t]+")


def strip_html(text: str) -> str:
    text = _TAG_RE.sub(" ", text)
    text = unescape(text)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    # normalize spaces per line but keep line breaks
    lines = [_WS_RE.sub(" ", ln).strip() for ln in text.split("\n")]
    return "\n".join(lines)


def collapse_consecutive_duplicates(lines: list[str]) -> list[str]:
    out: list[str] = []
    for ln in lines:
        if out and ln == out[-1]:
            continue
        out.append(ln)
    return out


def main(argv: list[str]) -> int:
    if len(argv) != 4:
        print("usage: production_clean.py <raw_json> <dirty_html> <out_md>", file=sys.stderr)
        return 1
    raw_path = Path(argv[1])
    dirty_path = Path(argv[2])
    out_path = Path(argv[3])
    if not raw_path.is_file():
        print(f"raw json not found: {raw_path}", file=sys.stderr)
        return 1
    if not dirty_path.is_file():
        print(f"dirty source not found: {dirty_path}", file=sys.stderr)
        return 1

    items = json.loads(raw_path.read_text(encoding="utf-8"))
    dirty = dirty_path.read_text(encoding="utf-8")

    cleaned_dirty = strip_html(dirty)
    # Also run through real text cleaning (publishable-copy cleaner) for the body
    # to exercise real code; it should be a no-op for plain text but is a real call.
    cleaned_dirty = clean_publishable_copy(cleaned_dirty)
    lines = cleaned_dirty.split("\n")
    lines = collapse_consecutive_duplicates(lines)
    # drop leading/trailing empty runs but keep internal single blanks
    text = "\n".join(lines).strip() + "\n"

    parts = ["# 清洗后的素材", "", "## 来源条目", ""]
    for it in items:
        title = str(it.get("标题") or "").strip()
        url = str(it.get("url") or "").strip()
        pub = str(it.get("发布时间") or "").strip()
        if title:
            parts.append(f"- {title} ({pub}) {url}".strip())
    parts += ["", "## 正文", "", text]

    out = "\n".join(parts).strip() + "\n"
    # final safety: ensure no HTML tags remain and no consecutive dup lines
    if _TAG_RE.search(out):
        out = _TAG_RE.sub("", out)
    final_lines = collapse_consecutive_duplicates(out.split("\n"))
    out = "\n".join(final_lines).strip() + "\n"

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(out, encoding="utf-8")
    print(json.dumps({"out": str(out_path), "bytes": len(out.encode("utf-8"))}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
