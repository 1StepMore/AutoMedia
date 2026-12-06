"""Tests for GateEngine retry logic on transient exceptions."""

from __future__ import annotations

import json
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from structlog.testing import capture_logs

from automedia.gates.h0_human_review import H0HumanReviewGate
from automedia.pipelines.gate_engine import (
    GateEngine,
    PipelineProgress,
)


class _FakeGate:
    """Lightweight gate stub that bypasses BaseGate's auto-registration."""

    def __init__(
        self,
        name: str,
        mode: str,
        execute_fn: Callable[[dict[str, Any]], dict[str, Any]],
    ) -> None:
        self._name = name
        self._mode = mode
        self._execute_fn = execute_fn

    @property
    def gate_name(self) -> str:
        return self._name

    @property
    def failure_mode(self) -> str:
        return self._mode

    def execute(self, ctx: dict[str, Any]) -> dict[str, Any]:
        return self._execute_fn(ctx)


class _BudgetedFakeGate(_FakeGate):
    """Fake gate that caps its level-1 quality retries via the ClassVar knob."""

    max_quality_retries = 1


class _HaltingFakeGate(_FakeGate):
    """Fake gate: one quality retry, then halt on exhaustion (issue #219)."""

    max_quality_retries = 1
    halt_on_exhaustion = True


class _AfterRecorder:
    """Minimal GateHook observer recording every ``after_gate`` call."""

    def __init__(self) -> None:
        self.after_calls: list[tuple[str, dict[str, Any]]] = []

    def before_gate(self, gate_name: str, context: dict[str, Any]) -> None:
        return None

    def after_gate(self, gate_name: str, context: dict[str, Any], result: dict[str, Any]) -> None:
        self.after_calls.append((gate_name, dict(result)))

    def on_gate_failed(self, gate_name: str, context: dict[str, Any], error: Exception) -> None:
        return None


# ---------------------------------------------------------------------------
# (a) Flaky gate fails 2 times transient, succeeds on 3rd
# ---------------------------------------------------------------------------


def test_retry_succeeds_after_transient_failures() -> None:
    call_count = {"n": 0}

    def _flaky_execute(ctx: dict[str, Any]) -> dict[str, Any]:
        call_count["n"] += 1
        if call_count["n"] < 3:
            raise ConnectionError("transient failure")
        return {"passed": True, "gate": "G0"}

    gate = _FakeGate("G0", "retry", _flaky_execute)
    engine = GateEngine([gate], max_retries=3, retry_delay=0.01)  # type: ignore[arg-type]  # pyright: ignore[reportArgumentType]

    ok, results = engine.run({"topic": "test"})

    assert ok is True
    assert len(results) == 1
    assert results[0]["passed"] is True
    assert results[0].get("retry_count") == 2
    assert call_count["n"] == 3


# ---------------------------------------------------------------------------
# (b) Flaky gate always fails transient — exhausts retries
# ---------------------------------------------------------------------------


def test_retry_exhausted_on_persistent_transient() -> None:
    call_count = {"n": 0}

    def _always_fail(ctx: dict[str, Any]) -> dict[str, Any]:
        call_count["n"] += 1
        raise TimeoutError("always times out")

    gate = _FakeGate("G0", "retry", _always_fail)
    engine = GateEngine([gate], max_retries=3, retry_delay=0.01)  # type: ignore[arg-type]  # pyright: ignore[reportArgumentType]

    ok, results = engine.run({"topic": "test"})

    assert ok is False
    assert len(results) == 1
    assert results[0]["passed"] is False
    assert results[0]["retry_count"] == 3
    assert results[0]["retry_delay_s"] == 0.01
    assert call_count["n"] == 3


# ---------------------------------------------------------------------------
# (c) Permanent error — no retry, immediate failure
# ---------------------------------------------------------------------------


def test_permanent_error_no_retry() -> None:
    call_count = {"n": 0}

    def _key_error(ctx: dict[str, Any]) -> dict[str, Any]:
        call_count["n"] += 1
        raise KeyError("missing key")

    gate = _FakeGate("G0", "retry", _key_error)
    engine = GateEngine([gate], max_retries=3, retry_delay=0.01)  # type: ignore[arg-type]  # pyright: ignore[reportArgumentType]

    ok, results = engine.run({"topic": "test"})

    assert ok is False
    assert len(results) == 1
    assert results[0]["passed"] is False
    assert "retry_count" not in results[0]
    assert call_count["n"] == 1


# ---------------------------------------------------------------------------
# (d) failure_mode="stop" with transient error — no retry
# ---------------------------------------------------------------------------


def test_stop_mode_no_retry_on_transient() -> None:
    call_count = {"n": 0}

    def _conn_error(ctx: dict[str, Any]) -> dict[str, Any]:
        call_count["n"] += 1
        raise ConnectionError("connection lost")

    gate = _FakeGate("G0", "stop", _conn_error)
    engine = GateEngine([gate], max_retries=3, retry_delay=0.01)  # type: ignore[arg-type]  # pyright: ignore[reportArgumentType]

    ok, results = engine.run({"topic": "test"})

    assert ok is False
    assert len(results) == 1
    assert results[0]["passed"] is False
    assert "retry_count" not in results[0]
    assert call_count["n"] == 1


# ---------------------------------------------------------------------------
# (e) Log output contains retry attempt messages
# ---------------------------------------------------------------------------


def test_retry_logging_contains_attempt_messages() -> None:
    call_count = {"n": 0}

    def _flaky_execute(ctx: dict[str, Any]) -> dict[str, Any]:
        call_count["n"] += 1
        if call_count["n"] < 3:
            raise ConnectionError("transient")
        return {"passed": True, "gate": "G0"}

    gate = _FakeGate("G0", "retry", _flaky_execute)
    engine = GateEngine([gate], max_retries=3, retry_delay=0.01)  # type: ignore[arg-type]  # pyright: ignore[reportArgumentType]

    with capture_logs() as cap:
        engine.run({"topic": "test"})

    retry_events = [
        e for e in cap if e.get("log_level") == "info" and "retry" in e.get("event", "")
    ]
    assert len(retry_events) == 2

    first = retry_events[0]
    assert first["attempt"] == 1
    assert first["max_retries"] == 3
    assert first["gate_name"] == "G0"


# ---------------------------------------------------------------------------
# Progress events emitted for each retry attempt
# ---------------------------------------------------------------------------


def test_retry_emits_progress_events() -> None:
    call_count = {"n": 0}

    def _flaky_execute(ctx: dict[str, Any]) -> dict[str, Any]:
        call_count["n"] += 1
        if call_count["n"] < 3:
            raise ConnectionError("transient")
        return {"passed": True, "gate": "G0"}

    gate = _FakeGate("G0", "retry", _flaky_execute)
    engine = GateEngine([gate], max_retries=3, retry_delay=0.01)  # type: ignore[arg-type]  # pyright: ignore[reportArgumentType]
    progress = PipelineProgress(project_id="test-proj")

    engine.run({"topic": "test"}, progress=progress)

    events = progress.get_progress()["events"]
    running_events = [e for e in events if e["status"] == "running"]
    failed_events = [e for e in events if e["status"] == "failed"]
    passed_events = [e for e in events if e["status"] == "passed"]

    assert len(running_events) == 3
    assert len(failed_events) == 2
    assert len(passed_events) == 1


