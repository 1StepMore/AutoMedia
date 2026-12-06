#!/usr/bin/env python3
"""Collect raw topic items from a local source fixture into raw/<source>.json.

This is the G1 (collect) production-cell helper. It exercises real pool code
(TopicDeduplicator) to normalize and deduplicate source items, then writes the
artifact in the schema required by the production-capability matrix.

Usage:
    python3 scripts/production_collect.py <source_json> <out_json>

Exit status: 0 on success, 1 on error.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

# Make repo importable when run from repo root.
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from automedia.pool.dedup import TopicDeduplicator  # noqa: E402

REQUIRED_KEYS = ("url", "发布时间", "标题")


def _normalize_item(item: dict) -> dict:
    title = str(item.get("title") or item.get("标题") or "").strip()
    url = str(item.get("url") or "").strip()
    published = str(
        item.get("published_at") or item.get("发布时间") or item.get("pub_time") or ""
    ).strip()
    return {
        "标题": title,
        "url": url,
        "发布时间": published,
        "source": str(item.get("source") or "fixture"),
    }


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print("usage: production_collect.py <source_json> <out_json>", file=sys.stderr)
        return 1
    src = Path(argv[1])
    out = Path(argv[2])
    if not src.is_file():
        print(f"source not found: {src}", file=sys.stderr)
        return 1

    items = json.loads(src.read_text(encoding="utf-8"))
    if not isinstance(items, list):
        print("source must be a JSON list", file=sys.stderr)
        return 1

    dedup = TopicDeduplicator()
    kept: list[dict] = []
    seen_titles: list[str] = []
    for raw in items:
        if not isinstance(raw, dict):
            continue
        norm = _normalize_item(raw)
        if not norm["标题"] or not norm["url"] or not norm["发布时间"]:
            continue
        if dedup.is_duplicate(norm["标题"], seen_titles):
            continue
        seen_titles.append(norm["标题"])
        kept.append(norm)

    # schema guard: every record carries required keys
    for rec in kept:
        for k in REQUIRED_KEYS:
            if k not in rec:
                print(f"missing key {k} in record: {rec}", file=sys.stderr)
                return 1

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(kept, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"count": len(kept), "out": str(out)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
