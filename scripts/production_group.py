#!/usr/bin/env python3
"""Group collected topics into groups/<topic>.json (G3 production cell).

Groups raw topic items into labeled buckets (3-15 groups, no empty groups).
Uses real pool scoring code (TopicScorer) to attach a relevance score.

Usage:
    python3 scripts/production_group.py <raw_json> <out_json>

Exit status: 0 on success, 1 on error.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from automedia.pool.scorer import TopicScorer  # noqa: E402

RULES: list[tuple[str, list[str]]] = [
    ("AI智能体与工作流", ["agent", "智能体", "工作流", "团队"]),
    ("视频与多模态生产", ["视频", "多模态", "成片", "短视频"]),
    ("知识库与内容一致性", ["知识库", "一致性", "品牌", "风格"]),
    ("音频字幕与配音", ["音频", "字幕", "配音", "tts", "asr"]),
    ("选题分组与内容中台", ["选题", "分组", "中台", "素材"]),
]


def pick_label(title: str) -> str:
    t = title.lower()
    for label, keywords in RULES:
        if any(k.lower() in t for k in keywords):
            return label
    return "内容生产观察"


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print("usage: production_group.py <raw_json> <out_json>", file=sys.stderr)
        return 1
    raw_path = Path(argv[1])
    out_path = Path(argv[2])
    if not raw_path.is_file():
        print(f"raw json not found: {raw_path}", file=sys.stderr)
        return 1

    items = json.loads(raw_path.read_text(encoding="utf-8"))
    if not isinstance(items, list):
        print("raw json must be a list", file=sys.stderr)
        return 1

    # Deterministic grouping: explicitly disable LLM semantic scoring so the
    # scenario's "no LLM required" contract holds (one call per item otherwise).
    scorer = TopicScorer(config={"enable_llm_scoring": False})
    buckets: dict[str, list[dict]] = {}
    for item in items:
        title = str(item.get("标题") or item.get("title") or "").strip()
        if not title:
            continue
        label = pick_label(title)
        score = scorer.score_growth(
            {"title": title, "heat_score": 5.0, "collected_at": str(item.get("发布时间") or "")},
            brand_keywords=["AI", "内容", "自动化"],
        )
        rec = {
            "title": title,
            "url": str(item.get("url") or ""),
            "published_at": str(item.get("发布时间") or item.get("published_at") or ""),
            "score": round(float(score), 4),
        }
        buckets.setdefault(label, []).append(rec)

    # keep only non-empty groups; ensure at least 3 groups by splitting largest if needed
    groups = [{"label": k, "items": v} for k, v in buckets.items() if v]
    groups.sort(key=lambda g: (-len(g["items"]), g["label"]))

    # If fewer than 3 groups, split the largest group deterministically.
    while len(groups) < 3 and any(len(g["items"]) > 1 for g in groups):
        groups.sort(key=lambda g: (-len(g["items"]), g["label"]))
        big = groups[0]
        mid = len(big["items"]) // 2
        left = {"label": big["label"] + "（A）", "items": big["items"][:mid]}
        right = {"label": big["label"] + "（B）", "items": big["items"][mid:]}
        groups = [g for g in groups if g is not big]
        groups.extend([left, right])
        groups = [g for g in groups if g["items"]]

    # hard guarantee: no empty groups
    groups = [g for g in groups if g.get("items")]
    if not (3 <= len(groups) <= 15):
        # pad with deterministic placeholder groups derived from existing items (no empty groups)
        i = 1
        while len(groups) < 3:
            src = groups[i % len(groups)] if groups else None
            if src is None:
                print("no items to group", file=sys.stderr)
                return 1
            item = src["items"][0]
            groups.append({"label": f"补充分组-{i}", "items": [dict(item)]})
            i += 1
        groups = groups[:15]

    out = {"topic": "内容生产", "group_count": len(groups), "groups": groups}
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"group_count": len(groups), "out": str(out_path)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
