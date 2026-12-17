#!/usr/bin/env python3
"""Emit the spoken (narrated) text of a storyboard draft.

The narration stage reads only the lines a narrator would actually speak
(``旁白：`` / ``口播：`` / ``画外音：`` segments), not stage directions such as
``[画面：…]`` or ``**镜2（…）**`` (AutoMedia#836).  Validation scenarios that
compare a subtitle against "the narrated script" must use the same projection,
or the comparison is diluted by text nobody ever spoke.

Usage::

    python3 scripts/production_spoken_text.py <draft.md> <out.txt>

Writes the spoken lines, one per line, to ``<out.txt>`` and prints
``spoken_chars=<N>`` on stdout.  Exit status:

* 0 — spoke lines written
* 2 — the draft contains no spoken lines (nothing is written)
* 1 — usage or I/O error
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from automedia.pipelines.audio_pipeline import extract_spoken_lines  # noqa: E402

EXIT_OK = 0
EXIT_FAILURE = 1
EXIT_NO_SPOKEN_LINES = 2


def spoken_lines(text: str) -> list[str]:
    """Project a draft onto the lines the narrator reads.

    Primary authority is the product's :func:`extract_spoken_lines` (the same
    function ``runner._narration_text`` uses since #836).  When it yields
    nothing, fall back to ``strip_narration_markup`` — the free-form path the
    runner takes for drafts without spoken labels.
    """
    lines = extract_spoken_lines(text)
    if lines:
        return lines

    from automedia.pipelines.narration import strip_narration_markup

    cleaned = strip_narration_markup(text or "")
    return [stripped for line in cleaned.splitlines() if (stripped := line.strip())]


def main(argv: list[str] | None = None) -> int:
    """Run the extractor and return the process exit code."""
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 2:
        print(
            "usage: production_spoken_text.py <draft.md> <out.txt>",
            file=sys.stderr,
        )
        return EXIT_FAILURE

    draft_path, out_path = Path(args[0]), Path(args[1])
    try:
        text = draft_path.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"error: cannot read {draft_path}: {exc}", file=sys.stderr)
        return EXIT_FAILURE

    lines = spoken_lines(text)
    if not lines:
        print(f"error: no spoken lines found in {draft_path}", file=sys.stderr)
        return EXIT_NO_SPOKEN_LINES

    try:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    except OSError as exc:
        print(f"error: cannot write {out_path}: {exc}", file=sys.stderr)
        return EXIT_FAILURE

    print(f"spoken_chars={sum(len(line) for line in lines)}")
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
