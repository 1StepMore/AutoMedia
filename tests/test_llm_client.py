"""Comprehensive unit tests for automedia.core.llm_client.

Covers:
- LLMError exception class
- _get_retryable_errors() and _RETRYABLE_ERRORS module constant
- _build_client() factory with credential resolution
- _llm_chat_completion_with_retry() retry logic
- _llm_structured_completion_with_retry() retry logic
- llm_complete() public API
- llm_complete_structured() public API

All tests are offline — no real OpenAI API calls are made.
"""

from __future__ import annotations

import os
import sys
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path
from typing import Any
from unittest.mock import ANY, MagicMock, PropertyMock, patch

import pytest
from pydantic import BaseModel, ValidationError

from automedia.core.llm_client import (
    LLMError,
    _build_client,
    _get_retryable_errors,
    _llm_chat_completion_with_retry,
    _llm_structured_completion_with_retry,
    get_last_completion_provenance,
    llm_complete,
    llm_complete_structured,
    llm_complete_structured_safe,
)

# ---------------------------------------------------------------------------
# Auto-clean AUTOMEDIA_* env vars for test isolation
# ---------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def _clear_automedia_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Remove AUTOMEDIA_* env vars so tests are isolated."""
    from automedia.core import llm_client as _llm_client_module

    for key in [k for k in os.environ if k.startswith("AUTOMEDIA_")]:
        monkeypatch.delenv(key, raising=False)
    _llm_client_module._provider_no_beta_api = {}
    monkeypatch.setenv("AUTOMEDIA_LLM_ENGINE", "llm")


# ---------------------------------------------------------------------------
# Shared fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def mock_client() -> MagicMock:
    """A mock OpenAI client with a chat.completions.create method."""
    client = MagicMock()
    client.chat.completions.create = MagicMock()
    return client


@pytest.fixture()
def mock_parsed_client() -> MagicMock:
    """A mock OpenAI client with beta.chat.completions.parse method."""
    client = MagicMock()
    client.beta.chat.completions.parse = MagicMock()
    return client


@pytest.fixture()
def mock_response() -> MagicMock:
    """A mock chat completion response with choices[0].message.content."""
    response = MagicMock()
    response.choices = [MagicMock()]
    response.choices[0].message.content = "Hello from LLM"
    return response


@pytest.fixture()
def mock_parsed_response() -> MagicMock:
    """A mock structured completion response with choices[0].message.parsed."""
    response = MagicMock()
    response.choices = [MagicMock()]
    response.choices[0].message.parsed = {"key": "value"}
    return response


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


class _RetryableTestError(Exception):
    """Custom exception patched into _RETRYABLE_ERRORS for retry testing."""


def _make_mock_response() -> MagicMock:
    """Create a mock OpenAI chat completion response."""
    response = MagicMock()
    response.choices = [MagicMock()]
    response.choices[0].message.content = "mock content"
    return response


def _make_llm_config(
    model: str = "test-model",
    api_key: str = "sk-test",
    base_url: str = "https://api.test.com/v1",
    temperature: float | None = None,
    max_tokens: int | None = None,
) -> dict[str, Any]:
    """Build a minimal config dict for llm tests.

    Only includes temperature/max_tokens when explicitly provided, matching
    real config behavior where these keys may be absent.
    """
    cfg: dict[str, Any] = {
        "llm": {
            "text_generation": {
                "provider": "test-provider",
                "model": model,
                "api_key": api_key,
                "base_url": base_url,
            }
        }
    }
    if temperature is not None:
        cfg["llm"]["text_generation"]["temperature"] = temperature
    if max_tokens is not None:
        cfg["llm"]["text_generation"]["max_tokens"] = max_tokens
    return cfg


@contextmanager
def _patch_openai_module() -> Generator[MagicMock, None, None]:
    """Context manager that injects a mock openai module into sys.modules.

    Since ``_build_client`` does ``from openai import OpenAI`` internally,
    we need the module in sys.modules.  Yields the mock OpenAI class so
    callers can assert on constructor calls.
    """
    mock_openai_module = MagicMock()
    with patch.dict(sys.modules, {"openai": mock_openai_module}):
        yield mock_openai_module.OpenAI


# =========================================================================
# 1. TestLLMError - Exception class basics
# =========================================================================


class TestLLMError:
    """LLMError is a plain Exception subclass used for LLM-related failures."""

    def test_is_exception_subclass(self) -> None:
        """LLMError inherits from Exception."""
        assert issubclass(LLMError, Exception)

    def test_raises_with_message(self) -> None:
        """LLMError can be raised and carries the message."""
        with pytest.raises(LLMError, match="something went wrong"):
            raise LLMError("something went wrong")


# =========================================================================
# 2. TestGetRetryableErrors - _get_retryable_errors() function
# =========================================================================


class TestGetRetryableErrors:
    """_get_retryable_errors() returns the correct OpenAI error types."""

    def test_returns_tuple(self) -> None:
        """_get_retryable_errors() returns a tuple."""
        result = _get_retryable_errors()
        assert isinstance(result, tuple)

    def test_returns_openai_errors_when_installed(self) -> None:
        """When openai is importable, returns the three retryable error types."""
        try:
            import openai  # noqa: F401
        except ImportError:
            pytest.skip("openai not installed")
        result = _get_retryable_errors()
        assert len(result) == 3
        import openai as _openai

        assert _openai.RateLimitError in result
        assert _openai.APITimeoutError in result
        assert _openai.APIConnectionError in result

    def test_returns_empty_tuple_when_openai_missing(self) -> None:
        """When openai cannot be imported, _get_retryable_errors() returns ()."""
        import automedia.core.llm_client as mod

        with patch.dict(sys.modules, {"openai": None}):
            result = mod._get_retryable_errors()
        assert result == ()

    def test_module_constant_is_tuple(self) -> None:
        """The module-level _RETRYABLE_ERRORS is a tuple (computed at import)."""
        import automedia.core.llm_client as mod

        assert isinstance(mod._RETRYABLE_ERRORS, tuple)


# =========================================================================
# 3. TestBuildClient - _build_client() factory
# =========================================================================