# ---------------------------------------------------------------------------
# Unknown exception with retry mode — no retry, re-raises
# ---------------------------------------------------------------------------


def test_unknown_exception_no_retry_reraises() -> None:
    call_count = {"n": 0}

    def _runtime_error(ctx: dict[str, Any]) -> dict[str, Any]:
        call_count["n"] += 1
        raise RuntimeError("unexpected")

    gate = _FakeGate("G0", "retry", _runtime_error)
    engine = GateEngine([gate], max_retries=3, retry_delay=0.01)  # type: ignore[arg-type]  # pyright: ignore[reportArgumentType]

    with pytest.raises(RuntimeError, match="unexpected"):
        engine.run({"topic": "test"})

    assert call_count["n"] == 1


# =========================================================================
# Level 1: Quality-feedback retry
# =========================================================================


# ---------------------------------------------------------------------------
# (a) Gate fails quality check 2 times, passes on 3rd
# ---------------------------------------------------------------------------


def test_quality_retry_succeeds_after_failures() -> None:
    call_count: dict[str, int] = {"n": 0}

    def _quality_flaky(ctx: dict[str, Any]) -> dict[str, Any]:
        call_count["n"] += 1
        if call_count["n"] < 3:
            return {"passed": False, "gate": "G0", "error": "quality fail"}
        return {"passed": True, "gate": "G0"}

    gate = _FakeGate("G0", "retry", _quality_flaky)
    engine = GateEngine([gate], max_quality_retries=3)

    ok, results = engine.run({"topic": "test"})

    assert ok is True
    assert len(results) == 1
    assert results[0]["passed"] is True
    assert results[0].get("quality_retry_count") == 2
    assert call_count["n"] == 3


# ---------------------------------------------------------------------------
# (b) Quality retry exhausted — gate always fails
# ---------------------------------------------------------------------------


def test_quality_retry_exhausted() -> None:
    call_count: dict[str, int] = {"n": 0}

    def _always_fail(ctx: dict[str, Any]) -> dict[str, Any]:
        call_count["n"] += 1
        return {"passed": False, "gate": "G0", "error": "always fails"}

    gate = _FakeGate("G0", "retry", _always_fail)
    engine = GateEngine([gate], max_quality_retries=3)

    ok, results = engine.run({"topic": "test"})

    assert ok is False
    assert len(results) == 1
    assert results[0]["passed"] is False
    assert results[0].get("quality_retry_count") == 3
    assert call_count["n"] == 4


# ---------------------------------------------------------------------------
# (c) failure_mode='stop' — no quality retry
# ---------------------------------------------------------------------------


def test_quality_retry_stop_mode_no_retry() -> None:
    call_count: dict[str, int] = {"n": 0}

    def _fail_stop(ctx: dict[str, Any]) -> dict[str, Any]:
        call_count["n"] += 1
        return {"passed": False, "gate": "G0", "error": "fatal"}

    gate = _FakeGate("G0", "stop", _fail_stop)
    engine = GateEngine([gate], max_quality_retries=3)

    ok, results = engine.run({"topic": "test"})

    assert ok is False
    assert len(results) == 1
    assert "quality_retry_count" not in results[0]
    assert call_count["n"] == 1


# ---------------------------------------------------------------------------
# (d) max_quality_retries=0 — no quality retry
# ---------------------------------------------------------------------------


def test_quality_retry_disabled_when_zero() -> None:
    call_count: dict[str, int] = {"n": 0}

    def _fail_quality(ctx: dict[str, Any]) -> dict[str, Any]:
        call_count["n"] += 1
        return {"passed": False, "gate": "G0", "error": "quality fail"}

    gate = _FakeGate("G0", "retry", _fail_quality)
    engine = GateEngine([gate], max_quality_retries=0)

    ok, results = engine.run({"topic": "test"})

    assert ok is False
    assert len(results) == 1
    assert results[0]["passed"] is False
    assert call_count["n"] == 1


# ---------------------------------------------------------------------------
# (e) Quality retry emits progress events
# ---------------------------------------------------------------------------


def test_quality_retry_emits_progress_events() -> None:
    call_count: dict[str, int] = {"n": 0}

    def _quality_flaky(ctx: dict[str, Any]) -> dict[str, Any]:
        call_count["n"] += 1
        if call_count["n"] < 3:
            return {"passed": False, "gate": "G0", "error": "quality fail"}
        return {"passed": True, "gate": "G0"}

    gate = _FakeGate("G0", "retry", _quality_flaky)
    engine = GateEngine([gate], max_quality_retries=3)
    progress = PipelineProgress(project_id="test-proj")

    engine.run({"topic": "test"}, progress=progress)

    events = progress.get_progress()["events"]
    running_events = [e for e in events if e["status"] == "running"]
    failed_events = [e for e in events if e["status"] == "failed"]
    passed_events = [e for e in events if e["status"] == "passed"]

    # Events: start → end(False) → end(False,0) → start → end(False) →
    # end(False,0) → start → end(True)
    assert len(running_events) == 3
    assert len(failed_events) == 4
    assert len(passed_events) == 1


# ---------------------------------------------------------------------------
# (f) Quality retry logging contains attempt info
# ---------------------------------------------------------------------------


def test_quality_retry_logging() -> None:
    call_count: dict[str, int] = {"n": 0}

    def _quality_flaky(ctx: dict[str, Any]) -> dict[str, Any]:
        call_count["n"] += 1
        if call_count["n"] < 3:
            return {"passed": False, "gate": "G0", "error": "quality fail"}
        return {"passed": True, "gate": "G0"}

    gate = _FakeGate("G0", "retry", _quality_flaky)
    engine = GateEngine([gate], max_quality_retries=3)

    with capture_logs() as cap:
        engine.run({"topic": "test"})

    quality_retry_events = [e for e in cap if e.get("event") == "gate.quality_retry"]
    assert len(quality_retry_events) == 2

    first = quality_retry_events[0]
    assert first["attempt"] == 1
    assert first["remaining"] == 2
    assert first["max_quality_retries"] == 3
    assert first["gate_name"] == "G0"
    assert first["failure_reason"] == "quality fail"

    second = quality_retry_events[1]
    assert second["attempt"] == 2
    assert second["remaining"] == 1


# ---------------------------------------------------------------------------
# (g) Quality retry exhausted continues to next gate
# ---------------------------------------------------------------------------


def test_quality_retry_exhausted_continues_pipeline() -> None:
    call_count: dict[str, int] = {"n": 0}

    def _always_fail(ctx: dict[str, Any]) -> dict[str, Any]:
        call_count["n"] += 1
        return {"passed": False, "gate": "G0", "error": "always fails"}

    gate_a = _FakeGate("G0", "retry", _always_fail)
    gate_b = _FakeGate("G1", "stop", lambda ctx: {"passed": True, "gate": "G1"})
    engine = GateEngine([gate_a, gate_b], max_quality_retries=2)

    ok, results = engine.run({"topic": "test"})

    assert ok is False  # the retry gate never passed
    assert len(results) == 2
    assert results[0]["passed"] is False
    assert results[0].get("quality_retry_count") == 2
    assert results[1]["passed"] is True
    assert results[1]["gate"] == "G1"
    assert call_count["n"] == 3


# ---------------------------------------------------------------------------
# (g2) Per-gate retry knobs (issue #219): max_quality_retries + halt_on_exhaustion
# ---------------------------------------------------------------------------


