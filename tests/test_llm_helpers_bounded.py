"""Bounded LLM helper execution (issue #733 regression).

``llm_check_with_fallback`` / ``run_deep_check`` previously ran the LLM call
under ``with ThreadPoolExecutor(...)``, whose ``shutdown(wait=True)`` re-blocked
the caller on an abandoned hung worker after ``future.result(timeout=...)`` had
already fired — the documented 60s/15s bounds never bounded the wall clock.
The shared :func:`submit_bounded` helper shuts down WITHOUT waiting, so the
fallback must return within its timeout even when the provider call hangs
forever.
"""

from __future__ import annotations

import threading
import time
from typing import Any

import pytest

from automedia.gates import llm_helpers
from automedia.gates.llm_helpers import run_deep_check, submit_bounded


class _HangsForever:
    """Monkeypatch stand-in for the structured call: blocks past any bound."""

    def __init__(self) -> None:
        self.release = threading.Event()

    def __call__(
        self,
        _prompt: str,
        *,
        response_format: Any = None,
        system_prompt: str | None = None,
    ) -> Any:
        # Event-based so the abandoned worker exits promptly at teardown
        # (executor threads are joined at interpreter exit).
        self.release.wait(timeout=30)
        raise AssertionError("hung call should never produce a result in these tests")

    def close(self) -> None:
        self.release.set()


@pytest.fixture
def hanging_llm(monkeypatch: pytest.MonkeyPatch) -> _HangsForever:
    stand_in = _HangsForever()
    monkeypatch.setattr(llm_helpers, "llm_complete_structured_safe", stand_in, raising=True)
    yield stand_in
    stand_in.close()


def _deterministic_ok(text: str) -> dict[str, Any]:
    return {"passed": True, "issues": []}


def test_llm_check_with_fallback_returns_within_timeout_on_hang(
    hanging_llm: _HangsForever,
) -> None:
    start = time.monotonic()
    result = llm_helpers.llm_check_with_fallback(
        "some content",
        check_type="fact_check",
        prompt_template_name="g0_fact_check",
        deterministic_fn=_deterministic_ok,
        timeout=2,
    )
    elapsed = time.monotonic() - start
    assert result["method"] == "deterministic"
    assert result["passed"] is True
    # Proves the shutdown no longer re-blocks: bounded by the timeout, not
    # by the hung provider call.
    assert elapsed < 10, f"fallback must be bounded by its timeout (took {elapsed:.1f}s)"


def test_run_deep_check_returns_within_timeout_on_hang(
    hanging_llm: _HangsForever,
) -> None:
    start = time.monotonic()
    result = run_deep_check("some content", "brand compliance", timeout=2)
    elapsed = time.monotonic() - start
    assert result["method"] == "failed"
    assert result["passed"] is True  # advisory check never blocks
    assert elapsed < 10, f"deep check must be bounded by its timeout (took {elapsed:.1f}s)"


def test_submit_bounded_returns_result_and_does_not_reblock() -> None:
    released = threading.Event()

    def _slow_but_finite() -> str:
        released.wait(timeout=10)
        return "late"

    try:
        # Returns normally when the call finishes within the bound.
        assert submit_bounded(lambda: "fast", 5.0) == "fast"

        # A call overrunning the bound raises without waiting for the call.
        start = time.monotonic()
        with pytest.raises(TimeoutError):
            submit_bounded(_slow_but_finite, 0.2)
        assert time.monotonic() - start < 5
    finally:
        released.set()