class TestBuildClient:
    """_build_client() constructs an OpenAI client from config."""

    def test_constructs_with_api_key_and_base_url(self) -> None:
        """Passes api_key and base_url to OpenAI constructor."""
        config = _make_llm_config()
        with _patch_openai_module() as mock_openai:
            _build_client(config)
            mock_openai.assert_called_once_with(
                api_key="sk-test",
                base_url="https://api.test.com/v1",
                # _build_client always sets socket-level bounds (#733); exact
                # values are pinned in test_llm_client_timeout.py.
                timeout=ANY,
                max_retries=0,
            )

    def test_uses_task_type_config(self) -> None:
        """Reads config from llm.<task_type> when task_type is non-default."""
        config: dict[str, Any] = {
            "llm": {
                "vision": {
                    "provider": "vision-provider",
                    "model": "vision-model",
                    "api_key": "sk-vision",
                    "base_url": "https://vision.api.com/v1",
                }
            }
        }
        with _patch_openai_module() as mock_openai:
            _build_client(config, task_type="vision")
            mock_openai.assert_called_once_with(
                api_key="sk-vision",
                base_url="https://vision.api.com/v1",
                timeout=ANY,
                max_retries=0,
            )

    def test_omits_empty_base_url(self) -> None:
        """When base_url is empty, omits it from OpenAI() call."""
        config: dict[str, Any] = {
            "llm": {
                "text_generation": {
                    "provider": "test",
                    "model": "test-model",
                    "api_key": "sk-test",
                    "base_url": "",
                }
            }
        }
        with _patch_openai_module() as mock_openai:
            _build_client(config)
            expected = {"api_key": "sk-test"}
            mock_openai.assert_called_once_with(**expected, timeout=ANY, max_retries=0)

    def test_raises_llm_error_on_missing_key(self) -> None:
        """Raises LLMError when no API key can be resolved."""
        config: dict[str, Any] = {
            "llm": {
                "text_generation": {
                    "provider": "unknown",
                    "model": "test-model",
                    "base_url": "https://example.com",
                }
            }
        }
        with _patch_openai_module(), pytest.raises(LLMError, match="No API key"):
            _build_client(config)

    def test_resolves_key_via_credential_loader(self) -> None:
        """When api_key is empty, falls through to resolve_api_key()."""
        config: dict[str, Any] = {
            "llm": {
                "text_generation": {
                    "provider": "test-provider",
                    "model": "test-model",
                    "base_url": "https://api.test.com/v1",
                }
            }
        }
        with (
            _patch_openai_module() as mock_openai,
            patch(
                "automedia.core.llm_client.resolve_api_key",
                return_value="sk-resolved",
            ) as mock_resolve,
        ):
            _build_client(config)
            mock_resolve.assert_called_once_with("test-provider")
            mock_openai.assert_called_once_with(
                **{"api_key": mock_resolve.return_value},
                base_url="https://api.test.com/v1",
                timeout=ANY,
                max_retries=0,
            )

    def test_inline_key_overrides_env(self) -> None:
        """An inline api_key in config takes precedence over resolve_api_key()."""
        config = _make_llm_config(api_key="sk-inline")
        with (
            _patch_openai_module() as mock_openai,
            patch(
                "automedia.core.llm_client.resolve_api_key",
                return_value="sk-from-env",
            ) as mock_resolve,
        ):
            _build_client(config)
            mock_resolve.assert_not_called()
            mock_openai.assert_called_once_with(
                **{"api_key": config["llm"]["text_generation"]["api_key"]},
                base_url="https://api.test.com/v1",
                timeout=ANY,
                max_retries=0,
            )

    def test_raises_import_error_when_openai_missing(self) -> None:
        """Raises ImportError when openai package is not installed."""
        config = _make_llm_config()
        with (
            patch.dict(sys.modules, {"openai": None}),
            pytest.raises(ImportError, match=r"openai.*extra"),
        ):
            _build_client(config)

    def test_omits_base_url_when_absent_from_config(self) -> None:
        """When base_url key is absent from config, omits it."""
        config: dict[str, Any] = {
            "llm": {
                "text_generation": {
                    "provider": "test",
                    "model": "test-model",
                    "api_key": "sk-test",
                }
            }
        }
        with _patch_openai_module() as mock_openai:
            _build_client(config)
            mock_openai.assert_called_once_with(api_key="sk-test", timeout=ANY, max_retries=0)

    def test_passes_slot_headers_as_default_headers(self) -> None:
        """A: ``llm.<task>.headers`` becomes ``default_headers``."""
        config: dict[str, Any] = {
            "llm": {
                "vision": {
                    "provider": "vision-provider",
                    "model": "vision-model",
                    "api_key": "sk-vision",
                    "base_url": "https://vision.api.com/v1",
                    "headers": {"x-session-id": "sess-1"},
                }
            }
        }
        with _patch_openai_module() as mock_openai:
            _build_client(config, task_type="vision")
            mock_openai.assert_called_once_with(
                **{"api_key": config["llm"]["vision"]["api_key"]},
                base_url="https://vision.api.com/v1",
                default_headers={"x-session-id": "sess-1"},
                timeout=ANY,
                max_retries=0,
            )

    def test_omits_default_headers_when_slot_headers_absent(self) -> None:
        """A: no headers key ⇒ the constructor call is unchanged."""
        config: dict[str, Any] = {
            "llm": {
                "vision": {
                    "provider": "vision-provider",
                    "model": "vision-model",
                    "api_key": "sk-vision",
                }
            }
        }
        with _patch_openai_module() as mock_openai:
            _build_client(config, task_type="vision")
            mock_openai.assert_called_once_with(
                **{"api_key": config["llm"]["vision"]["api_key"]},
                timeout=ANY,
                max_retries=0,
            )

    def test_omits_default_headers_when_slot_headers_empty(self) -> None:
        """A: an empty headers mapping is treated as absent."""
        config: dict[str, Any] = {
            "llm": {
                "vision": {
                    "provider": "vision-provider",
                    "model": "vision-model",
                    "api_key": "sk-vision",
                    "headers": {},
                }
            }
        }
        with _patch_openai_module() as mock_openai:
            _build_client(config, task_type="vision")
            mock_openai.assert_called_once_with(
                **{"api_key": config["llm"]["vision"]["api_key"]},
                timeout=ANY,
                max_retries=0,
            )


# =========================================================================
# 4. TestLlmComplete - llm_complete() public API
# =========================================================================


class TestLlmComplete:
    """llm_complete() sends chat completion requests and returns text."""

    @patch("automedia.core.llm_client._llm_chat_completion_with_retry")
    @patch("automedia.core.llm_client._build_client")
    def test_returns_response_content(
        self,
        mock_build: MagicMock,
        mock_retry: MagicMock,
        mock_response: MagicMock,
    ) -> None:
        """Returns the content string from the LLM response."""
        mock_build.return_value = MagicMock()
        mock_retry.return_value = mock_response
        config = _make_llm_config()
        result = llm_complete("Hello", config=config)
        assert result == "Hello from LLM"

    @patch("automedia.core.llm_client._llm_chat_completion_with_retry")
    @patch("automedia.core.llm_client._build_client")
    def test_sends_user_message(
        self,
        mock_build: MagicMock,
        mock_retry: MagicMock,
        mock_response: MagicMock,
    ) -> None:
        """Passes the prompt as a user message."""
        mock_build.return_value = MagicMock()
        mock_retry.return_value = mock_response
        config = _make_llm_config()
        llm_complete("What is AI?", config=config)
        messages = mock_retry.call_args[1]["messages"]
        user_msgs = [m for m in messages if m["role"] == "user"]
        assert len(user_msgs) == 1
        assert user_msgs[0]["content"] == "What is AI?"

    @patch("automedia.core.llm_client._llm_chat_completion_with_retry")
    @patch("automedia.core.llm_client._build_client")
    def test_sends_system_prompt(
        self,
        mock_build: MagicMock,
        mock_retry: MagicMock,
        mock_response: MagicMock,
    ) -> None:
        """When system_prompt is given, prepends it as a system message."""
        mock_build.return_value = MagicMock()
        mock_retry.return_value = mock_response
        config = _make_llm_config()
        llm_complete("Hello", config=config, system_prompt="You are helpful.")
        messages = mock_retry.call_args[1]["messages"]
        assert messages[0] == {"role": "system", "content": "You are helpful."}
        assert messages[1] == {"role": "user", "content": "Hello"}

    @patch("automedia.core.llm_client._llm_chat_completion_with_retry")
    @patch("automedia.core.llm_client._build_client")
    def test_uses_model_from_config(
        self,
        mock_build: MagicMock,
        mock_retry: MagicMock,
        mock_response: MagicMock,
    ) -> None:
        """Uses the model from config when no model override is given."""
        mock_build.return_value = MagicMock()
        mock_retry.return_value = mock_response
        config = _make_llm_config(model="gpt-4o")
        llm_complete("Hello", config=config)
        assert mock_retry.call_args[1]["model"] == "gpt-4o"

    @patch("automedia.core.llm_client._llm_chat_completion_with_retry")
    @patch("automedia.core.llm_client._build_client")
    def test_model_override_takes_precedence(
        self,
        mock_build: MagicMock,
        mock_retry: MagicMock,
        mock_response: MagicMock,
    ) -> None:
        """Explicit model= parameter overrides config model."""
        mock_build.return_value = MagicMock()
        mock_retry.return_value = mock_response
        config = _make_llm_config(model="gpt-4o")
        llm_complete("Hello", config=config, model="gpt-4o-mini")
        assert mock_retry.call_args[1]["model"] == "gpt-4o-mini"

    @patch("automedia.core.llm_client._llm_chat_completion_with_retry")
    @patch("automedia.core.llm_client._build_client")
    def test_temperature_and_max_tokens_from_config(
        self,
        mock_build: MagicMock,
        mock_retry: MagicMock,
        mock_response: MagicMock,
    ) -> None:
        """Uses temperature and max_tokens from config."""
        mock_build.return_value = MagicMock()
        mock_retry.return_value = mock_response
        config = _make_llm_config(temperature=0.5, max_tokens=1024)
        llm_complete("Hello", config=config)
        assert mock_retry.call_args[1]["temperature"] == 0.5
        assert mock_retry.call_args[1]["max_tokens"] == 1024

    @patch("automedia.core.llm_client._llm_chat_completion_with_retry")
    @patch("automedia.core.llm_client._build_client")
    def test_raises_llm_error_on_no_model(
        self,
        mock_build: MagicMock,
        mock_retry: MagicMock,
    ) -> None:
        """Raises LLMError when no model is configured or passed."""
        mock_build.return_value = MagicMock()
        config = _make_llm_config(model="")
        with pytest.raises(LLMError, match="No model configured"):
            llm_complete("Hello", config=config)

    @patch("automedia.core.llm_client._llm_chat_completion_with_retry")
    @patch("automedia.core.llm_client._build_client")
    def test_raises_llm_error_on_provider_error(
        self,
        mock_build: MagicMock,
        mock_retry: MagicMock,
    ) -> None:
        """Wraps provider exceptions in LLMError."""
        mock_build.return_value = MagicMock()
        mock_retry.side_effect = RuntimeError("API down")
        config = _make_llm_config()
        with pytest.raises(LLMError, match=r"LLM completion failed.*API down"):
            llm_complete("Hello", config=config)

    @patch("automedia.core.llm_client._build_client")
    @patch("automedia.core.llm_client._llm_chat_completion_with_retry")
    def test_lazy_loads_config_when_none(
        self,
        mock_retry: MagicMock,
        mock_build: MagicMock,
        mock_response: MagicMock,
    ) -> None:
        """When config=None, lazy-loads via load_config()."""
        mock_retry.return_value = mock_response
        mock_build.return_value = MagicMock()
        loaded_config = _make_llm_config()
        with patch(
            "automedia.core.config_loader.load_config",
            return_value=loaded_config,
        ) as mock_load:
            result = llm_complete("Hello", config=None)
            mock_load.assert_called_once()
            assert result == "Hello from LLM"

    @patch("automedia.core.llm_client._llm_chat_completion_with_retry")
    @patch("automedia.core.llm_client._build_client")
    def test_default_temperature_is_07(
        self,
        mock_build: MagicMock,
        mock_retry: MagicMock,
        mock_response: MagicMock,
    ) -> None:
        """Default temperature is 0.7 when not in config or params."""
        mock_build.return_value = MagicMock()
        mock_retry.return_value = mock_response
        # Config without temperature key triggers the default
        config = _make_llm_config()
        llm_complete("Hello", config=config)
        assert mock_retry.call_args[1]["temperature"] == 0.7

    @patch("automedia.core.llm_client._llm_chat_completion_with_retry")
    @patch("automedia.core.llm_client._build_client")
    def test_default_max_tokens_is_2048(
        self,
        mock_build: MagicMock,
        mock_retry: MagicMock,
        mock_response: MagicMock,
    ) -> None:
        """Default max_tokens is 2048 when not in config or params."""
        mock_build.return_value = MagicMock()
        mock_retry.return_value = mock_response
        # Config without max_tokens key triggers the default
        config = _make_llm_config()
        llm_complete("Hello", config=config)
        assert mock_retry.call_args[1]["max_tokens"] == 2048

    @patch("automedia.core.llm_client._llm_chat_completion_with_retry")
    @patch("automedia.core.llm_client._build_client")
    def test_handles_empty_response_content(
        self,
        mock_build: MagicMock,
        mock_retry: MagicMock,
    ) -> None:
        """Returns empty string when response content is None."""
        mock_build.return_value = MagicMock()
        response = MagicMock()
        response.choices = [MagicMock()]
        response.choices[0].message.content = None
        mock_retry.return_value = response
        config = _make_llm_config()
        result = llm_complete("Hello", config=config)
        assert result == ""

    @patch("automedia.core.llm_client._llm_chat_completion_with_retry")
    @patch("automedia.core.llm_client._build_client")
    def test_no_system_prompt_when_none(
        self,
        mock_build: MagicMock,
        mock_retry: MagicMock,
        mock_response: MagicMock,
    ) -> None:
        """When system_prompt is None, only the user message is sent."""
        mock_build.return_value = MagicMock()
        mock_retry.return_value = mock_response
        config = _make_llm_config()
        llm_complete("Hello", config=config, system_prompt=None)
        messages = mock_retry.call_args[1]["messages"]
        assert len(messages) == 1
        assert messages[0]["role"] == "user"