def test_per_gate_max_quality_retries_overrides_engine_default() -> None:
    """A gate's ``max_quality_retries`` ClassVar wins over the engine default.

    The engine is configured with 5 retries; the gate caps itself at 1, so the
    gate must be re-executed exactly once (initial attempt + one retry).  If
    the per-gate value were ignored, call_count would be 6.
    """
    call_count = {"n": 0}

    def _always_fail(ctx: dict[str, Any]) -> dict[str, Any]:
        call_count["n"] += 1
        return {"passed": False, "gate": "G0", "error": "always fails"}

    gate = _BudgetedFakeGate("G0", "retry", _always_fail)
    trailing = _FakeGate("G1", "stop", lambda ctx: {"passed": True, "gate": "G1"})
    engine = GateEngine([gate, trailing], max_quality_retries=5, max_regenerations=0)  # type: ignore[arg-type]  # pyright: ignore[reportArgumentType]

    ok, results = engine.run({"topic": "test"})

    assert ok is False  # the retry gate never passed
    assert results[0]["quality_retry_count"] == 1
    assert call_count["n"] == 2
    assert [r["gate"] for r in results] == ["G0", "G1"]


def test_halt_on_exhaustion_halts_after_single_rewrite_and_records_failure() -> None:
    """A ``halt_on_exhaustion`` gate returns early after its last retry fails.

    The downstream sentinel must never run, the failed result must carry the
    structured error, and ``_dispatch_after`` must fire exactly once on the
    halt path so observers (e.g. PipelineHistoryHook) record the failure.
    """
    call_count = {"n": 0}

    def _always_fail(ctx: dict[str, Any]) -> dict[str, Any]:
        call_count["n"] += 1
        return {
            "passed": False,
            "gate": "G0",
            "error": "unsourced number '30%'",
            "modified_content": "rewritten copy",
        }

    sentinel_calls = {"n": 0}

    def _sentinel(ctx: dict[str, Any]) -> dict[str, Any]:
        sentinel_calls["n"] += 1
        return {"passed": True, "gate": "G99"}

    gate = _HaltingFakeGate("G0", "retry", _always_fail)
    sentinel = _FakeGate("G99", "stop", _sentinel)
    hook = _AfterRecorder()
    engine = GateEngine(
        [gate, sentinel],  # type: ignore[arg-type]  # pyright: ignore[reportArgumentType]
        hooks=[hook],  # type: ignore[arg-type]  # duck-typed observer matches GateHook
        max_quality_retries=5,  # ignored — the gate caps itself at 1
        max_regenerations=0,
    )

    ok, results = engine.run({"topic": "test"})

    assert ok is False
    assert [r["gate"] for r in results] == ["G0"]
    assert sentinel_calls["n"] == 0
    assert call_count["n"] == 2
    assert results[0]["quality_retry_count"] == 1
    # Exactly one after_gate dispatch on the halt path, carrying the failure.
    assert len(hook.after_calls) == 1
    hook_gate, hook_result = hook.after_calls[0]
    assert hook_gate == "G0"
    assert hook_result["passed"] is False
    assert hook_result["error"] == "unsourced number '30%'"


def test_gates_without_retry_knobs_keep_engine_defaults() -> None:
    """Gates that never set the new ClassVars are unaffected (backward compat).

    The defaults on ``BaseGate`` are ``max_quality_retries=None`` and
    ``halt_on_exhaustion=False``; a plain retry gate therefore consumes the
    engine default budget and the pipeline continues after exhaustion.
    """
    from automedia.gates.base import BaseGate

    assert BaseGate.max_quality_retries is None
    assert BaseGate.halt_on_exhaustion is False

    call_count = {"n": 0}

    def _always_fail(ctx: dict[str, Any]) -> dict[str, Any]:
        call_count["n"] += 1
        return {"passed": False, "gate": "G0", "error": "always fails"}

    gate = _FakeGate("G0", "retry", _always_fail)
    trailing = _FakeGate("G1", "stop", lambda ctx: {"passed": True, "gate": "G1"})
    engine = GateEngine([gate, trailing], max_quality_retries=2, max_regenerations=0)  # type: ignore[arg-type]  # pyright: ignore[reportArgumentType]

    ok, results = engine.run({"topic": "test"})

    assert ok is False  # the retry gate never passed
    assert results[0]["quality_retry_count"] == 2
    assert call_count["n"] == 3
    assert [r["gate"] for r in results] == ["G0", "G1"]


# ---------------------------------------------------------------------------
# (h) Quality retry with level 2 handler — delegates
# ---------------------------------------------------------------------------


def test_quality_retry_delegates_to_level2_handler() -> None:
    call_count: dict[str, int] = {"n": 0}
    level2_called: dict[str, bool] = {"called": False}

    def _always_fail(ctx: dict[str, Any]) -> dict[str, Any]:
        call_count["n"] += 1
        return {"passed": False, "gate": "G0", "error": "always fails"}

    def _level2_handler(
        **kwargs: object,
    ) -> tuple[bool, list[dict[str, Any]]]:
        level2_called["called"] = True
        return False, []

    gate = _FakeGate("G0", "retry", _always_fail)
    # Include CW so level 2 handler does not crash looking for it
    cw_gate = _FakeGate("CW", "stop", lambda ctx: {"passed": True, "gate": "CW"})
    engine = GateEngine([cw_gate, gate], max_quality_retries=2, max_regenerations=0)

    ctx: dict[str, Any] = {"topic": "test", "_level2_handler": _level2_handler}
    ok, _results = engine.run(ctx)

    assert ok is False
    assert call_count["n"] == 3
    assert level2_called["called"] is True


# ---------------------------------------------------------------------------
# (i) Quality retry count in gate_context
# ---------------------------------------------------------------------------


def test_quality_retry_tracks_count_in_context() -> None:
    call_count: dict[str, int] = {"n": 0}
    captured_counts: list[int] = []

    def _tracking_execute(ctx: dict[str, Any]) -> dict[str, Any]:
        call_count["n"] += 1
        captured_counts.append(ctx.get("_quality_retry_count", -1))
        if call_count["n"] < 3:
            return {"passed": False, "gate": "G0", "error": "fail"}
        return {"passed": True, "gate": "G0"}

    gate = _FakeGate("G0", "retry", _tracking_execute)
    engine = GateEngine([gate], max_quality_retries=3)

    engine.run({"topic": "test"})

    assert captured_counts == [0, 1, 2]
    assert call_count["n"] == 3


# =========================================================================
# Level 2: content regeneration
# =========================================================================

# ---------------------------------------------------------------------------
# (j) Regeneration triggers after quality retries exhausted
# ---------------------------------------------------------------------------


