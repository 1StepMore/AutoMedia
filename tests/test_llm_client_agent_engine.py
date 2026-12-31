"""BYOM engine=agent answer source at the single LLM choke point (#913)."""

from __future__ import annotations

import json
import os
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from pydantic import BaseModel

from automedia.core import llm_client
from automedia.core.llm_client import (
    BYOM_ANSWERS_ENV,
    BYOM_PLAN_ENV,
    LLM_ENGINE_ENV,
    AgentAnswerPending,
    agent_req_id,
    llm_complete,
    llm_complete_structured_safe,
    llm_provider_configured,
    resolve_llm_engine,
)


@pytest.fixture(autouse=True)
def _clear_byom_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for key in [k for k in os.environ if k.startswith("AUTOMEDIA_")]:
        monkeypatch.delenv(key, raising=False)
    llm_client.reset_agent_pending()


class _Score(BaseModel):
    score: float
    note: str = ""


def _wire_byom(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path]:
    plan = tmp_path / "byom" / "plan.jsonl"
    answers = tmp_path / "byom" / "answers.jsonl"
    monkeypatch.setenv(LLM_ENGINE_ENV, "agent")
    monkeypatch.setenv(BYOM_PLAN_ENV, str(plan))
    monkeypatch.setenv(BYOM_ANSWERS_ENV, str(answers))
    return plan, answers