# =========================================================================
# 4b. Empty-content escalation + provenance (#612)
# =========================================================================


def _completion(content: str, finish_reason: str) -> MagicMock:
    """Build a minimal chat-completion mock with an explicit finish_reason."""
    response = MagicMock()
    choice = MagicMock()
    choice.message.content = content
    choice.finish_reason = finish_reason
    response.choices = [choice]
    return response


class TestEmptyContentEscalation:
    """Reasoning-model empty completions escalate exactly once (#612)."""

    @patch("automedia.core.llm_client._llm_chat_completion_with_retry")
    @patch("automedia.core.llm_client._build_client")
    def test_length_truncation_escalates_budget_once(
        self, mock_build: MagicMock, mock_retry: MagicMock
    ) -> None:
        mock_build.return_value = MagicMock()
        mock_retry.side_effect = [
            _completion("", "length"),
            _completion("写好的文章正文", "stop"),
        ]
        config = _make_llm_config(max_tokens=2048)

        result = llm_complete("写一篇封面文章", config=config)

        assert result == "写好的文章正文"
        assert mock_retry.call_count == 2
        assert mock_retry.call_args_list[0][1]["max_tokens"] == 2048
        assert mock_retry.call_args_list[1][1]["max_tokens"] == 4096
        provenance = get_last_completion_provenance()
        assert provenance["finish_reason"] == "stop"
        assert provenance["attempt"] == 2
        assert provenance["truncated"] is False
        assert provenance["max_tokens"] == 4096

    @patch("automedia.core.llm_client._llm_chat_completion_with_retry")
    @patch("automedia.core.llm_client._build_client")
    def test_non_truncated_empty_keeps_budget_and_is_attributable(
        self, mock_build: MagicMock, mock_retry: MagicMock
    ) -> None:
        mock_build.return_value = MagicMock()
        mock_retry.return_value = _completion("", "stop")
        config = _make_llm_config(max_tokens=2048)

        result = llm_complete("写一篇封面文章", config=config)

        # The historical empty-string contract is preserved; attribution is
        # carried by provenance instead of changing the return type.
        assert result == ""
        assert mock_retry.call_count == 1
        assert mock_retry.call_args[1]["max_tokens"] == 2048
        provenance = get_last_completion_provenance()
        assert provenance["finish_reason"] == "stop"
        assert provenance["attempt"] == 1
        assert provenance["truncated"] is False
        assert provenance["max_tokens"] == 2048

    @patch("automedia.core.llm_client._llm_chat_completion_with_retry")
    @patch("automedia.core.llm_client._build_client")
    def test_escalation_cap_does_not_retry_at_the_cap(
        self, mock_build: MagicMock, mock_retry: MagicMock
    ) -> None:
        mock_build.return_value = MagicMock()
        mock_retry.return_value = _completion("", "length")
        config = _make_llm_config(max_tokens=16000)

        result = llm_complete("写一篇封面文章", config=config)

        assert result == ""
        assert mock_retry.call_count == 1
        provenance = get_last_completion_provenance()
        assert provenance["truncated"] is True
        assert provenance["attempt"] == 1
        assert provenance["max_tokens"] == 16000


# =========================================================================
# 5. TestLlmCompleteStructured - llm_complete_structured() public API
# =========================================================================


