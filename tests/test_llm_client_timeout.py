"""Wall-clock timeout and structured-fallback behavior (issues #621, #733).

Covers:
- ``_build_client`` consumes ``llm.<task>.timeout`` (and disables SDK retries).
- No configured timeout falls back to a socket-bounded default
  (600s total / 10s connect, SDK retries off) instead of leaving the
  unbounded SDK defaults.
- A ``beta.chat.completions.parse`` timeout degrades to the manual
  ``response_format={"type": "json_object"}`` path after a single attempt
  and marks the provider as lacking beta structured support.
"""

from __future__ import annotations

import logging
from typing import Any
from unittest.mock import MagicMock

import pytest
from pydantic import BaseModel

from automedia.core import llm_client as _llm_client_module
from automedia.core.llm_client import _build_client, _structured_completion_with_fallback

openai = pytest.importorskip("openai")
httpx = pytest.importorskip("httpx")


class _Demo(BaseModel):
    value: str


@pytest.fixture(autouse=True)
def _reset_beta_cache() -> None:
    """Keep the module-level provider cache isolated between tests."""
    _llm_client_module._provider_no_beta_api = {}


def _config(**overrides: Any) -> dict[str, Any]:
    spec: dict[str, Any] = {
        "provider": "test-provider",
        "model": "test-model",
        "api_key": "sk-test",
        "base_url": "https://api.test.com/v1",
    }
    spec.update(overrides)
    return {"llm": {"text_generation": spec}}


def _fallback_response() -> MagicMock:
    response = MagicMock()
    response.choices = [MagicMock()]
    response.choices[0].message.content = '{"value": "ok"}'
    response.usage = None
    return response


def test_beta_timeout_degrades_after_one_attempt(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A beta parse timeout is not retried; it degrades immediately."""
    timeout_error = openai.APITimeoutError(request=httpx.Request("POST", "https://api.test.com/v1"))

    client = MagicMock()
    client.beta.chat.completions.parse.side_effect = timeout_error
    client.chat.completions.create.return_value = _fallback_response()

    monkeypatch.setattr(_llm_client_module, "_build_client", lambda *a, **k: client)

    with caplog.at_level(logging.WARNING):
        result = _structured_completion_with_fallback(
            "hello",
            response_format=_Demo,
            config=_config(),
        )

    assert result == _Demo(value="ok")
    # Exactly one beta attempt — no retry storm on a hung provider.
    assert client.beta.chat.completions.parse.call_count == 1
    # The manual json_object fallback took over.
    assert client.chat.completions.create.call_count == 1
    assert _llm_client_module._provider_no_beta_api["test-provider"] is True

    warnings = " ".join(record.getMessage() for record in caplog.records)
    assert "provider=test-provider" in warnings
    assert "model=test-model" in warnings
    assert "elapsed_s=" in warnings


def test_build_client_applies_configured_timeout() -> None:
    """A configured timeout is passed through and SDK retries are disabled."""
    client = _build_client(_config(timeout=7.5))
    try:
        assert client.timeout.read == 7.5
        assert client.timeout.connect == 7.5  # min(_DEFAULT_CONNECT_TIMEOUT_S, 7.5)
        assert client.max_retries == 0
    finally:
        client.close()


def test_build_client_fallback_spec_inherits_timeout() -> None:
    """A fallback provider spec must not drop ``llm.<task>.timeout`` (#733).

    The fallback chain passes a spec that carries only provider/model/base_url/
    api_key.  Replacing the task block with it made every fallback attempt fall
    back to the 600s default, so ``AUTOMEDIA_LLM_TIMEOUT`` had no effect on the
    path that actually hung.
    """
    spec: dict[str, Any] = {
        "provider": "openai",
        "model": "fallback-model",
        "base_url": "https://fallback.test/v1",
        "api_key": "sk-fallback",
    }
    client = _build_client(_config(timeout=42), provider_spec=spec)
    try:
        assert "fallback.test" in str(client.base_url)
        # The primary provider's key must not leak into a different provider.
        assert client.api_key == "sk-fallback"
        assert client.timeout.read == 42
        assert client.timeout.connect == 10
        assert client.max_retries == 0
    finally:
        client.close()


def test_build_client_without_timeout_uses_socket_bounded_default() -> None:
    """Missing timeout no longer leaves the unbounded SDK defaults (#733).

    The default keeps the SDK's historical 600s total so long reasoning
    calls survive, but bounds connect at 10s and disables the SDK's
    transparent retries — the tenacity layer owns retrying with a jittered,
    attempt- and wall-clock-capped loop.
    """
    client = _build_client(_config())
    try:
        assert client.max_retries == 0
        assert client.timeout.read == 600
        assert client.timeout.connect == 10
    finally:
        client.close()


def test_build_client_configured_timeout_bounds_connect() -> None:
    """A configured timeout also gets the tight connect bound (#733).

    ``httpx.Timeout(value, connect=min(10, value))`` — a configured 30s
    keeps connect at 10s instead of inheriting the total as its connect
    bound.
    """
    client = _build_client(_config(timeout=30))
    try:
        assert client.timeout.read == 30
        assert client.timeout.connect == 10
        assert client.max_retries == 0
    finally:
        client.close()


def test_build_client_uses_the_sdk_timeout_class() -> None:
    """The timeout must be the class the installed SDK validates (#744).

    openai 3.61 talks ``httpx2`` internally and rejects an ``httpx.Timeout``
    outright (``TypeError: Invalid timeout ... got <class 'httpx.Timeout'>``),
    which turned every client construction — and therefore the whole doctor
    probe chain — red on CI.  Building it from ``openai.Timeout`` keeps 2.x
    (``httpx.Timeout``) and 3.x (``httpx2.Timeout``) both working.
    """
    client = _build_client(_config(timeout=30))
    try:
        assert type(client.timeout) is openai.Timeout
    finally:
        client.close()