def test_engine_defaults_to_llm_and_env_switch(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(LLM_ENGINE_ENV, raising=False)
    assert resolve_llm_engine({}) == "llm"
    assert resolve_llm_engine({"llm": {"engine": "agent"}}) == "agent"

    monkeypatch.setenv(LLM_ENGINE_ENV, "agent")
    assert resolve_llm_engine({}) == "agent"
    monkeypatch.setenv(LLM_ENGINE_ENV, "llm")
    assert resolve_llm_engine({"llm": {"engine": "agent"}}) == "llm"


def test_req_id_is_stable_and_ignores_extra_params() -> None:
    messages = [{"role": "user", "content": "hello"}]
    first = agent_req_id(messages, max_tokens=100, temperature=0.1, json_mode=True)
    second = agent_req_id(list(messages), max_tokens=100, temperature=0.1, json_mode=True)
    other_params = agent_req_id(messages, max_tokens=200, temperature=0.1, json_mode=True)
    assert first == second
    assert first != other_params


def test_miss_appends_plan_and_raises_pending(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan, _answers = _wire_byom(tmp_path, monkeypatch)

    with patch.object(
        llm_client, "_build_client", side_effect=AssertionError("network must not run")
    ):
        with pytest.raises(AgentAnswerPending) as excinfo:
            llm_complete("hi", config={})
        with pytest.raises(AgentAnswerPending):
            llm_complete("hi", config={})

    rows = [json.loads(line) for line in plan.read_text(encoding="utf-8").splitlines() if line]
    assert len(rows) == 1
    row = rows[0]
    assert row["req_id"] == excinfo.value.req_id
    assert row["kind"] == "text_generation"
    assert row["stage"] == "text_generation"
    assert row["messages"] == [{"role": "user", "content": "hi"}]
    assert row["params"] == {"max_tokens": 2048, "temperature": 0.7, "json_mode": False}
    assert llm_client.pending_answer_count() == 1


def test_hit_returns_answer_text_without_touching_provider(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan, answers = _wire_byom(tmp_path, monkeypatch)
    messages = [{"role": "user", "content": "hi"}]
    req_id = agent_req_id(messages, max_tokens=2048, temperature=0.7, json_mode=False)
    answers.parent.mkdir(parents=True, exist_ok=True)
    answers.write_text(
        json.dumps({"req_id": req_id, "text": "hello from harness"}) + "\n",
        encoding="utf-8",
    )

    with patch.object(
        llm_client, "_build_client", side_effect=AssertionError("network must not run")
    ):
        result = llm_complete("hi", config={})

    assert result == "hello from harness"
    assert not plan.exists()
    assert llm_provider_configured({}) is True


def test_structured_agent_answer_uses_normal_parse_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan, answers = _wire_byom(tmp_path, monkeypatch)
    messages = [{"role": "user", "content": "rate"}]
    req_id = agent_req_id(
        messages,
        max_tokens=4096,
        temperature=0.7,
        json_mode=True,
        response_format="_Score",
    )
    answers.parent.mkdir(parents=True, exist_ok=True)
    answers.write_text(
        json.dumps({"req_id": req_id, "text": '{"score": 0.9, "note": "ok"}'}) + "\n",
        encoding="utf-8",
    )

    result = llm_complete_structured_safe("rate", response_format=_Score, config={})
    assert result.score == 0.9
    assert result.note == "ok"
    assert not plan.exists()


def test_default_engine_still_uses_live_provider(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv(LLM_ENGINE_ENV, raising=False)
    plan = tmp_path / "plan.jsonl"
    monkeypatch.setenv(BYOM_PLAN_ENV, str(plan))
    monkeypatch.setenv(BYOM_ANSWERS_ENV, str(tmp_path / "answers.jsonl"))

    response = MagicMock()
    response.choices = [MagicMock()]
    response.choices[0].message.content = "live"
    response.choices[0].finish_reason = "stop"
    response.usage = None
    client = MagicMock()
    client.chat.completions.create.return_value = response

    config = {
        "llm": {
            "text_generation": {
                "provider": "stub-provider",
                "model": "stub-model",
                "api_key": "stub-key",
            }
        }
    }
    with patch.object(llm_client, "_build_client", return_value=client):
        result = llm_complete("hi", config=config)

    assert result == "live"
    assert client.chat.completions.create.call_count == 1
    assert not plan.exists()


def test_review_pass_judge_consumes_agent_answer(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from automedia.pipelines import review_pass

    plan, answers = _wire_byom(tmp_path, monkeypatch)
    monkeypatch.setattr(review_pass, "_violation_descriptions", lambda *_: [])

    current = "draft body"
    topic = "topic"
    reviewer_prompt = review_pass._load_reviewer_prompt()
    message = review_pass._review_message(current, topic, "")
    req_id = agent_req_id(
        [
            {"role": "system", "content": reviewer_prompt},
            {"role": "user", "content": message},
        ],
        max_tokens=2048,
        temperature=0.7,
        json_mode=False,
    )
    answers.parent.mkdir(parents=True, exist_ok=True)
    answers.write_text(
        json.dumps({"req_id": req_id, "text": '{"issues": []}'}) + "\n",
        encoding="utf-8",
    )

    content, issues = review_pass.review_and_revise(
        current, topic=topic, config={}, max_rounds=1
    )

    assert content == current
    assert issues == []
    assert not plan.exists()


def test_review_pass_judge_is_pending_not_silently_skipped(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from automedia.pipelines import review_pass

    plan, _answers = _wire_byom(tmp_path, monkeypatch)
    monkeypatch.setattr(review_pass, "_violation_descriptions", lambda *_: [])

    with pytest.raises(AgentAnswerPending):
        review_pass.review_and_revise(
            "draft body", topic="topic", config={}, max_rounds=1
        )

    rows = [json.loads(line) for line in plan.read_text(encoding="utf-8").splitlines() if line]
    assert len(rows) == 1
    assert rows[0]["kind"] == "review_pass"
    assert rows[0]["messages"][0]["content"] == review_pass._load_reviewer_prompt()


def test_vlm_judge_gate_runs_under_agent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from automedia.pipelines.vlm_client import AgentVLMClient, create_vlm_client

    plan, answers = _wire_byom(tmp_path, monkeypatch)
    client = create_vlm_client({"llm": {}})
    assert isinstance(client, AgentVLMClient)

    image = tmp_path / "frame.jpg"
    image.write_bytes(b"fake")
    with pytest.raises(AgentAnswerPending):
        client.judge_frame(str(image), "narration line")

    rows = [json.loads(line) for line in plan.read_text(encoding="utf-8").splitlines() if line]
    assert len(rows) == 1
    assert rows[0]["kind"] == "vision"
    material = json.dumps(rows[0]["messages"], ensure_ascii=False)
    assert "frame.jpg" in material
    assert image.name in material

    answers.parent.mkdir(parents=True, exist_ok=True)
    answers.write_text(
        json.dumps(
            {"req_id": rows[0]["req_id"], "text": '{"related": true, "reason": "ok"}'}
        )
        + "\n",
        encoding="utf-8",
    )
    verdict = client.judge_frame(str(image), "narration line")
    assert verdict == {"related": True, "reason": "ok"}
