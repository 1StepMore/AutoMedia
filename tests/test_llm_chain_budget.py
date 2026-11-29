
"""Chain-wide wall-clock budget (#739, option A).

A single call may legally take a long time (a real call measured ~522s),
so the per-call timeout stays large; the *chain* (attempts x providers x
degradation passes) is bounded by ``AUTOMEDIA_LLM_TOTAL_BUDGET`` /
``llm.<task>.total_budget`` (default 900s).  These tests pin the
resolution order, the fail-fast guard between providers, the per-client
clamp, and the end-to-end "second provider is never attempted" behavior.
"""

from __future__ import annotations

import time
from unittest.mock import MagicMock

import pytest

from automedia.core import llm_client
from automedia.core.llm_client import (
    LLMError,
    _cap_client_to_budget,
    _guard_chain_budget,
    _llm_chain_budget,
)

TASK = "text_generation"


def _config(task: dict | None = None) -> dict:
    return {"llm": {TASK: task or {}}}


class TestBudgetResolution:
    def test_default_900(self, monkeypatch):
        monkeypatch.delenv("AUTOMEDIA_LLM_TOTAL_BUDGET", raising=False)
        total, deadline = _llm_chain_budget(_config(), TASK)
        assert total == 900.0
        assert 0 < deadline - time.monotonic() <= 900.0

    def test_config_key(self, monkeypatch):
        monkeypatch.delenv("AUTOMEDIA_LLM_TOTAL_BUDGET", raising=False)
        total, _ = _llm_chain_budget(_config({"total_budget": 300}), TASK)
        assert total == 300.0

    def test_env_overrides_config(self, monkeypatch):
        monkeypatch.setenv("AUTOMEDIA_LLM_TOTAL_BUDGET", "120")
        total, _ = _llm_chain_budget(_config({"total_budget": 300}), TASK)
        assert total == 120.0

    def test_env_unbinds_chain(self, monkeypatch):
        monkeypatch.setenv("AUTOMEDIA_LLM_TOTAL_BUDGET", "0")
        assert _llm_chain_budget(_config(), TASK) is None

    def test_garbage_falls_back_to_default(self, monkeypatch):
        # A typo must not silently unbind the chain.
        monkeypatch.setenv("AUTOMEDIA_LLM_TOTAL_BUDGET", "soon-ish")
        total, _ = _llm_chain_budget(_config(), TASK)
        assert total == 900.0


class TestGuard:
    def test_exhausted_raises_with_layer_info(self):
        total, deadline = 60.0, time.monotonic() - 1.0  # already spent
        with pytest.raises(LLMError, match=r"budget 60s exhausted"):
            _guard_chain_budget((total, deadline), "provider-b", stage="structured_chain")

    def test_not_exhausted_noop(self):
        _guard_chain_budget((60.0, time.monotonic() + 60), "provider-b", stage="x")

    def test_disabled_noop(self):
        _guard_chain_budget(None, "provider-b", stage="x")

    def test_message_names_disabled_provider_and_hint(self):
        with pytest.raises(LLMError) as ei:
            _guard_chain_budget((5.0, time.monotonic() - 0.1), "provider-b", stage="s")
        msg = str(ei.value)
        assert "provider-b" in msg
        assert "AUTOMEDIA_LLM_TOTAL_BUDGET" in msg
        assert "NOT made" in msg


class TestClientCap:
    def test_clamps_to_remaining(self):
        client = MagicMock()
        client.timeout = 600.0  # scalar timeout, e.g. from with_options(timeout=...)
        chain = (100.0, time.monotonic() + 40.0)
        out = _cap_client_to_budget(client, chain)
        assert out is not client
        client.with_options.assert_called_once()
        _, kwargs = client.with_options.call_args
        assert kwargs["max_retries"] == 0
        assert 35.0 <= kwargs["timeout"] <= 40.0

    def test_unknown_bound_left_alone(self):
        # A mock/unknown client must not be replaced with a guessed clamp:
        # the retry layer already trusts it (fallback-chain tests rely on the
        # same client object reaching the attempt function).
        client = MagicMock()
        chain = (100.0, time.monotonic() + 40.0)
        assert _cap_client_to_budget(client, chain) is client

    def test_no_clamp_when_client_fits(self):
        client = MagicMock()
        client.timeout.read = 20.0
        client.timeout.write = 20.0
        chain = (100.0, time.monotonic() + 40.0)
        assert _cap_client_to_budget(client, chain) is client

    def test_disabled_returns_same(self):
        client = MagicMock()
        assert _cap_client_to_budget(client, None) is client


class TestChainEndToEnd:
    """Two providers, first one hangs: the budget must stop the chain
    BEFORE the second provider is attempted (#739 acceptance 1)."""

    def test_budget_stops_chain_before_second_provider(self, monkeypatch):
        import httpx
        import openai

        monkeypatch.setenv("AUTOMEDIA_LLM_TOTAL_BUDGET", "2")
        monkeypatch.delenv("AUTOMEDIA_FAKE_LLM", raising=False)
        calls: list[str] = []

        def fake_build(config, task_type=TASK, provider_spec=None):
            client = MagicMock()
            client.timeout = None
            return client

        def fake_retry(client, model, messages, temperature, max_tokens, **kw):
            calls.append(model)
            time.sleep(3)  # simulate a provider that never answers
            # A provider-unavailable error: eligible for fallback, so the
            # chain WOULD proceed to provider b — the budget must stop it.
            raise openai.APITimeoutError(
                request=httpx.Request("POST", "https://a.test/v1/chat")
            )

        monkeypatch.setattr(llm_client, "_build_client", fake_build)
        monkeypatch.setattr(llm_client, "_llm_chat_completion_with_retry", fake_retry)

        cfg = {
            "llm": {
                TASK: {
                    "provider": "a",
                    "model": "model-a",
                    "api_key": "***",
                    "fallback": [
                        {
                            "provider": "b",
                            "model": "model-b",
                            "base_url": "https://b.test/v1",
                            "api_key": "***",
                        }
                    ],
                }
            }
        }
        started = time.monotonic()
        with pytest.raises(Exception) as ei:
            llm_client.llm_complete("hi", config=cfg)
        elapsed = time.monotonic() - started

        assert calls == ["model-a"], "second provider must NOT be attempted"
        msg = str(ei.value)
        assert "budget" in msg and "'b'" in msg
        # Bounded: one hung attempt + fail-fast, never 2 x 3s + next stack.
        assert elapsed < 8.0