def test_level2_regeneration_triggers_after_quality_exhausted() -> None:
    """Level 2 regeneration re-runs CW after level 1 quality retries exhausted.

    CW is re-executed once for the regeneration pass, and the downstream
    gate (which initially failed) passes on the second attempt.
    """
    cw_count: dict[str, int] = {"n": 0}
    g0_count: dict[str, int] = {"n": 0}

    def _cw(ctx: dict[str, Any]) -> dict[str, Any]:
        cw_count["n"] += 1
        ctx["content"] = f"regenerated content v{cw_count['n']}"
        return {"passed": True, "gate": "CW"}

    def _g0(ctx: dict[str, Any]) -> dict[str, Any]:
        g0_count["n"] += 1
        if g0_count["n"] <= 1:
            return {"passed": False, "gate": "G0", "error": "quality fail"}
        return {"passed": True, "gate": "G0"}

    cw_gate = _FakeGate("CW", "stop", _cw)
    g0_gate = _FakeGate("G0", "retry", _g0)
    engine = GateEngine(
        [cw_gate, g0_gate],
        max_quality_retries=0,
        max_regenerations=2,
    )

    ok, results = engine.run({"topic": "test"})

    assert ok is True
    # CW: initial + 1 regeneration
    assert cw_count["n"] == 2
    # G0: initial (fail) + regeneration pass
    assert g0_count["n"] == 2
    assert len(results) == 2
    assert results[0]["passed"] is True
    assert results[0]["gate"] == "CW"
    assert results[1]["passed"] is True
    assert results[1]["gate"] == "G0"


# ---------------------------------------------------------------------------
# (k) Regeneration count tracks across multiple regenerations
# ---------------------------------------------------------------------------


def test_level2_regeneration_count_tracked_in_context() -> None:
    """_regeneration_count increments across multiple regeneration passes."""
    cw_count: dict[str, int] = {"n": 0}

    def _cw_always_pass(ctx: dict[str, Any]) -> dict[str, Any]:
        cw_count["n"] += 1
        ctx["content"] = f"v{cw_count['n']}"
        return {"passed": True, "gate": "CW"}

    def _g0_always_fail(ctx: dict[str, Any]) -> dict[str, Any]:
        return {"passed": False, "gate": "G0", "error": "still bad"}

    cw_gate = _FakeGate("CW", "stop", _cw_always_pass)
    g0_gate = _FakeGate("G0", "retry", _g0_always_fail)
    engine = GateEngine(
        [cw_gate, g0_gate],
        max_quality_retries=0,
        max_regenerations=2,
    )

    ctx: dict[str, Any] = {"topic": "test"}
    ok, _results = engine.run(ctx)

    assert ok is False
    # CW: initial + 2 regenerations = 3
    assert cw_count["n"] == 3
    # After 2 regenerations exhausted
    assert ctx.get("_regeneration_count") == 2
    # failure_feedback should contain info about the last failure
    fb = ctx.get("failure_feedback")
    assert fb is not None
    assert fb["failed_gate"] == "G0"
    assert fb["error"] == "still bad"


# ---------------------------------------------------------------------------
# (l) Max regenerations exhausted sets _level2_exhausted flag
# ---------------------------------------------------------------------------


def test_level2_max_regenerations_sets_exhausted_flag() -> None:
    """After max_regenerations attempts, _level2_exhausted is True."""
    cw_gate = _FakeGate(
        "CW",
        "stop",
        lambda ctx: {"passed": True, "gate": "CW"},
    )
    g0_gate = _FakeGate(
        "G0",
        "retry",
        lambda ctx: {"passed": False, "gate": "G0", "error": "fails always"},
    )
    engine = GateEngine(
        [cw_gate, g0_gate],
        max_quality_retries=0,
        max_regenerations=2,
    )

    ctx: dict[str, Any] = {"topic": "test"}
    ok, results = engine.run(ctx)

    assert ok is False
    assert ctx.get("_level2_exhausted") is True
    assert ctx.get("_regeneration_count") == 2
    assert len(results) >= 1
    # Final result should still show the failure
    assert results[-1]["passed"] is False


# ---------------------------------------------------------------------------
# (m) Regeneration re-runs all gates from CW onward (not just failed gate)
# ---------------------------------------------------------------------------


def test_level2_regeneration_runs_all_gates_from_cw() -> None:
    """All gates from CW are re-run during regeneration, not just the failed one."""
    gate_calls: dict[str, int] = {"CW": 0, "G0": 0, "G1": 0}

    def _cw(ctx: dict[str, Any]) -> dict[str, Any]:
        gate_calls["CW"] += 1
        ctx["content"] = f"v{gate_calls['CW']}"
        return {"passed": True, "gate": "CW"}

    def _g0(ctx: dict[str, Any]) -> dict[str, Any]:
        gate_calls["G0"] += 1
        # Always fail — triggers regeneration
        return {"passed": False, "gate": "G0", "error": "bad g0"}

    def _g1(ctx: dict[str, Any]) -> dict[str, Any]:
        gate_calls["G1"] += 1
        return {"passed": True, "gate": "G1"}

    cw = _FakeGate("CW", "stop", _cw)
    g0 = _FakeGate("G0", "retry", _g0)
    g1 = _FakeGate("G1", "stop", _g1)

    engine = GateEngine(
        [cw, g0, g1],
        max_quality_retries=0,
        max_regenerations=1,
    )

    ctx: dict[str, Any] = {"topic": "test"}
    ok, results = engine.run(ctx)

    assert ok is False
    # CW: initial + 1 regeneration = 2
    assert gate_calls["CW"] == 2
    # G0: initial + regeneration = 2
    assert gate_calls["G0"] == 2
    # G1: runs once in the regeneration sub-engine (exhausted before outer)
    assert gate_calls["G1"] == 1
    assert len(results) >= 2
    assert results[-1]["gate"] == "G1"


# =========================================================================
# Level 3: Human escalation via H0 (Task 20)
# =========================================================================


# ---------------------------------------------------------------------------
# (n) Level 2 exhaustion populates _escalated_gates
# ---------------------------------------------------------------------------


def test_level2_exhaustion_populates_escalated_gates() -> None:
    """When level 2 regeneration budget exhausted, _escalated_gates
    is populated with the failed gate name, error, and regen count."""
    cw_gate = _FakeGate(
        "CW",
        "stop",
        lambda ctx: {"passed": True, "gate": "CW"},
    )
    g0_gate = _FakeGate(
        "G0",
        "retry",
        lambda ctx: {"passed": False, "gate": "G0", "error": "persistent failure"},
    )

    engine = GateEngine(
        [cw_gate, g0_gate],
        max_quality_retries=0,
        max_regenerations=2,
    )

    ctx: dict[str, Any] = {"topic": "test"}
    ok, _results = engine.run(ctx)

    assert ok is False
    assert ctx.get("_level2_exhausted") is True
    assert ctx.get("_regeneration_count") == 2

    escalated = ctx.get("_escalated_gates", [])
    assert len(escalated) == 1
    entry = escalated[0]
    assert entry["gate_name"] == "G0"
    assert entry["error"] == "persistent failure"
    assert entry["regeneration_count"] == 2


# ---------------------------------------------------------------------------
# (o) Level 2 escalation flows to H0 gate
# ---------------------------------------------------------------------------


