"""Engine-aware ``Doctor._check_llm_api`` behaviour (issue #919).

Under the default ``agent`` engine there is no provider key to test, so the
row must be healthy without issuing a probe.  Under ``llm`` the live probe
stays as before, and any worker exception is converted into a failure result
instead of escaping the daemon thread as a traceback.
"""

from __future__ import annotations

import threading
import time
from typing import Any

import pytest

from automedia.core import llm_client
from automedia.core.doctor import Doctor, _AGENT_ENGINE_STATUS


@pytest.fixture(autouse=True)
def _isolate_file_layer_config(tmp_path: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AUTOMEDIA_CONFIG_DIR", str(tmp_path))
    monkeypatch.delenv("AUTOMEDIA_FAKE_LLM", raising=False)


def _patch_load_config(monkeypatch: pytest.MonkeyPatch, config: dict[str, Any]) -> None:
    monkeypatch.setattr(
        "automedia.core.config_loader.load_config",
        lambda *args, **kwargs: config,
    )


def _healthy_config(**llm_overrides: Any) -> dict[str, Any]:
    llm: dict[str, Any] = {
        "text_generation": {
            "provider": "openai",
            "model": "gpt-4o-mini",
            "api_key": "test-key-not-real",
            "base_url": "http://127.0.0.1:9/v1",
        }
    }
    llm.update(llm_overrides)
    return {"llm": llm}


class TestEngineAwareLlmApi:
    def test_agent_engine_default_skips_probe_and_is_healthy(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Given no engine env and no config engine, when the check runs,
        then it reports healthy n/a and never calls llm_complete."""
        monkeypatch.delenv("AUTOMEDIA_LLM_ENGINE", raising=False)
        _patch_load_config(monkeypatch, _healthy_config())

        def _must_not_probe(*args: object, **kwargs: object) -> str:
            raise AssertionError("agent engine must not probe the provider")

        monkeypatch.setattr(llm_client, "llm_complete", _must_not_probe)

        installed, status = Doctor._check_llm_api()

        assert installed is True
        assert status == _AGENT_ENGINE_STATUS
        assert "agent" in (status or "")
        assert "no key" in (status or "")

    def test_env_agent_engine_skips_probe(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Given ``AUTOMEDIA_LLM_ENGINE=agent``, when the check runs,
        then it takes the no-key branch even if a provider config exists."""
        monkeypatch.setenv("AUTOMEDIA_LLM_ENGINE", "agent")
        _patch_load_config(monkeypatch, _healthy_config())

        def _must_not_probe(*args: object, **kwargs: object) -> str:
            raise AssertionError("agent engine must not probe the provider")

        monkeypatch.setattr(llm_client, "llm_complete", _must_not_probe)

        installed, status = Doctor._check_llm_api()

        assert installed is True
        assert status == _AGENT_ENGINE_STATUS

    def test_config_agent_engine_skips_probe(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Given ``llm.engine: agent`` in config, when the check runs,
        then it takes the no-key branch without probing."""
        monkeypatch.delenv("AUTOMEDIA_LLM_ENGINE", raising=False)
        _patch_load_config(monkeypatch, _healthy_config(engine="agent"))

        def _must_not_probe(*args: object, **kwargs: object) -> str:
            raise AssertionError("agent engine must not probe the provider")

        monkeypatch.setattr(llm_client, "llm_complete", _must_not_probe)

        installed, status = Doctor._check_llm_api()

        assert installed is True
        assert status == _AGENT_ENGINE_STATUS

    def test_agent_engine_still_reports_empty_provider_corruption(
        self, tmp_path: Any, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Given an empty provider in the file layer, when the check runs
        under the agent engine, then the corruption is still reported (#208)."""
        monkeypatch.delenv("AUTOMEDIA_LLM_ENGINE", raising=False)
        model_config = tmp_path / "model_config.yaml"
        model_config.write_text(
            "llm:\n  text_generation:\n    provider: ''\n    model: m\n",
            encoding="utf-8",
        )
        _patch_load_config(
            monkeypatch,
            {"llm": {"text_generation": {"provider": "", "model": "m"}}},
        )

        installed, status = Doctor._check_llm_api()

        assert installed is False
        assert "provider is empty" in (status or "")

    def test_llm_engine_env_still_runs_probe(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Given ``AUTOMEDIA_LLM_ENGINE=llm`` with a working provider,
        when the check runs, then the existing live probe verdict applies."""
        monkeypatch.setenv("AUTOMEDIA_LLM_ENGINE", "llm")
        _patch_load_config(monkeypatch, _healthy_config())
        monkeypatch.setattr(llm_client, "llm_complete", lambda *args, **kwargs: "OK")

        installed, status = Doctor._check_llm_api()

        assert installed is True
        assert status == "API reachable"

    def test_config_llm_engine_still_runs_probe(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Given no engine env but ``llm.engine: llm`` in config,
        when the check runs, then the existing live probe verdict applies."""
        monkeypatch.delenv("AUTOMEDIA_LLM_ENGINE", raising=False)
        _patch_load_config(monkeypatch, _healthy_config(engine="llm"))
        monkeypatch.setattr(llm_client, "llm_complete", lambda *args, **kwargs: "OK")

        installed, status = Doctor._check_llm_api()

        assert installed is True
        assert status == "API reachable"


class TestEngineAwareVisionSlot:
    def test_agent_engine_without_vision_config_is_healthy(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Given the default agent engine and no vision slot, when the check
        runs, then it reports healthy n/a instead of a missing-model error."""
        monkeypatch.delenv("AUTOMEDIA_LLM_ENGINE", raising=False)
        _patch_load_config(monkeypatch, _healthy_config())

        installed, status = Doctor._check_vision_slot(_healthy_config())

        assert installed is True
        assert status == _AGENT_ENGINE_STATUS

    def test_agent_engine_still_reports_empty_provider_corruption(
        self, tmp_path: Any, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Given an empty provider in the file layer, when the vision check
        runs under the agent engine, then the corruption is still reported."""
        monkeypatch.delenv("AUTOMEDIA_LLM_ENGINE", raising=False)
        model_config = tmp_path / "model_config.yaml"
        model_config.write_text(
            "llm:\n  text_generation:\n    provider: ''\n    model: m\n",
            encoding="utf-8",
        )
        corrupt = {"llm": {"text_generation": {"provider": "", "model": "m"}}}
        _patch_load_config(monkeypatch, corrupt)

        installed, status = Doctor._check_vision_slot(corrupt)

        assert installed is False
        assert "provider is empty" in (status or "")

    def test_llm_engine_without_vision_model_still_fails(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Given the llm engine, when no vision model is configured, then the
        original missing-vision-model failure applies unchanged."""
        monkeypatch.setenv("AUTOMEDIA_LLM_ENGINE", "llm")

        installed, status = Doctor._check_vision_slot(_healthy_config())

        assert installed is False
        assert "no vision model configured" in (status or "")

    def test_llm_engine_with_vision_model_is_healthy(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Given the llm engine, when a distinct vision model is configured,
        then the original success path applies unchanged."""
        monkeypatch.setenv("AUTOMEDIA_LLM_ENGINE", "llm")
        config = _healthy_config(vision={"provider": "zhipu", "model": "glm-4v-flash"})

        installed, status = Doctor._check_vision_slot(config)

        assert installed is True
        assert status == "zhipu/glm-4v-flash"


class TestProbeExceptionDoesNotEscape:
    def test_probe_exception_becomes_failure_result(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Given the probe worker raises, when the check runs,
        then the result is ``(False, reason)`` and no thread traceback escapes."""
        monkeypatch.setenv("AUTOMEDIA_LLM_ENGINE", "llm")
        _patch_load_config(monkeypatch, _healthy_config())
        monkeypatch.setattr(
            Doctor,
            "_probe_llm_api",
            staticmethod(lambda: (_ for _ in ()).throw(RuntimeError("simulated probe crash"))),
        )
        escaped: list[threading.ExceptHookArgs] = []
        monkeypatch.setattr(threading, "excepthook", lambda args: escaped.append(args))

        installed, status = Doctor._check_llm_api()

        assert installed is False
        assert status == "simulated probe crash"
        assert escaped == []

    def test_late_probe_exception_after_timeout_does_not_escape(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Given the probe outlives the wall-clock cap and then raises,
        when the worker finishes late, then no unhandled thread exception escapes."""
        monkeypatch.setenv("AUTOMEDIA_LLM_ENGINE", "llm")
        _patch_load_config(monkeypatch, _healthy_config())
        monkeypatch.setattr("automedia.core.doctor._LLM_PROBE_TIMEOUT_S", 0.2)
        escaped: list[threading.ExceptHookArgs] = []
        monkeypatch.setattr(threading, "excepthook", lambda args: escaped.append(args))

        def _hang_then_crash() -> tuple[bool, str | None]:
            time.sleep(0.6)
            raise RuntimeError("late probe crash")

        monkeypatch.setattr(Doctor, "_probe_llm_api", staticmethod(_hang_then_crash))

        installed, status = Doctor._check_llm_api()
        assert installed is False
        assert "timed out" in (status or "").lower()

        time.sleep(0.8)
        assert escaped == []
