#!/usr/bin/env python3
"""SRT quality gate: structural checks + caption word-split detection.

Usage::

    python3 scripts/srt_quality_gate.py <file.srt|dir> [<...>] [--json]

Exit codes:
    0  clean (no defects)
    1  defects found
    2  usage error / unreadable input
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path

EXIT_OK = 0
EXIT_DEFECTS = 1
EXIT_USAGE = 2

TIMECODE_RE = re.compile(r"^(\d{2}):(\d{2}):(\d{2}),(\d{3})$")
TIMELINE_RE = re.compile(
    r"^(\d{2}:\d{2}:\d{2},\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2},\d{3})(?:\s.*)?$"
)

# Trailing punctuation that means the cue ended cleanly (no mid-phrase split).
TAIL_PUNCT = set("。！？!?；;，,、…：:.")
# Leading punctuation that means the next cue is a continuation (no split).
HEAD_PUNCT = set("。！？!?；;，,、…：:.,)]}”’》）」』")


@dataclass
class Cue:
    index: int
    start_ms: int
    end_ms: int
    start_raw: str
    end_raw: str
    text: str
    source: str


def _parse_timecode(raw: str) -> int | None:
    m = TIMECODE_RE.match(raw)
    if not m:
        return None
    h, mi, s, ms = (int(x) for x in m.groups())
    return ((h * 60 + mi) * 60 + s) * 1000 + ms


def parse_srt(text: str, source: str) -> tuple[list[Cue], list[dict[str, str]]]:
    """Parse SRT text into cues and structural defects."""
    defects: list[dict[str, str]] = []
    # Normalize line endings and strip BOM.
    text = text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    # Split into blocks on blank lines.
    blocks: list[list[str]] = []
    current: list[str] = []
    for line in text.split("\n"):
        if line.strip() == "":
            if current:
                blocks.append(current)
                current = []
        else:
            current.append(line)
    if current:
        blocks.append(current)

    cues: list[Cue] = []
    expected_index = 1
    prev_start_ms: int | None = None

    for block in blocks:
        if not block:
            continue
        # First line should be the index.
        index_line = block[0].strip()
        if not index_line.isdigit():
            defects.append(
                {
                    "kind": "BAD_INDEX",
                    "file": source,
                    "message": f"expected numeric cue index, got {index_line!r}",
                }
            )
            # Try to recover: if the second line looks like a timeline,
            # treat first as bad index but continue.
            index = -1
        else:
            index = int(index_line)
            if index != expected_index:
                defects.append(
                    {
                        "kind": "INDEX_MISMATCH",
                        "file": source,
                        "message": f"expected cue index {expected_index}, got {index}",
                    }
                )
            expected_index = index + 1 if index > 0 else expected_index + 1

        if len(block) < 2:
            defects.append(
                {
                    "kind": "MISSING_TIMELINE",
                    "file": source,
                    "message": f"cue {index_line!r} missing timeline",
                }
            )
            continue

        timeline = block[1].strip()
        tm = TIMELINE_RE.match(timeline)
        if not tm:
            defects.append(
                {
                    "kind": "BAD_TIMELINE",
                    "file": source,
                    "message": f"cue {index_line!r} has unparseable timeline {timeline!r}",
                }
            )
            # Still try to capture text for downstream? skip.
            continue

        start_raw, end_raw = tm.group(1), tm.group(2)
        start_ms = _parse_timecode(start_raw)
        end_ms = _parse_timecode(end_raw)
        if start_ms is None or end_ms is None:
            defects.append(
                {
                    "kind": "BAD_TIMECODE",
                    "file": source,
                    "message": f"cue {index_line!r} has invalid timecode {timeline!r}",
                }
            )
            continue

        if end_ms <= start_ms:
            defects.append(
                {
                    "kind": "NON_POSITIVE_DURATION",
                    "file": source,
                    "message": (
                        f"cue {index_line!r} end <= start ({start_raw} --> {end_raw})"
                    ),
                }
            )

        if prev_start_ms is not None and start_ms < prev_start_ms:
            defects.append(
                {
                    "kind": "TIME_REVERSED",
                    "file": source,
                    "message": (
                        f"cue {index_line!r} start {start_raw} goes back before previous cue"
                    ),
                }
            )
        prev_start_ms = start_ms

        text_lines = block[2:]
        cue_text = "\n".join(text_lines).strip()
        if not cue_text:
            defects.append(
                {
                    "kind": "EMPTY_TEXT",
                    "file": source,
                    "message": f"cue {index_line!r} has empty text",
                }
            )

        cues.append(
            Cue(
                index=index,
                start_ms=start_ms,
                end_ms=end_ms,
                start_raw=start_raw,
                end_raw=end_raw,
                text=cue_text,
                source=source,
            )
        )

    return cues, defects


def _last_char(text: str) -> str:
    stripped = text.rstrip()
    return stripped[-1] if stripped else ""


def _first_char(text: str) -> str:
    stripped = text.lstrip()
    return stripped[0] if stripped else ""


def _is_punct_char(ch: str) -> bool:
    if not ch:
        return False
    if ch in TAIL_PUNCT or ch in HEAD_PUNCT:
        return True
    cat = unicodedata.category(ch)
    return cat.startswith("P")


def _is_latin_word_char(ch: str) -> bool:
    return bool(ch) and ("A" <= ch <= "Z" or "a" <= ch <= "z" or "0" <= ch <= "9")


def _is_wordish_char(ch: str) -> bool:
    """Non-space, non-punctuation char (includes CJK/letters/digits)."""
    if not ch:
        return False
    if ch.isspace():
        return False
    # Treat common punctuation/symbols as non-wordish.
    if ch in TAIL_PUNCT or ch in HEAD_PUNCT:
        return False
    # ASCII punctuation/symbols are non-wordish.
    if ch.isascii() and not ch.isalnum():
        return False
    # Unicode punctuation (quotes, brackets, dashes, etc.) is non-wordish.
    cat = unicodedata.category(ch)
    if cat.startswith("P") or cat.startswith("S"):
        return False
    # Letters, digits, CJK, other scripts count as wordish.
    return cat.startswith("L") or cat.startswith("N") or cat.startswith("M")


def _excerpt_tail(text: str, limit: int = 12) -> str:
    stripped = text.rstrip()
    return stripped[-limit:]


def _excerpt_head(text: str, limit: int = 12) -> str:
    stripped = text.lstrip()
    return stripped[:limit]


def check_word_splits(cues: Sequence[Cue]) -> list[dict[str, str]]:
    """Detect caption word-splits between adjacent cues."""
    defects: list[dict[str, str]] = []
    for prev, nxt in pairwise(cues):
        tail_ch = _last_char(prev.text)
        head_ch = _first_char(nxt.text)
        if not tail_ch or not head_ch:
            continue
        # Previous ends with terminal/pause punctuation => clean.
        if tail_ch in TAIL_PUNCT:
            continue
        # Next starts with punctuation => continuation, clean.
        if _is_punct_char(head_ch):
            continue

        tail_excerpt = _excerpt_tail(prev.text)
        head_excerpt = _excerpt_head(nxt.text)
        location = f"CUE {prev.index}->{nxt.index}"
        excerpt = f"{tail_excerpt!r} | {head_excerpt!r}"

        if _is_latin_word_char(tail_ch) and _is_latin_word_char(head_ch):
            defects.append(
                {
                    "kind": "SPLIT_LATIN_WORD",
                    "file": prev.source,
                    "cue": str(prev.index),
                    "next_cue": str(nxt.index),
                    "message": f"{location}: {excerpt}",
                    "tail": tail_excerpt,
                    "head": head_excerpt,
                }
            )
            continue

        if _is_wordish_char(tail_ch) and _is_wordish_char(head_ch):
            defects.append(
                {
                    "kind": "SPLIT_MID_PHRASE",
                    "file": prev.source,
                    "cue": str(prev.index),
                    "next_cue": str(nxt.index),
                    "message": f"{location}: {excerpt}",
                    "tail": tail_excerpt,
                    "head": head_excerpt,
                }
            )

    return defects


def collect_srt_files(inputs: Sequence[str]) -> list[Path]:
    files: list[Path] = []
    for raw in inputs:
        path = Path(raw)
        if path.is_dir():
            files.extend(sorted(p for p in path.rglob("*.srt") if p.is_file()))
        else:
            files.append(path)
    # Deduplicate while preserving order.
    seen: set[Path] = set()
    unique: list[Path] = []
    for f in files:
        resolved = f.resolve()
        if resolved not in seen:
            seen.add(resolved)
            unique.append(f)
    return unique


def check_file(path: Path) -> tuple[list[dict[str, str]], dict[str, object]]:
    source = str(path)
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise OSError(f"cannot read {source}: {exc}") from exc

    cues, structural = parse_srt(text, source)
    splits = check_word_splits(cues)
    defects = structural + splits
    info = {
        "file": source,
        "cues": len(cues),
        "defects": len(defects),
    }
    return defects, info


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="srt_quality_gate.py",
        description="Check SRT files for structural issues and caption word-splits.",
    )
    parser.add_argument(
        "inputs",
        nargs="+",
        help="SRT file(s) or directory(ies) to check.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="json_output",
        help="Emit JSON report to stdout.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        files = collect_srt_files(args.inputs)
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_USAGE

    if not files:
        print("error: no .srt files found", file=sys.stderr)
        return EXIT_USAGE

    # Validate inputs exist.
    for f in files:
        if not f.exists():
            print(f"error: file not found: {f}", file=sys.stderr)
            return EXIT_USAGE

    all_defects: list[dict[str, str]] = []
    file_infos: list[dict[str, object]] = []
    for f in files:
        try:
            defects, info = check_file(f)
        except OSError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return EXIT_USAGE
        all_defects.extend(defects)
        file_infos.append(info)

    report = {"defects": all_defects, "files": file_infos}

    if args.json_output:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        if all_defects:
            for d in all_defects:
                kind = d.get("kind", "DEFECT")
                msg = d.get("message", "")
                src = d.get("file", "")
                print(f"[{kind}] {src}: {msg}")
            print(f"found {len(all_defects)} defect(s) in {len(files)} file(s)")
        else:
            print(f"ok: {len(files)} file(s), no defects")

    return EXIT_DEFECTS if all_defects else EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