def test_level2_escalation_flows_to_h0_gate() -> None:
    """Full 3-level chain: quality failure → level 1 retries → level 2
    regeneration → level 2 exhausted → H0 gate receives escalated info.

    This simulates a real pipeline where CW writes, G0 fails persistently
    through all recovery levels, and H0 catches the escalation.
    """
    import threading

    g0_call_count: dict[str, int] = {"n": 0}

    def _cw(ctx: dict[str, Any]) -> dict[str, Any]:
        ctx["content"] = "test content"
        return {"passed": True, "gate": "CW"}

    def _g0_always_fail(ctx: dict[str, Any]) -> dict[str, Any]:
        g0_call_count["n"] += 1
        return {"passed": False, "gate": "G0", "error": "always bad"}

    cw_gate = _FakeGate("CW", "stop", _cw)
    g0_gate = _FakeGate("G0", "retry", _g0_always_fail)
    h0_gate = H0HumanReviewGate()

    engine = GateEngine(
        [cw_gate, g0_gate, h0_gate],
        max_quality_retries=1,  # Allow 1 level 1 retry per gate pass
        max_regenerations=2,  # Allow 2 regeneration attempts
    )
    progress = PipelineProgress(project_id="escalation-test")

    # Auto-approve HITL after a short delay
    def _auto_approve() -> None:
        import time

        time.sleep(0.2)
        progress.approve_hitl()

    timer = threading.Timer(0.05, _auto_approve)
    timer.start()
    ok, results = engine.run(
        {"topic": "test", "skip_review": False},
        progress=progress,
    )
    timer.cancel()

    # After exhausting 2 regenerations, G0 still fails.  H0 still receives the
    # escalation and records the human approval, but exhaustion itself is now an
    # explicit failure (#761): an approved H0 does not override it — turning H0
    # into a real escalation channel needs an owner decision.
    assert ok is False
    assert any(r.get("gate") == "level2_exhausted" for r in results)

    # H0 result should contain escalated_gates with G0 failure info
    h0_result = next(r for r in results if r.get("gate") == "H0")
    assert h0_result["status"] == "awaiting_hitl"
    assert h0_result["_hitl_approved"] is True

    escalated: list[dict[str, Any]] | None = h0_result.get("escalated_gates")
    assert escalated is not None, "H0 result should contain escalated_gates"
    assert len(escalated) >= 1

    entry = escalated[0]
    assert entry["gate_name"] == "G0"
    assert "error" in entry
    assert "regeneration_count" in entry

    # Verify the regen count matches max
    assert entry["regeneration_count"] == 2


# ---------------------------------------------------------------------------
# (f) modified_content application before each quality retry (todo 7)
# ---------------------------------------------------------------------------

_CONTENT_GATES_WITH_REWRITE = frozenset({"G0", "G1", "G2"})
"""Content gates allowed to apply ``modified_content`` into the main flow.

Mirrors ``gate_engine._CONTENT_GATES_WITH_REWRITE``: the ``failure_mode="retry"``
copy gates that emit ``modified_content`` on failing attempts.  An explicit
allowlist guards the main content flow against clobbering from D-gate/P-gate
style rewrites that should never touch the master draft.
"""


def _read_draft(draft_dir: Path) -> str:
    """Read the single draft file from a ``01_content/drafts`` directory."""
    paths = sorted(draft_dir.glob("*.md"))
    assert len(paths) == 1, f"expected exactly one draft, found {paths}"
    return paths[0].read_text(encoding="utf-8")


def test_quality_retry_applies_modified_content_and_persists_draft(tmp_path: Path) -> None:
    """REAL G1-like retry flow: first execute returns passed=False +
    modified_content, retry returns passed=True.  The retry must evaluate the
    IMPROVED text, the applied rewrite must land on the draft file on disk,
    and gate_context["content"] must carry it forward to downstream gates.
    """
    draft_dir = tmp_path / "01_content" / "drafts"
    draft_dir.mkdir(parents=True)
    draft_file = draft_dir / "20260101_000000_draft.md"
    draft_file.write_text("ORIGINAL", encoding="utf-8")

    seen_content: list[str] = []

    def _g1_like(ctx: dict[str, Any]) -> dict[str, Any]:
        seen_content.append(ctx["content"])
        if len(seen_content) == 1:
            return {
                "passed": False,
                "gate": "G1",
                "error": "AI patterns detected",
                "modified_content": "MODIFIED",
            }
        return {"passed": True, "gate": "G1"}

    gate = _FakeGate("G1", "retry", _g1_like)
    engine = GateEngine([gate], max_quality_retries=3)
    gate_context: dict[str, Any] = {
        "topic": "test",
        "content": "ORIGINAL",
        "project_dir": str(tmp_path),
        "output_files": [{"type": "article", "path": str(draft_file), "md5": ""}],
    }

    ok, results = engine.run(gate_context)

    assert ok is True
    assert results[0]["passed"] is True
    # The retry consumed the improved text, not the original.
    assert seen_content == ["ORIGINAL", "MODIFIED"]
    # Context carries the applied rewrite forward to downstream gates.
    assert gate_context["content"] == "MODIFIED"
    # The applied change is persisted to the current draft file on disk.
    assert _read_draft(draft_dir) == "MODIFIED"


def test_retry_pass_without_modified_content_leaves_content_untouched(tmp_path: Path) -> None:
    """A gate returning passed=True WITHOUT modified_content must leave the
    content and draft exactly as they were (no spurious rewrite)."""
    draft_dir = tmp_path / "01_content" / "drafts"
    draft_dir.mkdir(parents=True)
    draft_file = draft_dir / "20260101_000000_draft.md"
    draft_file.write_text("ORIGINAL", encoding="utf-8")

    def _gate(ctx: dict[str, Any]) -> dict[str, Any]:
        ctx["content"] = "ORIGINAL"
        return {"passed": True, "gate": "G1"}

    gate = _FakeGate("G1", "retry", _gate)
    engine = GateEngine([gate])
    gate_context: dict[str, Any] = {
        "topic": "test",
        "content": "ORIGINAL",
        "project_dir": str(tmp_path),
        "output_files": [{"type": "article", "path": str(draft_file), "md5": ""}],
    }

    ok, _ = engine.run(gate_context)

    assert ok is True
    assert gate_context["content"] == "ORIGINAL"
    assert _read_draft(draft_dir) == "ORIGINAL"


def test_quality_retry_non_content_gate_rewrite_not_applied(tmp_path: Path) -> None:
    """Clobber guard: a non-content gate (e.g. a D-gate style rewrite) whose
    failing result carries modified_content must NOT have it applied into the
    main content flow — standalone platform rewrites must not touch the
    master draft."""
    draft_dir = tmp_path / "01_content" / "drafts"
    draft_dir.mkdir(parents=True)
    draft_file = draft_dir / "20260101_000000_draft.md"
    draft_file.write_text("ORIGINAL", encoding="utf-8")

    seen_content: list[str] = []

    def _d_gate_like(ctx: dict[str, Any]) -> dict[str, Any]:
        seen_content.append(ctx["content"])
        if len(seen_content) == 1:
            return {
                "passed": False,
                "gate": "D1",
                "error": "platform format mismatch",
                "modified_content": "PLATFORM REWRITE",
            }
        return {"passed": True, "gate": "D1"}

    gate = _FakeGate("D1", "retry", _d_gate_like)
    engine = GateEngine([gate], max_quality_retries=3)
    gate_context: dict[str, Any] = {
        "topic": "test",
        "content": "ORIGINAL",
        "project_dir": str(tmp_path),
        "output_files": [{"type": "article", "path": str(draft_file), "md5": ""}],
    }

    ok, _ = engine.run(gate_context)

    assert ok is True
    # The rewrite was never applied: the retry still sees the original text
    # and the draft on disk is untouched.
    assert seen_content == ["ORIGINAL", "ORIGINAL"]
    assert gate_context["content"] == "ORIGINAL"
    assert _read_draft(draft_dir) == "ORIGINAL"