class TestLlmCompleteStructured:
    """llm_complete_structured() sends structured requests and returns parsed data."""

    @patch("automedia.core.llm_client._llm_structured_completion_with_retry")
    @patch("automedia.core.llm_client._build_client")
    def test_returns_parsed_response(
        self,
        mock_build: MagicMock,
        mock_retry: MagicMock,
        mock_parsed_response: MagicMock,
    ) -> None:
        """Returns the parsed object from the structured LLM response."""
        mock_build.return_value = MagicMock()
        mock_retry.return_value = mock_parsed_response
        config = _make_llm_config()
        result = llm_complete_structured("Hello", response_format=dict, config=config)
        assert result == {"key": "value"}

    @patch("automedia.core.llm_client._llm_structured_completion_with_retry")
    @patch("automedia.core.llm_client._build_client")
    def test_default_max_tokens_is_4096(
        self,
        mock_build: MagicMock,
        mock_retry: MagicMock,
        mock_parsed_response: MagicMock,
    ) -> None:
        """Default max_tokens is 4096 for structured output."""
        mock_build.return_value = MagicMock()
        mock_retry.return_value = mock_parsed_response
        # Config without max_tokens key triggers the structured default
        config = _make_llm_config()
        llm_complete_structured("Hello", response_format=dict, config=config)
        assert mock_retry.call_args[1]["max_tokens"] == 4096

    @patch("automedia.core.llm_client._llm_structured_completion_with_retry")
    @patch("automedia.core.llm_client._build_client")
    def test_passes_response_format(
        self,
        mock_build: MagicMock,
        mock_retry: MagicMock,
        mock_parsed_response: MagicMock,
    ) -> None:
        """Passes the response_format to the retry wrapper."""
        mock_build.return_value = MagicMock()
        mock_retry.return_value = mock_parsed_response
        config = _make_llm_config()
        llm_complete_structured("Hello", response_format=dict, config=config)
        assert mock_retry.call_args[1]["response_format"] is dict

    @patch("automedia.core.llm_client._llm_structured_completion_with_retry")
    @patch("automedia.core.llm_client._build_client")
    def test_raises_llm_error_on_provider_error(
        self,
        mock_build: MagicMock,
        mock_retry: MagicMock,
    ) -> None:
        """Wraps provider exceptions in LLMError for structured calls."""
        mock_build.return_value = MagicMock()
        mock_retry.side_effect = RuntimeError("Structured API error")
        config = _make_llm_config()
        with pytest.raises(LLMError, match="LLM structured completion failed"):
            llm_complete_structured("Hello", response_format=dict, config=config)

    @patch("automedia.core.llm_client._llm_structured_completion_with_retry")
    @patch("automedia.core.llm_client._build_client")
    def test_raises_llm_error_on_no_model(
        self,
        mock_build: MagicMock,
        mock_retry: MagicMock,
    ) -> None:
        """Raises LLMError when no model is configured for structured output."""
        mock_build.return_value = MagicMock()
        config = _make_llm_config(model="")
        with pytest.raises(LLMError, match="No model configured"):
            llm_complete_structured("Hello", response_format=dict, config=config)

    @patch("automedia.core.llm_client._build_client")
    @patch("automedia.core.llm_client._llm_structured_completion_with_retry")
    def test_lazy_loads_config_when_none(
        self,
        mock_retry: MagicMock,
        mock_build: MagicMock,
        mock_parsed_response: MagicMock,
    ) -> None:
        """When config=None, lazy-loads via load_config() for structured calls."""
        mock_retry.return_value = mock_parsed_response
        mock_build.return_value = MagicMock()
        loaded_config = _make_llm_config()
        with patch(
            "automedia.core.config_loader.load_config",
            return_value=loaded_config,
        ) as mock_load:
            result = llm_complete_structured("Hello", response_format=dict, config=None)
            mock_load.assert_called_once()
            assert result == {"key": "value"}


# =========================================================================
# 6. TestRetryWrappers - Tenacity retry behavior
# =========================================================================


class TestRetryWrappers:
    """Both retry wrappers retry on transient OpenAI errors with exponential backoff."""

    def test_retries_on_rate_limit_error(self, mock_client: MagicMock) -> None:
        """Retries when a retryable error (simulating RateLimitError) is raised."""
        response = _make_mock_response()
        mock_client.chat.completions.create.side_effect = [
            _RetryableTestError("rate limited"),
            response,
        ]
        with patch("automedia.core.llm_client._RETRYABLE_ERRORS", (_RetryableTestError,)):
            result = _llm_chat_completion_with_retry(mock_client, "model", [], 0.7, 100)
        assert result == response
        assert mock_client.chat.completions.create.call_count == 2

    def test_retries_on_timeout_error(self, mock_client: MagicMock) -> None:
        """Retries when a timeout error is raised."""
        response = _make_mock_response()
        mock_client.chat.completions.create.side_effect = [
            _RetryableTestError("timeout"),
            response,
        ]
        with patch("automedia.core.llm_client._RETRYABLE_ERRORS", (_RetryableTestError,)):
            result = _llm_chat_completion_with_retry(mock_client, "model", [], 0.7, 100)
        assert result == response

    def test_retries_on_connection_error(self, mock_client: MagicMock) -> None:
        """Retries when a connection error is raised."""
        response = _make_mock_response()
        mock_client.chat.completions.create.side_effect = [
            _RetryableTestError("connection failed"),
            response,
        ]
        with patch("automedia.core.llm_client._RETRYABLE_ERRORS", (_RetryableTestError,)):
            result = _llm_chat_completion_with_retry(mock_client, "model", [], 0.7, 100)
        assert result == response

    def test_does_not_retry_on_non_retryable_error(self, mock_client: MagicMock) -> None:
        """Non-retryable errors propagate immediately without retry."""
        mock_client.chat.completions.create.side_effect = ValueError("bad request")
        with (
            patch("automedia.core.llm_client._RETRYABLE_ERRORS", (_RetryableTestError,)),
            pytest.raises(ValueError, match="bad request"),
        ):
            _llm_chat_completion_with_retry(mock_client, "model", [], 0.7, 100)
        assert mock_client.chat.completions.create.call_count == 1

    def test_succeeds_on_second_attempt(self, mock_client: MagicMock) -> None:
        """Succeeds when the second attempt returns a valid response."""
        response = _make_mock_response()
        mock_client.chat.completions.create.side_effect = [
            _RetryableTestError("transient"),
            response,
        ]
        with patch("automedia.core.llm_client._RETRYABLE_ERRORS", (_RetryableTestError,)):
            result = _llm_chat_completion_with_retry(mock_client, "model", [], 0.7, 100)
        assert result == response
        assert mock_client.chat.completions.create.call_count == 2

    def test_retries_exactly_three_times(self, mock_client: MagicMock) -> None:
        """After 3 failed retryable attempts, re-raises the exception."""
        mock_client.chat.completions.create.side_effect = _RetryableTestError("always fail")
        with (
            patch("automedia.core.llm_client._RETRYABLE_ERRORS", (_RetryableTestError,)),
            pytest.raises(_RetryableTestError, match="always fail"),
        ):
            _llm_chat_completion_with_retry(mock_client, "model", [], 0.7, 100)
        assert mock_client.chat.completions.create.call_count == 3

    def test_structured_retry_retries_on_transient_error(
        self, mock_parsed_client: MagicMock
    ) -> None:
        """The structured retry wrapper also retries on transient errors."""
        response = MagicMock()
        response.choices = [MagicMock()]
        response.choices[0].message.parsed = {"result": "ok"}
        mock_parsed_client.beta.chat.completions.parse.side_effect = [
            _RetryableTestError("transient"),
            response,
        ]
        with patch("automedia.core.llm_client._RETRYABLE_ERRORS", (_RetryableTestError,)):
            result = _llm_structured_completion_with_retry(
                mock_parsed_client, "model", [], dict, 0.7, 100
            )
        assert result == response
        assert mock_parsed_client.beta.chat.completions.parse.call_count == 2

    def test_no_retry_when_retryable_errors_empty(self, mock_client: MagicMock) -> None:
        """When _RETRYABLE_ERRORS is empty, no retries occur even for matching errors."""
        mock_client.chat.completions.create.side_effect = _RetryableTestError("no retry")
        with (
            patch("automedia.core.llm_client._RETRYABLE_ERRORS", ()),
            pytest.raises(_RetryableTestError, match="no retry"),
        ):
            _llm_chat_completion_with_retry(mock_client, "model", [], 0.7, 100)
        assert mock_client.chat.completions.create.call_count == 1


# =========================================================================
# 7. TestCredentialResolutionIntegration - Credential resolution paths
# =========================================================================


