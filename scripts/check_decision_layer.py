#!/usr/bin/env python3
"""Check that docs/rules/*.md is a *live* contract, not decoration.

A rule card is only worth the paper it is written on if every claim in it can be
falsified by a machine. This script fails when a rule:

  * carries no H1-H5 classification (a rule without a class is a preference),
  * points at a file that does not exist,
  * points at a `path:line` past the end of that file (the line moved and the
    card was not updated - the most common way a card rots),
  * claims a test that does not exist, or
  * appears under "已删除 / 明确不做" without regression evidence.

Deviation from the ideal is allowed but must be *declared*: a bullet written as
"无测试覆盖" is accepted and counted, so the gap shows up in the summary instead
of failing silently.

References resolve the way a human reads them: a bare `export.py:275` continues
the directory of the previous full path in the same rule, and a bare
`__init__.py:3280` is matched against every file of that name in the tree (the
line number has to fit exactly one of them, otherwise the reference is
ambiguous and reported).

The same file runs in every repo of the suite.

Usage:
    python scripts/check_decision_layer.py            # check
    python scripts/check_decision_layer.py --list     # print parsed rules
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
RULES_DIR = REPO_ROOT / "docs" / "rules"

# Two card shapes exist in the suite and both are fine:
#   "### R3 失败必须非零退出（H2）"      - class in the heading
#   "### H1-1 删除必须由 director 发起"   - class as the heading prefix
RULE_HEADING_R = re.compile(r"^###\s+(R\d+)\s*(.*)$")
RULE_HEADING_H = re.compile(r"^###\s+(H[1-5]-\d+)\s*(.*)$")
H_MARKER = re.compile(r"[（(]\s*(H[1-5])|^H([1-5])-")
DELETED_HEADING = re.compile(r"^##\s*(已删除|明确不做)")
BACKTICK = re.compile(r"`([^`]+)`")

PATH_TOKEN = re.compile(
    r"^([A-Za-z0-9_.][A-Za-z0-9_./-]*\.(?:py|md|yaml|yml|json|toml|cfg|ini|txt|sh))"
    r"(?:[:#][A-Za-z0-9_.\[\]:/-]+)*$"
)
TEST_NAME = re.compile(r"::[A-Za-z0-9_.\[\]-]+")

SKIP_DIRS = {".git", ".venv", "node_modules", "__pycache__", ".mypy_cache", "dist", "build"}


@dataclass
class Rule:
    rule_id: str
    title: str
    h_class: str | None = None
    code_refs: list[str] = field(default_factory=list)
    test_refs: list[str] = field(default_factory=list)
    untested_declared: bool = False
    deleted: bool = False
    line: int = 0


SEARCH_ROOTS = ("src", "tests", "scripts", "docs", ".agents")


def _iter_files() -> list[Path]:
    files: list[Path] = []
    for root in SEARCH_ROOTS:
        base = REPO_ROOT / root
        if not base.is_dir():
            continue
        for path in base.rglob("*"):
            if any(part in SKIP_DIRS for part in path.parts):
                continue
            if path.is_file():
                files.append(path)
    return files


_ALL_FILES: list[Path] | None = None


def all_files() -> list[Path]:
    global _ALL_FILES
    if _ALL_FILES is None:
        _ALL_FILES = _iter_files()
    return _ALL_FILES


def _line_count(path: Path) -> int:
    return len(path.read_text(encoding="utf-8", errors="ignore").splitlines())


def resolve(rel: str, context: Path | None) -> tuple[Path | None, str]:
    """Return (path, note). note is non-empty when the reference is ambiguous."""
    rel_path = Path(rel)

    candidates: list[Path] = []
    if context is not None and len(rel_path.parts) == 1:
        candidates.append(context / rel_path)
    if len(rel_path.parts) > 1:
        candidates.append(REPO_ROOT / rel_path)
        candidates.append(REPO_ROOT / "src" / rel_path)
        src = REPO_ROOT / "src"
        if src.is_dir():
            candidates.extend(p / rel_path for p in src.iterdir() if p.is_dir())

    for candidate in candidates:
        if candidate.is_file():
            return candidate, ""

    # Bare filename or unresolved path: search by suffix across the tree.
    matches = [p for p in all_files() if p.as_posix().endswith("/" + rel)]
    if len(matches) == 1:
        return matches[0], ""
    if len(matches) > 1:
        shown = ", ".join(str(m.relative_to(REPO_ROOT)) for m in matches[:3])
        return None, f"ambiguous ({len(matches)} files named {rel}): {shown}"
    return None, ""


def parse_card(path: Path) -> list[Rule]:
    rules: list[Rule] = []
    current: Rule | None = None
    in_deleted = False

    for lineno, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.rstrip()

        heading = RULE_HEADING_R.match(line) or RULE_HEADING_H.match(line)
        if heading:
            body = heading.group(2).strip()
            current = Rule(rule_id=heading.group(1), title=body, line=lineno, deleted=in_deleted)
            marker = H_MARKER.search(heading.group(2)) or H_MARKER.search(heading.group(1))
            if marker:
                current.h_class = marker.group(1) or f"H{marker.group(2)}"
            rules.append(current)
            continue

        if line.startswith("## "):
            in_deleted = bool(DELETED_HEADING.search(line))
            current = None
            continue

        if current is None:
            continue

        if "无测试覆盖" in line:
            current.untested_declared = True

        label_is_test = any(k in line for k in ("测试", "证据"))
        for token in BACKTICK.findall(line):
            token = token.strip()
            if not PATH_TOKEN.match(token):
                continue
            bucket = current.test_refs if label_is_test else current.code_refs
            if token not in bucket:
                bucket.append(token)

    return rules


SOURCE_ROOTS = ("src", "tests", "scripts", "docs", ".agents", "99-Tools")


def is_data_path(rel: str) -> bool:
    """Runtime artifacts (``06_publish/publish_log.json``) are not source files.

    A card may legitimately name one to say "this is where the file lands";
    failing because the file does not exist yet would be a false positive.
    """
    parts = Path(rel).parts
    return len(parts) > 1 and parts[0] not in SOURCE_ROOTS and not rel.endswith(".py")


def check_refs(rule: Rule, errors: list[str], where: str) -> None:
    context: Path | None = None
    for ref in [*rule.code_refs, *rule.test_refs]:
        file_part = TEST_NAME.sub("", ref)
        line_match = re.search(r":(\d+)$", file_part)
        lineno = int(line_match.group(1)) if line_match else None
        rel = re.sub(r":\d+$", "", file_part)

        if is_data_path(rel):
            continue

        target, note = resolve(rel, context)
        if target is None:
            if note:
                errors.append(f"{where}: {note}")
            else:
                errors.append(f"{where}: missing file {rel}")
            continue

        if lineno is not None:
            total = _line_count(target)
            if lineno > total:
                errors.append(
                    f"{where}: {target.relative_to(REPO_ROOT)}:{lineno} is past end of file "
                    f"({total} lines) - the code moved and the card did not follow"
                )
                continue

        context = target.parent


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--list", action="store_true", help="print parsed rules")
    args = parser.parse_args()

    cards = sorted(RULES_DIR.glob("*.md"))
    if not cards:
        print(f"no rule cards under {RULES_DIR.relative_to(REPO_ROOT)}", file=sys.stderr)
        return 1

    errors: list[str] = []
    total_rules = 0
    untested: list[str] = []
    classes: dict[str, int] = {}

    for card in cards:
        rel_card = card.relative_to(REPO_ROOT)
        rules = parse_card(card)
        if not rules:
            errors.append(f"{rel_card}: no rule sections found (### R<n> or ### H<n>-<m>)")

        for rule in rules:
            total_rules += 1
            where = f"{rel_card}:{rule.line} {rule.rule_id}"

            if rule.h_class is None:
                errors.append(f"{where}: no H1-H5 classification")
            else:
                classes[rule.h_class] = classes.get(rule.h_class, 0) + 1

            check_refs(rule, errors, where)

            if not rule.code_refs:
                errors.append(f"{where}: no 代码位置 - where does this rule live?")

            if not rule.test_refs:
                if rule.untested_declared:
                    untested.append(f"{rule.rule_id} {rule.title[:24]}")
                else:
                    errors.append(f"{where}: no 测试/证据 - an untested rule is a wish")

            if rule.deleted and not rule.test_refs:
                errors.append(f"{where}: listed as deleted but carries no regression evidence")

            if args.list:
                print(
                    f"{rule.rule_id:<6} [{rule.h_class or '??'}] {rule.title[:38]:<38} "
                    f"code={len(rule.code_refs)} tests={len(rule.test_refs)}"
                )

    if errors:
        print(f"check FAILED ({len(errors)} problem(s), {total_rules} rule(s)):", file=sys.stderr)
        for problem in errors:
            print(f"  - {problem}", file=sys.stderr)
        return 1

    breakdown = " ".join(f"{k}={v}" for k, v in sorted(classes.items()))
    print(f"check passed: {total_rules} rule(s) in {len(cards)} card(s) ({breakdown})")
    if untested:
        print(f"declared without tests ({len(untested)}): {', '.join(untested[:8])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