def test_retries_exhausted_failed_attempt_not_applied(tmp_path: Path) -> None:
    """A gate that keeps failing through all retries must NOT get its failed
    attempt's modified_content applied as final content — retries exhausted →
    pipeline fails exactly as before, no partial write to context or draft."""
    draft_dir = tmp_path / "01_content" / "drafts"
    draft_dir.mkdir(parents=True)
    draft_file = draft_dir / "20260101_000000_draft.md"
    draft_file.write_text("ORIGINAL", encoding="utf-8")

    def _g1_always_fail(ctx: dict[str, Any]) -> dict[str, Any]:
        return {
            "passed": False,
            "gate": "G1",
            "error": "AI patterns detected",
            "modified_content": "FAILED REWRITE",
        }

    gate = _FakeGate("G1", "retry", _g1_always_fail)
    engine = GateEngine([gate], max_quality_retries=2)
    gate_context: dict[str, Any] = {
        "topic": "test",
        "content": "ORIGINAL",
        "project_dir": str(tmp_path),
        "output_files": [{"type": "article", "path": str(draft_file), "md5": ""}],
    }

    ok, results = engine.run(gate_context)

    assert ok is False
    assert results[0]["passed"] is False
    # No partial write: the failed attempt's rewrite never lands.
    assert gate_context["content"] == "ORIGINAL"
    assert _read_draft(draft_dir) == "ORIGINAL"


# =========================================================================
# Gate diff records under .automedia/gate_diffs/ (todo 8)
# =========================================================================


def _read_diff_records(diffs_dir: Path) -> list[dict[str, Any]]:
    """Load every JSON diff record from a ``.automedia/gate_diffs`` dir."""
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(diffs_dir.glob("*.json"))]


def test_diff_record_written_on_apply(tmp_path: Path) -> None:
    """Todo-7 real flow + diff capture: the failing attempt's rewrite is
    recorded to ``<project_dir>/.automedia/gate_diffs/`` BEFORE the retry
    consumes it — before=ORIGINAL, after=MODIFIED, applied=True, and the
    per-check reasons from the failing result."""
    draft_dir = tmp_path / "01_content" / "drafts"
    draft_dir.mkdir(parents=True)
    draft_file = draft_dir / "20260101_000000_draft.md"
    draft_file.write_text("ORIGINAL", encoding="utf-8")

    seen_content: list[str] = []

    def _g1_like(ctx: dict[str, Any]) -> dict[str, Any]:
        seen_content.append(ctx["content"])
        if len(seen_content) == 1:
            return {
                "passed": False,
                "gate": "G1",
                "error": "AI patterns detected",
                "checks": [
                    {"name": "passive_voice", "passed": False, "detail": "3 passive verbs"},
                    {"name": "jargon_density", "passed": True, "detail": "ok"},
                ],
                "modified_content": "MODIFIED",
            }
        return {"passed": True, "gate": "G1"}

    gate = _FakeGate("G1", "retry", _g1_like)
    engine = GateEngine([gate], max_quality_retries=3)
    gate_context: dict[str, Any] = {
        "topic": "test",
        "content": "ORIGINAL",
        "project_dir": str(tmp_path),
        "output_files": [{"type": "article", "path": str(draft_file), "md5": ""}],
    }

    ok, _ = engine.run(gate_context)

    assert ok is True
    assert seen_content == ["ORIGINAL", "MODIFIED"]

    diffs_dir = tmp_path / ".automedia" / "gate_diffs"
    records = _read_diff_records(diffs_dir)
    assert len(records) == 1
    rec = records[0]
    assert rec["gate"] == "G1"
    assert rec["before"] == "ORIGINAL"
    assert rec["after"] == "MODIFIED"
    assert rec["applied"] is True
    assert rec["reasons"] == [
        {"name": "passive_voice", "passed": False, "detail": "3 passive verbs"},
        {"name": "jargon_density", "passed": True, "detail": "ok"},
    ]
    assert rec["error"] == "AI patterns detected"
    assert rec["truncated"] is False
    # A run timestamp must be present; texts only, no unified diff stored.
    assert rec.get("timestamp")
    assert "diff" not in rec and "unified_diff" not in rec
    # File name pattern: <gate>_<seq>.json
    assert diffs_dir.glob("G1_1.json")


def test_diff_record_applied_false_when_retries_exhausted(tmp_path: Path) -> None:
    """A gate that keeps failing through all retries still records its LAST
    failing attempt's rewrite with applied=False (after rollback), so the
    director sees what would have changed — while the content flow keeps the
    original text (no partial write)."""
    draft_dir = tmp_path / "01_content" / "drafts"
    draft_dir.mkdir(parents=True)
    draft_file = draft_dir / "20260101_000000_draft.md"
    draft_file.write_text("ORIGINAL", encoding="utf-8")

    def _g1_always_fail(ctx: dict[str, Any]) -> dict[str, Any]:
        return {
            "passed": False,
            "gate": "G1",
            "error": "AI patterns detected",
            "checks": [{"name": "ai_taste", "passed": False, "detail": "still robotic"}],
            "modified_content": "FAILED REWRITE",
        }

    gate = _FakeGate("G1", "retry", _g1_always_fail)
    engine = GateEngine([gate], max_quality_retries=2)
    gate_context: dict[str, Any] = {
        "topic": "test",
        "content": "ORIGINAL",
        "project_dir": str(tmp_path),
        "output_files": [{"type": "article", "path": str(draft_file), "md5": ""}],
    }

    ok, _ = engine.run(gate_context)

    assert ok is False
    # Content flow unchanged (todo-7 semantics preserved).
    assert gate_context["content"] == "ORIGINAL"
    assert _read_draft(draft_dir) == "ORIGINAL"

    diffs_dir = tmp_path / ".automedia" / "gate_diffs"
    records = _read_diff_records(diffs_dir)
    # In-loop applies (attempt 1, 2) each recorded applied=True; the final
    # failing attempt — never applied — is recorded once with applied=False.
    assert len(records) == 3
    assert [r["applied"] for r in records] == [True, True, False]
    last = records[-1]
    assert last["gate"] == "G1"
    assert last["after"] == "FAILED REWRITE"
    assert last["applied"] is False
    assert last["reasons"] == [{"name": "ai_taste", "passed": False, "detail": "still robotic"}]


def test_diff_record_not_written_for_non_content_gate(tmp_path: Path) -> None:
    """Clobber guard: a non-content gate (D1-style) with modified_content on a
    failing attempt produces NO diff record — diff capture follows the same
    allowlist as the todo-7 apply logic."""
    draft_dir = tmp_path / "01_content" / "drafts"
    draft_dir.mkdir(parents=True)
    draft_file = draft_dir / "20260101_000000_draft.md"
    draft_file.write_text("ORIGINAL", encoding="utf-8")

    seen_content: list[str] = []

    def _d_gate_like(ctx: dict[str, Any]) -> dict[str, Any]:
        seen_content.append(ctx["content"])
        if len(seen_content) == 1:
            return {
                "passed": False,
                "gate": "D1",
                "error": "platform format mismatch",
                "modified_content": "PLATFORM REWRITE",
            }
        return {"passed": True, "gate": "D1"}

    gate = _FakeGate("D1", "retry", _d_gate_like)
    engine = GateEngine([gate], max_quality_retries=3)
    gate_context: dict[str, Any] = {
        "topic": "test",
        "content": "ORIGINAL",
        "project_dir": str(tmp_path),
        "output_files": [{"type": "article", "path": str(draft_file), "md5": ""}],
    }

    ok, _ = engine.run(gate_context)

    assert ok is True
    assert seen_content == ["ORIGINAL", "ORIGINAL"]
    diffs_dir = tmp_path / ".automedia" / "gate_diffs"
    assert not diffs_dir.exists(), "non-content gate must not produce diff records"


