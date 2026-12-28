"""Single-source gate for decision rule AM-H3-1 (topic title similarity)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from automedia.pool.decision_rules import clear_cache, load_rule, rule_param
from automedia.pool.dedup import TopicDeduplicator

REPO_ROOT = Path(__file__).resolve().parents[1]
CONTRACT = REPO_ROOT / "docs" / "rules" / "publish-contract.md"
DEDUP_SRC = REPO_ROOT / "src" / "automedia" / "pool" / "dedup.py"

SIMILAR_TITLE_A = "OpenAI发布新一代推理芯片"
SIMILAR_TITLE_B = "OpenAI发布新一代训练芯片"


@pytest.fixture(autouse=True)
def _clear_rule_cache():
    clear_cache()
    yield
    clear_cache()


def test_registry_exists_and_threshold_value():
    rule = load_rule("AM-H3-1")
    assert rule["id"] == "AM-H3-1"
    assert rule["params"]["threshold"] == 0.75


def test_docs_threshold_matches_registry():
    text = CONTRACT.read_text(encoding="utf-8")
    lines = text.splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith("### H3-1"))
    section: list[str] = []
    for line in lines[start + 1 :]:
        if line.startswith("##") or line.startswith("###"):
            break
        section.append(line)

    clause = next(line for line in section if re.search(r">\s*[0-9]+(?:\.[0-9]+)?", line))
    match = re.search(r">\s*([0-9]+(?:\.[0-9]+)?)", clause)
    assert match is not None
    assert float(match.group(1)) == rule_param("AM-H3-1", "threshold")
    assert "AM-H3-1.yaml" in "\n".join(section)


def test_behavior_follows_registry_without_code_change(tmp_path, monkeypatch):
    rules_dir = tmp_path / "rules"
    rules_dir.mkdir()
    registry_file = rules_dir / "AM-H3-1.yaml"

    base = TopicDeduplicator()
    assert base.is_duplicate(SIMILAR_TITLE_B, [SIMILAR_TITLE_A]) is True
    assert base.threshold == 0.75

    registry_file.write_text(
        "id: AM-H3-1\nclass: H3\nversion: 1\n"
        "clause: 选题标题相似度 > threshold 视为同一选题\n"
        "params:\n  threshold: 0.99\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("AUTOMEDIA_DECISION_RULES_DIR", str(rules_dir))
    clear_cache()
    relaxed = TopicDeduplicator()
    assert relaxed.threshold == 0.99
    assert relaxed.is_duplicate(SIMILAR_TITLE_B, [SIMILAR_TITLE_A]) is False

    registry_file.write_text(
        "id: AM-H3-1\nclass: H3\nversion: 1\n"
        "clause: 选题标题相似度 > threshold 视为同一选题\n"
        "params:\n  threshold: 0.5\n",
        encoding="utf-8",
    )
    clear_cache()
    strict = TopicDeduplicator()
    assert strict.threshold == 0.5
    assert strict.is_duplicate(SIMILAR_TITLE_B, [SIMILAR_TITLE_A]) is True


def test_default_threshold_is_not_literal_in_code():
    source = DEDUP_SRC.read_text(encoding="utf-8")
    assert "threshold: float = 0.75" not in source


def test_unknown_rule_raises_key_error():
    with pytest.raises(KeyError):
        load_rule("AM-UNKNOWN-404")


def test_missing_param_raises_value_error(tmp_path, monkeypatch):
    (tmp_path / "AM-EMPTY-1.yaml").write_text(
        "id: AM-EMPTY-1\nparams: {}\n", encoding="utf-8"
    )
    monkeypatch.setenv("AUTOMEDIA_DECISION_RULES_DIR", str(tmp_path))
    clear_cache()
    with pytest.raises(ValueError):
        rule_param("AM-EMPTY-1", "threshold")