class TestCredentialResolutionIntegration:
    """_build_client credential resolution with environment variables."""

    def test_env_var_resolved_as_api_key(
        self,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """When no inline api_key, resolves from AUTOMEDIA_<PROVIDER> env var."""
        monkeypatch.setenv("AUTOMEDIA_TESTPROVIDER", "sk-from-env")
        config: dict[str, Any] = {
            "llm": {
                "text_generation": {
                    "provider": "testprovider",
                    "model": "test-model",
                    "base_url": "https://api.test.com/v1",
                }
            }
        }
        with _patch_openai_module() as mock_openai:
            _build_client(config)
            mock_openai.assert_called_once_with(
                **{"api_key": os.environ["AUTOMEDIA_TESTPROVIDER"]},
                base_url="https://api.test.com/v1",
                timeout=ANY,
                max_retries=0,
            )

    def test_inline_key_takes_priority_over_env(
        self,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Inline api_key in config takes priority over environment variable."""
        monkeypatch.setenv("AUTOMEDIA_TESTPROVIDER", "sk-from-env")
        config: dict[str, Any] = {
            "llm": {
                "text_generation": {
                    "provider": "testprovider",
                    "model": "test-model",
                    "api_key": "sk-inline",
                    "base_url": "https://api.test.com/v1",
                }
            }
        }
        with _patch_openai_module() as mock_openai:
            _build_client(config)
            mock_openai.assert_called_once_with(
                **{"api_key": config["llm"]["text_generation"]["api_key"]},
                base_url="https://api.test.com/v1",
                timeout=ANY,
                max_retries=0,
            )


# =========================================================================
# 8. TestConfigFallback - Lazy config loading
# =========================================================================


class TestConfigFallback:
    """llm_complete and llm_complete_structured lazy-load config when None."""

    @patch("automedia.core.llm_client._build_client")
    @patch("automedia.core.llm_client._llm_chat_completion_with_retry")
    def test_lazy_loads_config_for_llm_complete(
        self,
        mock_retry: MagicMock,
        mock_build: MagicMock,
    ) -> None:
        """llm_complete with config=None imports and calls load_config()."""
        response = _make_mock_response()
        mock_retry.return_value = response
        mock_build.return_value = MagicMock()
        loaded = _make_llm_config()
        with patch(
            "automedia.core.config_loader.load_config",
            return_value=loaded,
        ) as mock_load:
            result = llm_complete("test prompt", config=None)
            mock_load.assert_called_once()
            assert result == "mock content"

    @patch("automedia.core.llm_client._build_client")
    @patch("automedia.core.llm_client._llm_structured_completion_with_retry")
    def test_lazy_loads_config_for_structured(
        self,
        mock_retry: MagicMock,
        mock_build: MagicMock,
    ) -> None:
        """llm_complete_structured with config=None imports and calls load_config()."""
        response = MagicMock()
        response.choices = [MagicMock()]
        response.choices[0].message.parsed = {"parsed": True}
        mock_retry.return_value = response
        mock_build.return_value = MagicMock()
        loaded = _make_llm_config()
        with patch(
            "automedia.core.config_loader.load_config",
            return_value=loaded,
        ) as mock_load:
            result = llm_complete_structured("test prompt", response_format=dict, config=None)
            mock_load.assert_called_once()
            assert result == {"parsed": True}


# =========================================================================
# 7. Markdown-fence robustness (bigmodel.cn ignores the schema contract)
# =========================================================================


class _FencedOutput(BaseModel):
    """Structured model used to exercise fence stripping in tests."""

    value: str


def _fenced_response(content: str) -> MagicMock:
    """Build a beta structured response whose ``.parsed`` raises ValidationError."""
    response = MagicMock()
    response.choices = [MagicMock()]

    def _raise() -> None:
        raise ValidationError.from_exception_data(_FencedOutput.__name__, line_errors=[])

    type(response.choices[0].message).parsed = PropertyMock(side_effect=_raise)
    response.choices[0].message.content = content
    return response


class TestStripMarkdownFence:
    """_strip_markdown_fence removes a surrounding ```json fence."""

    def test_plain_json_unchanged(self) -> None:
        """Unfenced JSON passes through trimmed."""
        from automedia.core.llm_client import _strip_markdown_fence

        assert _strip_markdown_fence('{"a": 1}') == '{"a": 1}'

    def test_fenced_json_stripped(self) -> None:
        """A ```json ... ``` fence is removed."""
        from automedia.core.llm_client import _strip_markdown_fence

        fenced = '```json\n{"value": "x"}\n```'
        assert _strip_markdown_fence(fenced) == '{"value": "x"}'

    def test_bare_fence_stripped(self) -> None:
        """A ``` fence without the json tag is also removed."""
        from automedia.core.llm_client import _strip_markdown_fence

        fenced = '```\n{"value": "x"}\n```'
        assert _strip_markdown_fence(fenced) == '{"value": "x"}'

    def test_missing_closing_fence_returns_trimmed(self) -> None:
        """A dangling opening fence degrades to whitespace-trimmed text."""
        from automedia.core.llm_client import _strip_markdown_fence

        assert _strip_markdown_fence('```json\n{"value": "x"}') == '{"value": "x"}'


class TestFencedResponseHandling:
    """Providers returning fenced JSON through the beta endpoint parse correctly."""

    @patch("automedia.core.llm_client._build_client")
    @patch("automedia.core.llm_client._llm_structured_completion_with_retry")
    def test_llm_complete_structured_strips_fence_on_parsed_failure(
        self,
        mock_retry: MagicMock,
        mock_build: MagicMock,
    ) -> None:
        """When .parsed raises ValidationError, the fenced content is parsed."""
        fenced = '```json\n{"value": "hello"}\n```'
        mock_retry.return_value = _fenced_response(fenced)
        mock_build.return_value = MagicMock()
        config = _make_llm_config()
        result = llm_complete_structured("Hello", response_format=_FencedOutput, config=config)
        assert isinstance(result, _FencedOutput)
        assert result.value == "hello"

    @patch("automedia.core.llm_client._build_client")
    @patch("automedia.core.llm_client._llm_structured_completion_with_retry")
    def test_fallback_strips_fence_when_beta_parsed_fails(
        self,
        mock_retry: MagicMock,
        mock_build: MagicMock,
    ) -> None:
        """The safe path falls through to manual parse with fence stripping."""
        fenced = '```json\n{"value": "world"}\n```'
        mock_retry.return_value = _fenced_response(fenced)
        mock_build.return_value = MagicMock()
        config = _make_llm_config()
        result = llm_complete_structured_safe("Hello", response_format=_FencedOutput, config=config)
        assert isinstance(result, _FencedOutput)
        assert result.value == "world"

    @patch("automedia.core.llm_client._build_client")
    @patch("automedia.core.llm_client._llm_structured_completion_with_retry")
    def test_fallback_manual_parse_strips_fence(
        self,
        mock_retry: MagicMock,
        mock_build: MagicMock,
    ) -> None:
        """The manual-parse fallback path strips fences from raw content."""
        fenced = '```json\n{"value": "manual"}\n```'
        mock_retry.side_effect = AttributeError("no beta API")
        mock_build.return_value = MagicMock()
        config = _make_llm_config()
        chat_response = MagicMock()
        chat_response.choices = [MagicMock()]
        chat_response.choices[0].message.content = fenced
        with patch(
            "automedia.core.llm_client._llm_chat_completion_with_retry",
            return_value=chat_response,
        ):
            result = llm_complete_structured_safe(
                "Hello", response_format=_FencedOutput, config=config
            )
        assert isinstance(result, _FencedOutput)
        assert result.value == "manual"

    @patch("automedia.core.llm_client._build_client")
    @patch("automedia.core.llm_client._llm_structured_completion_with_retry")
    def test_fallback_eager_validation_error_caches_skip(
        self,
        mock_retry: MagicMock,
        mock_build: MagicMock,
    ) -> None:
        """openai >=2.0 raises ValidationError eagerly inside parse(): the
        safe path caches the skip and recovers via the manual chat call."""
        import automedia.core.llm_client as _llm_client_module

        fenced = '```json\n{"value": "eager"}\n```'
        mock_retry.side_effect = ValidationError.from_exception_data(
            _FencedOutput.__name__, line_errors=[]
        )
        mock_build.return_value = MagicMock()
        config = _make_llm_config()
        chat_response = MagicMock()
        chat_response.choices = [MagicMock()]
        chat_response.choices[0].message.content = fenced
        with patch(
            "automedia.core.llm_client._llm_chat_completion_with_retry",
            return_value=chat_response,
        ):
            result = llm_complete_structured_safe(
                "Hello", response_format=_FencedOutput, config=config
            )
        assert isinstance(result, _FencedOutput)
        assert result.value == "eager"
        assert _llm_client_module._provider_no_beta_api.get("test-provider") is True


# ===========================================================================
# Provider fallback chain (2026-08-15)
# ===========================================================================


class TestProviderFallbackChain:
    """llm_complete falls back to the next provider when the primary fails."""

    @staticmethod
    def _resp(content: str) -> MagicMock:
        """Build a mock chat response carrying *content*."""
        response = MagicMock()
        response.choices = [MagicMock()]
        response.choices[0].message.content = content
        return response

    def _make_fallback_config(self) -> dict[str, Any]:
        return {
            "llm": {
                "text_generation": {
                    "provider": "primary-provider",
                    "model": "primary-model",
                    "api_key": "sk-primary",
                    "base_url": "https://primary.test/v1",
                    "fallback": [
                        {
                            "provider": "backup-provider",
                            "model": "backup-model",
                            "api_key": "sk-backup",
                            "base_url": "https://backup.test/v1",
                        },
                        {
                            "provider": "last-provider",
                            "model": "last-model",
                            "api_key": "sk-last",
                            "base_url": "https://last.test/v1",
                        },
                    ],
                }
            }
        }

    @patch("automedia.core.llm_client._llm_chat_completion_with_retry")
    @patch("automedia.core.llm_client._build_client")
    def test_falls_back_when_primary_raises_llm_error(
        self,
        mock_build: MagicMock,
        mock_retry: MagicMock,
    ) -> None:
        """Primary raises LLMError; backup succeeds and is returned."""
        config = self._make_fallback_config()

        def _side_effect(client, **kwargs):
            provider = getattr(client, "_provider_tag", "")
            if provider == "primary-provider":
                raise LLMError("primary down")
            return self._resp("from backup")

        def _build_side_effect(*args, **kwargs):
            spec = kwargs.get("provider_spec") or {}
            client = MagicMock()
            client._provider_tag = spec.get("provider", "")
            return client

        with (
            patch(
                "automedia.core.llm_client._build_client",
                side_effect=_build_side_effect,
            ),
            patch(
                "automedia.core.llm_client._llm_chat_completion_with_retry",
                side_effect=_side_effect,
            ),
        ):
            result = llm_complete("Hello", config=config)
        assert result == "from backup"

    @patch("automedia.core.llm_client._llm_chat_completion_with_retry")
    @patch("automedia.core.llm_client._build_client")
    def test_uses_last_provider_when_all_but_last_fail(
        self,
        mock_build: MagicMock,
        mock_retry: MagicMock,
    ) -> None:
        """First two providers fail; the last one answers."""
        config = self._make_fallback_config()

        def _side_effect(client, **kwargs):
            provider = getattr(client, "_provider_tag", "")
            if provider == "last-provider":
                return self._resp("from last")
            raise LLMError(f"{provider} down")

        def _build_side_effect(*args, **kwargs):
            spec = kwargs.get("provider_spec") or {}
            client = MagicMock()
            client._provider_tag = spec.get("provider", "")
            return client

        with (
            patch(
                "automedia.core.llm_client._build_client",
                side_effect=_build_side_effect,
            ),
            patch(
                "automedia.core.llm_client._llm_chat_completion_with_retry",
                side_effect=_side_effect,
            ),
        ):
            result = llm_complete("Hello", config=config)
        assert result == "from last"

    @patch("automedia.core.llm_client._llm_chat_completion_with_retry")
    @patch("automedia.core.llm_client._build_client")
    def test_raises_after_all_providers_fail(
        self,
        mock_build: MagicMock,
        mock_retry: MagicMock,
    ) -> None:
        """All providers fail -> LLMError naming every provider."""
        config = self._make_fallback_config()

        def _side_effect(client, **kwargs):
            raise LLMError("down")

        def _build_side_effect(*args, **kwargs):
            spec = kwargs.get("provider_spec") or {}
            client = MagicMock()
            client._provider_tag = spec.get("provider", "")
            return client

        with (
            patch(
                "automedia.core.llm_client._build_client",
                side_effect=_build_side_effect,
            ),
            patch(
                "automedia.core.llm_client._llm_chat_completion_with_retry",
                side_effect=_side_effect,
            ),
            pytest.raises(LLMError, match=r"primary-provider.*backup-provider.*last-provider"),
        ):
            llm_complete("Hello", config=config)

    @patch("automedia.core.llm_client._llm_chat_completion_with_retry")
    @patch("automedia.core.llm_client._build_client")
    def test_no_fallback_preserves_single_provider_behavior(
        self,
        mock_build: MagicMock,
        mock_retry: MagicMock,
    ) -> None:
        """Config without fallback still works (backward compat)."""
        mock_build.return_value = MagicMock()
        mock_retry.return_value = self._resp("single")
        config = _make_llm_config()
        result = llm_complete("Hello", config=config)
        assert result == "single"

    @patch("automedia.core.llm_client._llm_structured_completion_with_retry")
    @patch("automedia.core.llm_client._build_client")
    def test_structured_falls_back_on_primary_failure(
        self,
        mock_build: MagicMock,
        mock_retry: MagicMock,
    ) -> None:
        """llm_complete_structured falls back when primary raises."""
        config = self._make_fallback_config()

        def _side_effect(client, **kwargs):
            provider = getattr(client, "_provider_tag", "")
            if provider == "backup-provider":
                resp = MagicMock()
                resp.choices = [MagicMock()]
                resp.choices[0].message.parsed = _FencedOutput(value="structured ok")
                return resp
            raise LLMError("primary down")

        def _build_side_effect(*args, **kwargs):
            spec = kwargs.get("provider_spec") or {}
            client = MagicMock()
            client._provider_tag = spec.get("provider", "")
            return client

        with (
            patch(
                "automedia.core.llm_client._build_client",
                side_effect=_build_side_effect,
            ),
            patch(
                "automedia.core.llm_client._llm_structured_completion_with_retry",
                side_effect=_side_effect,
            ),
        ):
            result = llm_complete_structured("Hello", response_format=_FencedOutput, config=config)
        assert isinstance(result, _FencedOutput)
        assert result.value == "structured ok"


# ===========================================================================
# Issue #206 — empty fallback values must not override the primary block
# ===========================================================================


class TestProviderSpecMergeEmptyValues:
    """``_iter_provider_specs`` merge rules for empty/None fallback overrides.

    An explicit ``api_key: ''`` placeholder used to wipe the primary's key,
    so the fallback spec only failed once the chain reached it (issue #206).
    Empty/None fields are ignored, but a fallback using a *different*
    provider must never inherit the primary's ``api_key`` (issue #407).
    """

    @staticmethod
    def _config(fallback_entry: dict[str, Any]) -> dict[str, Any]:
        return {
            "llm": {
                "text_generation": {
                    "provider": "primary-provider",
                    "model": "primary-model",
                    "api_key": "sk-primary",
                    "base_url": "https://primary.test/v1",
                    "temperature": 0.5,
                    "max_tokens": 1024,
                    "fallback": [fallback_entry],
                }
            }
        }

    def test_empty_api_key_inherits_primary_key_same_provider(self) -> None:
        """Same provider + ``api_key: ''`` keeps the primary's non-empty key."""
        from automedia.core.llm_client import _iter_provider_specs

        config = self._config(
            {
                "provider": "primary-provider",
                "model": "backup-model",
                "api_key": "",
                "base_url": "https://backup.test/v1",
            }
        )
        specs = _iter_provider_specs(config, "text_generation")
        assert len(specs) == 2
        assert specs[1]["api_key"] == "sk-primary"

    def test_none_api_key_inherits_primary_key_same_provider(self) -> None:
        """Same provider + ``api_key: null`` keeps the primary's non-empty key."""
        from automedia.core.llm_client import _iter_provider_specs

        config = self._config(
            {
                "provider": "primary-provider",
                "model": "backup-model",
                "api_key": None,
                "base_url": "https://backup.test/v1",
            }
        )
        specs = _iter_provider_specs(config, "text_generation")
        assert specs[1]["api_key"] == "sk-primary"

    def test_empty_api_key_not_inherited_across_providers(self) -> None:
        """Cross-provider + ``api_key: ''`` must not inherit the primary's key."""
        from automedia.core.llm_client import _iter_provider_specs

        config = self._config(
            {
                "provider": "backup-provider",
                "model": "backup-model",
                "api_key": "",
                "base_url": "https://backup.test/v1",
            }
        )
        specs = _iter_provider_specs(config, "text_generation")
        assert specs[1].get("api_key") in ("", None)

    def test_explicit_api_key_still_wins(self) -> None:
        """A fallback with a real key still overrides the primary's key."""
        from automedia.core.llm_client import _iter_provider_specs

        config = self._config(
            {
                "provider": "backup-provider",
                "model": "backup-model",
                "api_key": "sk-backup",
                "base_url": "https://backup.test/v1",
            }
        )
        specs = _iter_provider_specs(config, "text_generation")
        assert specs[1]["api_key"] == "sk-backup"

    def test_empty_non_key_fields_inherit_primary(self) -> None:
        """Empty ``base_url``/knobs are inherited; the key is not (cross-provider)."""
        from automedia.core.llm_client import _iter_provider_specs

        config = self._config(
            {
                "provider": "backup-provider",
                "model": "",
                "base_url": "",
                "temperature": None,
            }
        )
        specs = _iter_provider_specs(config, "text_generation")
        assert specs[1]["model"] == "primary-model"
        assert specs[1]["base_url"] == "https://primary.test/v1"
        assert specs[1]["temperature"] == 0.5
        assert specs[1].get("api_key") in ("", None)


# ---------------------------------------------------------------------------
# Fake-mode resolution from the lazy .env overlay (issue #207)
# ---------------------------------------------------------------------------


class TestFakeModeDotenvOverlay:
    """``AUTOMEDIA_FAKE_LLM`` resolves from the ``.env`` overlay without an env write."""

    @pytest.fixture(autouse=True)
    def _reset_overlay(self):
        from automedia.core.env_overlay import reset_dotenv_overlay_cache

        reset_dotenv_overlay_cache()
        yield
        reset_dotenv_overlay_cache()

    def test_fake_mode_read_from_dotenv(self, monkeypatch, tmp_path):
        """A ``.env`` value enables fake mode without touching os.environ."""
        from automedia.core.llm_client import _is_fake_mode

        dotenv_path = tmp_path / "llm.env"
        dotenv_path.write_text("AUTOMEDIA_FAKE_LLM=1\n")

        monkeypatch.setenv("AUTOMEDIA_DOTENV_PATH", str(dotenv_path))
        monkeypatch.setattr(Path, "home", lambda: tmp_path / "empty_home")

        assert _is_fake_mode() is True
        assert "AUTOMEDIA_FAKE_LLM" not in os.environ

    def test_real_env_var_beats_dotenv(self, monkeypatch, tmp_path):
        """The real environment wins over the ``.env`` overlay for fake mode."""
        from automedia.core.llm_client import _is_fake_mode

        dotenv_path = tmp_path / "llm.env"
        dotenv_path.write_text("AUTOMEDIA_FAKE_LLM=1\n")

        monkeypatch.setenv("AUTOMEDIA_DOTENV_PATH", str(dotenv_path))
        monkeypatch.setattr(Path, "home", lambda: tmp_path / "empty_home")
        monkeypatch.setenv("AUTOMEDIA_FAKE_LLM", "0")

        assert _is_fake_mode() is False


class TestBuildClientNamesEmptyProvider:
    """The no-key error names the provider field when it is empty (#467)."""

    def test_empty_provider_named_in_error(self) -> None:
        config: dict[str, Any] = {
            "llm": {"text_generation": {"provider": "", "model": "m", "api_key": ""}}
        }
        with _patch_openai_module(), pytest.raises(LLMError) as excinfo:
            _build_client(config)
        assert "provider is empty" in str(excinfo.value)
        assert "provider=''" in str(excinfo.value)

    def test_missing_provider_field_still_names_provider(self) -> None:
        """缺 provider 字段（非显式空）：错误仍点名 provider 字段，不硬造空值."""
        config: dict[str, Any] = {"llm": {"text_generation": {"model": "m"}}}
        with _patch_openai_module(), pytest.raises(LLMError) as excinfo:
            _build_client(config)
        message = str(excinfo.value)
        assert "No API key for provider" in message
        assert "provider" in message

    def test_normal_provider_named_in_error(self) -> None:
        config: dict[str, Any] = {
            "llm": {"text_generation": {"provider": "glm", "model": "m", "api_key": ""}}
        }
        with _patch_openai_module(), pytest.raises(LLMError) as excinfo:
            _build_client(config)
        assert "No API key for provider 'glm'" in str(excinfo.value)


# ---------------------------------------------------------------------------
# Thinking-disable pathway (#525)
# ---------------------------------------------------------------------------


class TestThinkingDisableBody:
    """thinking_disable_body() resolves the shape in exactly one place."""

    def test_default_shape_for_unmapped_gateway(self) -> None:
        """Unmapped host/provider keeps the historical anthropic-style shape."""
        from automedia.core.llm_client import (
            DEFAULT_THINKING_SHAPE,
            THINKING_DISABLE_BODIES,
            thinking_disable_body,
        )

        body = thinking_disable_body("openai", "https://api.deepseek.com/v1")
        assert body == THINKING_DISABLE_BODIES[DEFAULT_THINKING_SHAPE]
        assert body == {"thinking": {"type": "disabled"}}

    def test_host_map_beats_provider_map(self) -> None:
        """A mapped base_url host wins over the provider declaration."""
        from automedia.core.llm_client import thinking_disable_body

        body = thinking_disable_body("openai", "https://developer.amd.com.cn/radeon/api/v1")
        assert body == {"chat_template_kwargs": {"enable_thinking": False}}
        body2 = thinking_disable_body("vllm", "https://Developer.AMD.com.cn:443/v1")
        assert body2["chat_template_kwargs"] == {"enable_thinking": False}

    def test_provider_map_covers_chat_template_gateways(self) -> None:
        """vLLM / SGLang / iFlytek Spark style providers get the wrapper shape."""
        from automedia.core.llm_client import thinking_disable_body

        expected = {"chat_template_kwargs": {"enable_thinking": False}}
        for provider in ("vllm", "sglang", "spark", "xfyun", "xf-yun", "iflytek", "VLLM"):
            assert thinking_disable_body(provider, "https://gateway.example/v1") == expected

    def test_none_and_empty_inputs_fall_back_to_default(self) -> None:
        from automedia.core.llm_client import thinking_disable_body

        assert thinking_disable_body(None, None) == {"thinking": {"type": "disabled"}}
        assert thinking_disable_body("", "") == {"thinking": {"type": "disabled"}}

    def test_registry_not_mutated_by_callers(self) -> None:
        """The returned body is a deep copy — mutating it cannot leak."""
        from automedia.core.llm_client import THINKING_DISABLE_BODIES, thinking_disable_body

        body = thinking_disable_body("openai", "https://api.deepseek.com/v1")
        body["thinking"]["type"] = "enabled"
        assert THINKING_DISABLE_BODIES["anthropic"] == {"thinking": {"type": "disabled"}}
        again = thinking_disable_body("openai", "https://api.deepseek.com/v1")
        assert again["thinking"]["type"] == "disabled"


class TestResolveExtraBody:
    """resolve_extra_body() turns one provider spec into the request body."""

    def test_reasoning_model_true_sends_disable_body(self) -> None:
        from automedia.core.llm_client import resolve_extra_body

        spec = {
            "provider": "openai",
            "base_url": "https://api.deepseek.com/v1",
            "reasoning_model": True,
        }
        assert resolve_extra_body(spec) == {"thinking": {"type": "disabled"}}

    def test_reasoning_model_true_with_chat_template_provider(self) -> None:
        from automedia.core.llm_client import resolve_extra_body

        spec = {"provider": "spark", "base_url": "https://maas.example/v1", "reasoning_model": True}
        assert resolve_extra_body(spec) == {"chat_template_kwargs": {"enable_thinking": False}}

    def test_reasoning_model_false_sends_nothing(self) -> None:
        from automedia.core.llm_client import resolve_extra_body

        assert resolve_extra_body({"provider": "openai", "reasoning_model": False}) is None

    def test_absent_flag_sends_nothing(self) -> None:
        """No reasoning_model key — request stays byte-identical (pre-#525)."""
        from automedia.core.llm_client import resolve_extra_body

        assert resolve_extra_body({"provider": "openai", "model": "m"}) is None

    def test_explicit_extra_body_wins_verbatim(self) -> None:
        from automedia.core.llm_client import resolve_extra_body

        explicit = {"chat_template_kwargs": {"enable_thinking": False, "top_p": 0.9}}
        spec = {"provider": "openai", "reasoning_model": True, "extra_body": explicit}
        assert resolve_extra_body(spec) == explicit

    def test_explicit_empty_extra_body_treated_as_absent(self) -> None:
        from automedia.core.llm_client import resolve_extra_body

        assert resolve_extra_body({"extra_body": {}}) is None

    def test_non_dict_spec_sends_nothing(self) -> None:
        from automedia.core.llm_client import resolve_extra_body

        assert resolve_extra_body(None) is None

    def test_explicit_body_is_deep_copied(self) -> None:
        from automedia.core.llm_client import resolve_extra_body

        explicit: dict[str, Any] = {"thinking": {"type": "disabled"}}
        spec: dict[str, Any] = {"extra_body": explicit}
        resolved = resolve_extra_body(spec)
        assert resolved is not None
        resolved["thinking"]["type"] = "enabled"
        assert explicit["thinking"]["type"] == "disabled"


class TestResolveThinkingDisableExtraBody:
    """Forced thinking-disable reuses the #525 shape registry (#851)."""

    def test_force_on_known_gateway_host(self) -> None:
        from automedia.core.llm_client import resolve_thinking_disable_extra_body

        spec = {"provider": "openai", "base_url": "https://developer.amd.com.cn/radeon/api/v1"}
        assert resolve_thinking_disable_extra_body(spec, force=True) == {
            "chat_template_kwargs": {"enable_thinking": False}
        }

    def test_force_on_known_provider(self) -> None:
        from automedia.core.llm_client import resolve_thinking_disable_extra_body

        spec = {"provider": "spark", "base_url": "https://maas.example/v1"}
        assert resolve_thinking_disable_extra_body(spec, force=True) == {
            "chat_template_kwargs": {"enable_thinking": False}
        }

    def test_force_on_unknown_gateway_sends_nothing(self) -> None:
        from automedia.core.llm_client import resolve_thinking_disable_extra_body

        spec = {"provider": "openai", "base_url": "https://api.openai.com/v1"}
        assert resolve_thinking_disable_extra_body(spec, force=True) is None

    def test_no_force_keeps_absent_flag_byte_identical(self) -> None:
        from automedia.core.llm_client import resolve_thinking_disable_extra_body

        spec = {"provider": "openai", "base_url": "https://developer.amd.com.cn/radeon/api/v1"}
        assert resolve_thinking_disable_extra_body(spec) is None

    def test_explicit_user_body_still_wins(self) -> None:
        from automedia.core.llm_client import resolve_thinking_disable_extra_body

        explicit = {"chat_template_kwargs": {"enable_thinking": False, "top_p": 0.9}}
        spec = {
            "provider": "openai",
            "base_url": "https://developer.amd.com.cn/radeon/api/v1",
            "extra_body": explicit,
        }
        assert resolve_thinking_disable_extra_body(spec, force=True) == explicit


class TestExtraBodyPassthrough:
    """The retry wrappers and public APIs carry extra_body end to end."""

    def test_chat_wrapper_includes_extra_body(self, mock_client: MagicMock) -> None:
        from automedia.core.llm_client import _llm_chat_completion_with_retry

        mock_client.chat.completions.create.return_value = _make_mock_response()
        _llm_chat_completion_with_retry(
            mock_client,
            model="m",
            messages=[{"role": "user", "content": "hi"}],
            temperature=0.5,
            max_tokens=64,
            extra_body={"thinking": {"type": "disabled"}},
        )
        kwargs = mock_client.chat.completions.create.call_args[1]
        assert kwargs["extra_body"] == {"thinking": {"type": "disabled"}}

    def test_chat_wrapper_omits_extra_body_when_none(self, mock_client: MagicMock) -> None:
        from automedia.core.llm_client import _llm_chat_completion_with_retry

        mock_client.chat.completions.create.return_value = _make_mock_response()
        _llm_chat_completion_with_retry(
            mock_client,
            model="m",
            messages=[{"role": "user", "content": "hi"}],
            temperature=0.5,
            max_tokens=64,
        )
        kwargs = mock_client.chat.completions.create.call_args[1]
        assert "extra_body" not in kwargs

    def test_structured_wrapper_includes_extra_body(self, mock_parsed_client: MagicMock) -> None:
        from automedia.core.llm_client import _llm_structured_completion_with_retry

        mock_parsed_client.beta.chat.completions.parse.return_value = _make_mock_response()

        class _Schema(BaseModel):
            value: str = "x"

        _llm_structured_completion_with_retry(
            mock_parsed_client,
            model="m",
            messages=[{"role": "user", "content": "hi"}],
            response_format=_Schema,
            temperature=0.5,
            max_tokens=64,
            extra_body={"chat_template_kwargs": {"enable_thinking": False}},
        )
        kwargs = mock_parsed_client.beta.chat.completions.parse.call_args[1]
        assert kwargs["extra_body"] == {"chat_template_kwargs": {"enable_thinking": False}}

    def test_structured_wrapper_omits_extra_body_when_none(
        self, mock_parsed_client: MagicMock
    ) -> None:
        from automedia.core.llm_client import _llm_structured_completion_with_retry

        mock_parsed_client.beta.chat.completions.parse.return_value = _make_mock_response()

        class _Schema(BaseModel):
            value: str = "x"

        _llm_structured_completion_with_retry(
            mock_parsed_client,
            model="m",
            messages=[{"role": "user", "content": "hi"}],
            response_format=_Schema,
            temperature=0.5,
            max_tokens=64,
        )
        kwargs = mock_parsed_client.beta.chat.completions.parse.call_args[1]
        assert "extra_body" not in kwargs

    @patch("automedia.core.llm_client._llm_chat_completion_with_retry")
    @patch("automedia.core.llm_client._build_client")
    def test_llm_complete_resolves_extra_body_from_spec(
        self,
        mock_build: MagicMock,
        mock_retry: MagicMock,
        mock_response: MagicMock,
    ) -> None:
        """reasoning_model: true in the spec reaches the chat wrapper."""
        mock_build.return_value = MagicMock()
        mock_retry.return_value = mock_response
        config = _make_llm_config()
        config["llm"]["text_generation"]["reasoning_model"] = True
        llm_complete("Hello", config=config)
        assert mock_retry.call_args[1]["extra_body"] == {"thinking": {"type": "disabled"}}

    @patch("automedia.core.llm_client._llm_chat_completion_with_retry")
    @patch("automedia.core.llm_client._build_client")
    def test_llm_complete_without_flag_keeps_request_unchanged(
        self,
        mock_build: MagicMock,
        mock_retry: MagicMock,
        mock_response: MagicMock,
    ) -> None:
        mock_build.return_value = MagicMock()
        mock_retry.return_value = mock_response
        llm_complete("Hello", config=_make_llm_config())
        assert mock_retry.call_args[1]["extra_body"] is None

    @patch("automedia.core.llm_client._llm_structured_completion_with_retry")
    @patch("automedia.core.llm_client._build_client")
    def test_llm_complete_structured_resolves_extra_body_from_spec(
        self,
        mock_build: MagicMock,
        mock_retry: MagicMock,
        mock_parsed_response: MagicMock,
    ) -> None:
        mock_build.return_value = MagicMock()
        parsed_instance = _make_mock_response()

        class _Schema(BaseModel):
            value: str = "x"

        parsed_instance.choices[0].message.parsed = _Schema()
        mock_retry.return_value = parsed_instance
        config = _make_llm_config()
        config["llm"]["text_generation"]["reasoning_model"] = True
        config["llm"]["text_generation"]["base_url"] = "https://gateway.spark.example/v1"
        config["llm"]["text_generation"]["provider"] = "spark"
        llm_complete_structured("Hello", config=config, response_format=_Schema)
        assert mock_retry.call_args[1]["extra_body"] == {
            "chat_template_kwargs": {"enable_thinking": False}
        }

    @patch("automedia.core.llm_client._llm_chat_completion_with_retry")
    @patch("automedia.core.llm_client._build_client")
    def test_fallback_chain_inherits_reasoning_model(
        self,
        mock_build: MagicMock,
        mock_retry: MagicMock,
        mock_response: MagicMock,
    ) -> None:
        """A fallback entry without its own flag inherits the primary's body."""
        mock_build.return_value = MagicMock()
        mock_retry.return_value = mock_response
        config = _make_llm_config()
        config["llm"]["text_generation"]["reasoning_model"] = True
        config["llm"]["text_generation"]["fallback"] = [
            {"provider": "test-provider", "model": "backup-model"}
        ]
        llm_complete("Hello", config=config)
        assert mock_retry.call_args[1]["extra_body"] == {"thinking": {"type": "disabled"}}
