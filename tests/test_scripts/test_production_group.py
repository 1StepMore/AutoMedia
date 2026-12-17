"""Tests for ``scripts/production_group.py``.

The ``group-topics`` production cell declares "no LLM required": grouping is
deterministic keyword bucketing and the attached relevance score is never
asserted on.  This pins that contract by making any LLM entrypoint fail the
test if it is called (issue #839).
"""

from __future__ import annotations

import json
import runpy
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "scripts" / "production_group.py"
FIXTURE = REPO_ROOT / "scenarios" / "fixtures" / "production" / "raw_source.json"


def test_grouping_runs_without_llm(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    from automedia.core import llm_client

    calls: list[str] = []

    def _forbidden(name: str):
        def _fail(*args: object, **kwargs: object) -> None:
            # Record before raising: TopicScorer swallows scoring errors, so
            # the recorded call (not the exception) is what proves the breach.
            calls.append(name)
            raise AssertionError(f"production_group.py must not call {name}")

        return _fail

    monkeypatch.setattr(
        llm_client, "llm_complete_structured_safe", _forbidden("llm_complete_structured_safe")
    )
    monkeypatch.setattr(llm_client, "llm_complete", _forbidden("llm_complete"))
    monkeypatch.syspath_prepend(str(REPO_ROOT / "src"))

    out = tmp_path / "groups" / "topic.json"
    monkeypatch.setattr(sys, "argv", ["production_group.py", str(FIXTURE), str(out)])

    with pytest.raises(SystemExit) as excinfo:
        runpy.run_path(str(SCRIPT), run_name="__main__")

    assert excinfo.value.code == 0
    assert calls == []
    assert out.is_file() and out.stat().st_size > 0
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert isinstance(payload.get("groups"), list) and payload["groups"]