def test_diff_write_failure_does_not_break_pipeline(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An exception during diff-record writing must never fail the pipeline —
    the apply/rollback flow proceeds exactly as without diff capture."""
    draft_dir = tmp_path / "01_content" / "drafts"
    draft_dir.mkdir(parents=True)
    draft_file = draft_dir / "20260101_000000_draft.md"
    draft_file.write_text("ORIGINAL", encoding="utf-8")

    seen_content: list[str] = []

    def _g1_like(ctx: dict[str, Any]) -> dict[str, Any]:
        seen_content.append(ctx["content"])
        if len(seen_content) == 1:
            return {
                "passed": False,
                "gate": "G1",
                "error": "AI patterns detected",
                "modified_content": "MODIFIED",
            }
        return {"passed": True, "gate": "G1"}

    gate = _FakeGate("G1", "retry", _g1_like)
    engine = GateEngine([gate], max_quality_retries=3)
    gate_context: dict[str, Any] = {
        "topic": "test",
        "content": "ORIGINAL",
        "project_dir": str(tmp_path),
        "output_files": [{"type": "article", "path": str(draft_file), "md5": ""}],
    }

    def _explode(*args: object, **kwargs: object) -> None:
        raise OSError("disk on fire")

    monkeypatch.setattr(engine, "_write_gate_diff_record", _explode)

    ok, results = engine.run(gate_context)

    # The pipeline completed the apply + retry flow despite the diff failure.
    assert ok is True
    assert results[0]["passed"] is True
    assert seen_content == ["ORIGINAL", "MODIFIED"]
    assert gate_context["content"] == "MODIFIED"
    assert _read_draft(draft_dir) == "MODIFIED"


def test_diff_record_truncated_when_enormous(tmp_path: Path) -> None:
    """A rewrite larger than the per-diff cap is stored truncated with
    ``truncated: true`` and a warning — never fails the pipeline."""
    draft_dir = tmp_path / "01_content" / "drafts"
    draft_dir.mkdir(parents=True)
    draft_file = draft_dir / "20260101_000000_draft.md"
    draft_file.write_text("ORIGINAL", encoding="utf-8")

    big_rewrite = "X" * 400_000
    seen_content: list[str] = []

    def _g1_like(ctx: dict[str, Any]) -> dict[str, Any]:
        seen_content.append(ctx["content"])
        if len(seen_content) == 1:
            return {
                "passed": False,
                "gate": "G1",
                "error": "AI patterns detected",
                "modified_content": big_rewrite,
            }
        return {"passed": True, "gate": "G1"}

    gate = _FakeGate("G1", "retry", _g1_like)
    engine = GateEngine([gate], max_quality_retries=3)
    gate_context: dict[str, Any] = {
        "topic": "test",
        "content": "ORIGINAL",
        "project_dir": str(tmp_path),
        "output_files": [{"type": "article", "path": str(draft_file), "md5": ""}],
    }

    with capture_logs() as cap:
        ok, _ = engine.run(gate_context)

    assert ok is True
    diffs_dir = tmp_path / ".automedia" / "gate_diffs"
    records = _read_diff_records(diffs_dir)
    assert len(records) == 1
    rec = records[0]
    assert rec["truncated"] is True
    assert len(rec["after"]) < len(big_rewrite)
    # before content is small, must not be truncated away
    assert rec["before"] == "ORIGINAL"
    truncated_logs = [e for e in cap if e.get("event") == "gate.diff_record.truncated"]
    assert len(truncated_logs) == 1


# =========================================================================
# H0 reject-halt semantics (productization-roadmap todo 9, Part A)
# =========================================================================


def _downstream_probe() -> _FakeGate:
    """A stop gate that fails the run if it ever executes."""

    def _must_not_run(ctx: dict[str, Any]) -> dict[str, Any]:
        raise AssertionError("downstream gate must not execute after H0 reject")

    return _FakeGate("L1", "stop", _must_not_run)


def test_h0_reject_halts_pipeline_and_skips_downstream() -> None:
    """Oracle BLOCKING #2 regression: after reject_hitl() the H0 gate must
    NOT pass — the engine converts ``_hitl_approved=False`` into a stop
    failure so the run returns FAILED and no downstream gate executes."""
    import threading

    h0 = H0HumanReviewGate()
    downstream = _downstream_probe()
    engine = GateEngine([h0, downstream])
    progress = PipelineProgress(project_id="h0-reject-test")

    def _reject_later() -> None:
        import time

        time.sleep(0.05)
        progress.reject_hitl()

    timer = threading.Timer(0.01, _reject_later)
    timer.start()
    try:
        ok, results = engine.run({"topic": "test", "skip_review": False}, progress=progress)
    finally:
        timer.cancel()

    # Engine-observable outcome: the run FAILS (not a rejected:true echo).
    assert ok is False
    # H0 is the last recorded gate; the downstream gate never executed.
    assert [r.get("gate") for r in results] == ["H0"]
    # The H0 result is a genuine stop-failure outcome.
    h0_result = results[0]
    assert h0_result["passed"] is False
    assert h0_result.get("_hitl_approved") is False
    assert "rejected by human review" in h0_result.get("error", "")
    # Progress reflects the failed gate.
    data = progress.get_progress()
    assert any(e["status"] == "failed" and e["gate_name"] == "H0" for e in data["events"])


def test_h0_reject_in_quality_retry_path_halts() -> None:
    """The same reject-halt semantics apply at the quality-retry HITL wait
    site (the second ``_hitl_approved`` write): a gate that re-enters
    awaiting_hitl during a retry and gets rejected halts the pipeline —
    level-2 regeneration must NOT consume the rejection."""
    import threading

    calls: dict[str, int] = {"n": 0}

    def _h0_like(ctx: dict[str, Any]) -> dict[str, Any]:
        calls["n"] += 1
        # First attempt fails plain (drives the quality-retry branch); the
        # retry re-enters awaiting_hitl and is rejected.
        if calls["n"] == 1:
            return {"passed": False, "gate": "H0", "error": "needs human review"}
        return {
            "passed": True,
            "gate": "H0",
            "status": "awaiting_hitl",
            "timeout_s": 10,
        }

    h0 = _FakeGate("H0", "retry", _h0_like)
    downstream = _downstream_probe()
    engine = GateEngine([h0, downstream], max_quality_retries=3, max_regenerations=2)
    progress = PipelineProgress(project_id="h0-reject-retry-test")

    def _reject_later() -> None:
        import time

        time.sleep(0.05)
        progress.reject_hitl()

    timer = threading.Timer(0.01, _reject_later)
    timer.start()
    try:
        ok, results = engine.run({"topic": "test"}, progress=progress)
    finally:
        timer.cancel()

    assert ok is False
    assert [r.get("gate") for r in results] == ["H0"]
    assert results[-1]["passed"] is False
    assert results[-1].get("_hitl_approved") is False
    assert "rejected by human review" in results[-1].get("error", "")


def test_h0_timeout_auto_approve_still_passes() -> None:
    """Timeout auto-approve is untouched: ``_hitl_approved=True`` keeps the
    gate passing (guards the fix against over-broad rejection)."""
    import threading

    h0 = H0HumanReviewGate()
    downstream = _FakeGate("L1", "stop", lambda ctx: {"passed": True, "gate": "L1"})
    engine = GateEngine([h0, downstream])
    progress = PipelineProgress(project_id="h0-approve-test")

    def _approve_later() -> None:
        import time

        time.sleep(0.05)
        progress.approve_hitl()

    timer = threading.Timer(0.01, _approve_later)
    timer.start()
    try:
        ok, results = engine.run({"topic": "test", "skip_review": False}, progress=progress)
    finally:
        timer.cancel()

    assert ok is True
    assert [r.get("gate") for r in results] == ["H0", "L1"]
    assert results[0].get("_hitl_approved") is True


# ---------------------------------------------------------------------------
# (g3) #626 — continue_on_exhaustion keeps downstream gates in the report
# ---------------------------------------------------------------------------


class _ContinuingFakeGate(_FakeGate):
    """Fake gate that records failure and lets the run continue (#626)."""

    max_quality_retries = 1
    continue_on_exhaustion = True


class _DependentFakeGate(_FakeGate):
    """Fake gate that cannot judge without its declared upstream."""

    requires_upstream = ("G0",)


def test_continue_on_exhaustion_runs_downstream_gates() -> None:
    """A failed G0 must not erase G1 from the report (#626 C)."""
    call_count = {"n": 0}

    def _always_fail(ctx: dict[str, Any]) -> dict[str, Any]:
        call_count["n"] += 1
        return {"passed": False, "gate": "G0", "error": "questionable claim"}

    downstream_calls = {"n": 0}

    def _downstream(ctx: dict[str, Any]) -> dict[str, Any]:
        downstream_calls["n"] += 1
        return {"passed": True, "gate": "G1"}

    gate = _ContinuingFakeGate("G0", "retry", _always_fail)
    downstream = _FakeGate("G1", "stop", _downstream)
    engine = GateEngine(
        [gate, downstream],  # type: ignore[arg-type]  # duck-typed gate stub
        max_quality_retries=5,  # ignored — the gate caps itself at 1
        max_regenerations=0,
    )

    ok, results = engine.run({"topic": "test"})

    assert ok is False
    assert [r["gate"] for r in results] == ["G0", "G1"]
    assert results[0]["passed"] is False
    assert results[0]["quality_retry_count"] == 1
    assert results[1]["passed"] is True
    assert call_count["n"] == 2  # initial attempt + one quality retry
    assert downstream_calls["n"] == 1


def test_failed_upstream_is_recorded_as_skipped_not_silently_dropped() -> None:
    """A gate that declares an upstream dependency is a first-class skip."""

    def _always_fail(ctx: dict[str, Any]) -> dict[str, Any]:
        return {"passed": False, "gate": "G0", "error": "questionable claim"}

    gate = _ContinuingFakeGate("G0", "retry", _always_fail)
    dependent = _DependentFakeGate("G1", "stop", lambda ctx: {"passed": True, "gate": "G1"})
    engine = GateEngine(
        [gate, dependent],  # type: ignore[arg-type]  # duck-typed gate stub
        max_quality_retries=1,
        max_regenerations=0,
    )

    ok, results = engine.run({"topic": "test"})

    assert ok is False
    assert [r["gate"] for r in results] == ["G0", "G1"]
    skipped = results[1]
    assert skipped["passed"] is True
    assert skipped["status"] == "skipped"
    assert skipped["skip_reason"] == "skipped:upstream-g0"
    assert "G0" in skipped["reason"]


# ---------------------------------------------------------------------------
# Soft watchdog (issue #733): opt-in per-gate wall-clock bound
# ---------------------------------------------------------------------------


def _releasable_hang() -> tuple[Any, threading.Event]:
    """Return a gate fn that blocks past any watchdog bound + its release."""
    release = threading.Event()

    def _blocked(_ctx: dict[str, Any]) -> dict[str, Any]:
        # Event-based so the abandoned worker exits promptly at teardown
        # (executor threads are joined at interpreter exit).
        release.wait(timeout=30)
        return {"passed": True, "gate": "hung"}

    return _blocked, release


def test_soft_timeout_fails_gate_and_continues_on_retry_mode() -> None:
    blocked, release = _releasable_hang()
    hung = _FakeGate("G1", "retry", blocked)
    after = _FakeGate("G2", "stop", lambda ctx: {"passed": True, "gate": "G2"})
    engine = GateEngine(
        [hung, after],  # type: ignore[arg-type]  # duck-typed gate stub
        gate_timeout_s=0.5,
    )
    try:
        start = time.monotonic()
        ok, results = engine.run({})
        elapsed = time.monotonic() - start
    finally:
        release.set()

    assert ok is False
    assert elapsed < 10, "the watchdog must bound the gate, not wait it out"
    assert results[0]["passed"] is False
    assert results[0]["soft_timeout"] is True
    assert results[0]["non_retryable"] is True
    assert "soft timeout" in results[0]["error"]
    # failure_mode="retry" → the engine proceeds to the next gate.
    assert results[1]["passed"] is True


def test_soft_timeout_halts_on_stop_mode() -> None:
    blocked, release = _releasable_hang()
    hung = _FakeGate("CW", "stop", blocked)
    after = _FakeGate("G0", "retry", lambda ctx: {"passed": True, "gate": "G0"})
    engine = GateEngine(
        [hung, after],  # type: ignore[arg-type]  # duck-typed gate stub
        gate_timeout_s=0.5,
    )
    try:
        ok, results = engine.run({})
    finally:
        release.set()

    assert ok is False
    assert results[0]["soft_timeout"] is True
    # failure_mode="stop" → the pipeline halts; the next gate never ran.
    assert len(results) == 1


def test_soft_timeout_skips_quality_retry() -> None:
    release = threading.Event()
    calls = {"n": 0}

    def _hang_first_rerun_raises(_ctx: dict[str, Any]) -> dict[str, Any]:
        calls["n"] += 1
        if calls["n"] > 1:
            raise AssertionError("quality retry must never re-run a soft-timed-out gate")
        release.wait(timeout=30)
        return {"passed": True, "gate": "hung"}

    gate = _FakeGate("G1", "retry", _hang_first_rerun_raises)
    engine = GateEngine(
        [gate],  # type: ignore[arg-type]  # duck-typed gate stub
        max_quality_retries=3,
        gate_timeout_s=0.5,
    )
    try:
        ok, results = engine.run({})
    finally:
        release.set()

    assert ok is False
    assert calls["n"] == 1
    assert results[0]["soft_timeout"] is True


def test_zero_timeout_disables_watchdog_byte_identical_path() -> None:
    gate = _FakeGate("G0", "retry", lambda ctx: {"passed": True, "gate": "G0"})
    engine = GateEngine([gate], gate_timeout_s=0.0)
    ok, results = engine.run({})

    assert ok is True
    assert results[0]["passed"] is True
    assert "soft_timeout" not in results[0]
