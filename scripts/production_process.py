#!/usr/bin/env python3
"""Process grouped topics into content/<topic>.json (G4 production cell).

Builds a structured content artifact (title/summary/keypoints/body) from
grouped source material. Deterministic/offline: produces a verifiable
structure derived from the input. Uses real text cleaning code.

Usage:
    python3 scripts/production_process.py <groups_json> <out_json>

Exit status: 0 on success, 1 on error.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from automedia.core.text_cleaning import clean_publishable_copy  # noqa: E402


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print("usage: production_process.py <groups_json> <out_json>", file=sys.stderr)
        return 1
    groups_path = Path(argv[1])
    out_path = Path(argv[2])
    if not groups_path.is_file():
        print(f"groups json not found: {groups_path}", file=sys.stderr)
        return 1

    data = json.loads(groups_path.read_text(encoding="utf-8"))
    groups = data.get("groups") if isinstance(data, dict) else None
    if not isinstance(groups, list) or not groups:
        print("groups json must contain non-empty 'groups' list", file=sys.stderr)
        return 1

    # Pick the top group as the focus topic.
    top = groups[0]
    label = str(top.get("label") or "内容生产").strip()
    items = top.get("items") if isinstance(top.get("items"), list) else []
    titles = [
        str(it.get("title") or "").strip() for it in items if str(it.get("title") or "").strip()
    ]
    if not titles:
        # fall back to any title
        for g in groups:
            for it in g.get("items") or []:
                t = str(it.get("title") or "").strip()
                if t:
                    titles.append(t)
        titles = titles[:5]
    if not titles:
        print("no titles found in groups", file=sys.stderr)
        return 1

    focus = titles[0]
    title = f"{label}：{focus}" if focus != label else label
    summary = clean_publishable_copy(
        f"本文基于 {len(titles)} 条相关素材，围绕“{label}”整理出可执行的内容生产要点。"
    )
    keypoints = [f"要点：{t}" for t in titles[:5]]
    while len(keypoints) < 3:
        keypoints.append(f"要点：围绕“{label}”建立可复用的生产流程（补充点 {len(keypoints) + 1}）")
    keypoints = keypoints[: max(3, len(keypoints))]

    body_lines = [
        f"# {title}",
        "",
        "## 概述",
        summary,
        "",
        "## 关键要点",
    ]
    body_lines.extend(f"- {kp}" for kp in keypoints)
    body_lines += ["", "## 正文", ""]
    body_lines.append(
        f"围绕“{label}”这一主题，内容团队需要把采集、清洗、分组与处理串成可验证的流水线。"
    )
    body_lines.append(
        "采集阶段负责拿到原始素材；清洗阶段去除噪声并保留可读正文；分组阶段把相近话题归并；"
        "处理阶段把素材提炼为可发布的结构化内容。"
    )
    for i, t in enumerate(titles[:5], start=1):
        body_lines.append(f"{i}. 素材：{t}。该素材支持当前主题的论证与展开。")
    body_lines.append("")
    body_lines.append("## 结论")
    body_lines.append("当每个环节都有可检查的产物与断言时，生产能力才能被稳定验证。")
    body = clean_publishable_copy("\n".join(body_lines)).strip() + "\n"

    out = {
        "title": title,
        "summary": summary,
        "keypoints": keypoints,
        "body": body,
        "source_count": len(titles),
        "topic": label,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # Handoff artifact for the produce stages: the processed body as markdown so
    # `automedia run --source-path` can consume this cell's output directly.
    md_path = out_path.with_name("topic.md")
    md_path.write_text(body, encoding="utf-8")
    print(
        json.dumps(
            {"out": str(out_path), "md": str(md_path), "keypoints": len(keypoints)},
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
