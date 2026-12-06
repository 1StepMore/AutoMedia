"""Tests for GateEngine — sequential pipeline executor."""

from __future__ import annotations

import logging
from typing import Any

import pytest

from automedia.gates._context import GateContext
from automedia.gates.base import BaseGate
from automedia.hooks.protocol import GateObserver
from automedia.pipelines.gate_engine import (
    AssetInfo,
    GateEngine,
    GateLogEntry,
    Pipeline,
    PipelineProgress,
    PipelineResult,
)

# ---------------------------------------------------------------------------
# Helpers — lightweight gate stubs
# ---------------------------------------------------------------------------


class _PassGate(BaseGate):
    """Always passes."""

    _gate_name = "G85"
    _failure_mode = "stop"

    def execute(self, gate_context: dict[str, Any]) -> dict[str, Any]:
        return {"passed": True, "gate": self.gate_name}


class _FailStopGate(BaseGate):
    """Always fails with failure_mode='stop'."""

    _gate_name = "G84"
    _failure_mode = "stop"

    def execute(self, gate_context: dict[str, Any]) -> dict[str, Any]:
        return {"passed": False, "gate": self.gate_name, "error": "boom"}


class _FailRewriteGate(BaseGate):
    """Always fails with failure_mode='retry'."""

    _gate_name = "G83"
    _failure_mode = "retry"

    def execute(self, gate_context: dict[str, Any]) -> dict[str, Any]:
        return {"passed": False, "gate": self.gate_name, "error": "rewrite me"}


class _ErrorGate(BaseGate):
    """Raises an exception during execute."""

    _gate_name = "G82"
    _failure_mode = "stop"

    def execute(self, gate_context: dict[str, Any]) -> dict[str, Any]:
        raise RuntimeError("gate crashed")


class _ErrorRewriteGate(BaseGate):
    """Raises a transient exception but failure_mode='retry'."""

    _gate_name = "G81"
    _failure_mode = "retry"

    def execute(self, gate_context: dict[str, Any]) -> dict[str, Any]:
        raise ConnectionError("soft crash")


class _ContextCaptureGate(BaseGate):
    """Captures the context for inspection."""

    _gate_name = "G80"
    _failure_mode = "stop"

    def __init__(self) -> None:
        self.captured_context: dict[str, Any] = {}

    def execute(self, gate_context: dict[str, Any]) -> dict[str, Any]:
        self.captured_context = dict(gate_context)
        return {"passed": True, "gate": self.gate_name}


class _OutputGate(BaseGate):
    """Writes to gate_context to simulate downstream data passing."""

    _gate_name = "G79"
    _failure_mode = "stop"

    def __init__(self, base_dir: str = "/tmp") -> None:
        self.base_dir = base_dir

    def execute(self, gate_context: dict[str, Any]) -> dict[str, Any]:
        gate_context["output_files"] = [
            {"type": "video", "path": f"{self.base_dir}/out.mp4", "platform": "bilibili"}
        ]
        return {"passed": True, "gate": self.gate_name}


class _RecordingHook(GateObserver):
    """Records every lifecycle call for assertions."""

    def __init__(self) -> None:
        self.before_calls: list[tuple[str, dict[str, Any]]] = []
        self.after_calls: list[tuple[str, dict[str, Any], dict[str, Any]]] = []
        self.failed_calls: list[tuple[str, dict[str, Any], Exception]] = []

    def before_gate(self, gate_name: str, context: dict[str, Any]) -> None:
        self.before_calls.append((gate_name, context))

    def after_gate(self, gate_name: str, context: dict[str, Any], result: dict[str, Any]) -> None:
        self.after_calls.append((gate_name, context, result))

    def on_gate_failed(self, gate_name: str, context: dict[str, Any], error: Exception) -> None:
        self.failed_calls.append((gate_name, context, error))


# =========================================================================
# Data class tests
# =========================================================================


class TestProgressDataFields:
    """ProgressData must include is_running / is_failed / elapsed_s."""

    def test_progress_data_has_new_fields(self) -> None:
        """Assert the three new fields exist in ProgressData.__annotations__."""
        from automedia.pipelines.gate_engine import ProgressData

        annotations = ProgressData.__annotations__
        assert "is_running" in annotations, "is_running missing from ProgressData"
        assert "is_failed" in annotations, "is_failed missing from ProgressData"
        assert "elapsed_s" in annotations, "elapsed_s missing from ProgressData"

    def test_progress_populates_new_fields(self) -> None:
        """get_progress() returns is_running/is_failed/elapsed_s with correct values."""
        progress = PipelineProgress(project_id="test-new-fields")
        progress.set_gate_names(["G0"])
        p = progress.get_progress()
        assert "is_running" in p
        assert "is_failed" in p
        assert "elapsed_s" in p
        assert p["is_running"] is False  # not started yet
        assert p["is_failed"] is False  # no error
        assert p["elapsed_s"] == 0.0  # not started

    def test_progress_is_running_while_gate_active(self) -> None:
        """After on_gate_start, is_running is True."""
        progress = PipelineProgress(project_id="test-running")
        progress.set_gate_names(["G0"])
        progress.on_gate_start("G0")
        p = progress.get_progress()
        assert p["is_running"] is True
        assert p["current_gate"] == "G0"

    def test_progress_is_running_false_after_all_done(self) -> None:
        """After all gates complete, is_running is False."""
        progress = PipelineProgress(project_id="test-done")
        progress.set_gate_names(["G0"])
        progress.on_gate_start("G0")
        progress.mark_finished()
        p = progress.get_progress()
        assert p["is_running"] is False

    def test_progress_elapsed_s_increases(self) -> None:
        """elapsed_s should increase over time."""
        import time

        progress = PipelineProgress(project_id="test-elapsed")
        progress.set_gate_names(["G0"])
        progress.on_gate_start("G0")
        time.sleep(0.01)
        p = progress.get_progress()
        assert p["elapsed_s"] > 0.0

    def test_progress_is_failed_when_error_set(self) -> None:
        """is_failed is True when progress.error is set."""
        progress = PipelineProgress(project_id="test-failed")
        progress.error = "something went wrong"
        progress.mark_finished()
        p = progress.get_progress()
        assert p["is_failed"] is True


class TestDataClasses:
    """AssetInfo, GateLogEntry, PipelineResult construction."""

    def test_asset_info_defaults(self, tmp_path: Any) -> None:
        p = str(tmp_path / "v.mp4")
        a = AssetInfo(type="video", path=p)
        assert a.type == "video"
        assert a.path == p
        assert a.platform == ""
        assert a.md5 == ""

    def test_asset_info_full(self, tmp_path: Any) -> None:
        a = AssetInfo(type="image", path=str(tmp_path / "i.png"), platform="wechat", md5="abc123")
        assert a.platform == "wechat"
        assert a.md5 == "abc123"

    def test_gate_log_entry_passed(self) -> None:
        e = GateLogEntry(gate_name="G0", status="passed", duration_s=1.5)
        assert e.gate_name == "G0"
        assert e.error is None

    def test_gate_log_entry_failed(self) -> None:
        e = GateLogEntry(gate_name="G3", status="failed", duration_s=0.3, error="bad brand")
        assert e.error == "bad brand"

    def test_pipeline_result_defaults(self) -> None:
        r = PipelineResult()
        assert r.status == "success"
        assert r.project_id == ""
        assert r.assets == []
        assert r.gates_log == []
        assert r.error is None

    def test_pipeline_result_full(self, tmp_path: Any) -> None:
        r = PipelineResult(
            status="failed",
            project_id="abc123",
            project_dir=str(tmp_path / "proj"),
            topic="AI",
            brand="test",
            assets=[AssetInfo(type="v", path=str(tmp_path / "v"))],
            gates_log=[GateLogEntry(gate_name="G0", status="passed", duration_s=1)],
            start_time=100.0,
            end_time=105.0,
            total_duration_s=5.0,
            error="oops",
        )
        assert r.status == "failed"
        assert len(r.assets) == 1
        assert len(r.gates_log) == 1


# =========================================================================
# GateEngine.run() tests
# =========================================================================


class TestGateEngineRun:
    """GateEngine.run() basic behaviour."""

    def test_empty_gates_returns_true(self) -> None:
        engine = GateEngine([])
        ok, results = engine.run({})
        assert ok is True
        assert results == []

    def test_single_passing_gate(self) -> None:
        engine = GateEngine([_PassGate()])
        ok, results = engine.run({})
        assert ok is True
        assert len(results) == 1
        assert results[0]["passed"] is True

    def test_stop_on_failure(self) -> None:
        """A failing stop gate halts the pipeline."""
        engine = GateEngine([_FailStopGate(), _PassGate()])
        ok, results = engine.run({})
        assert ok is False
        assert len(results) == 1  # second gate never ran

    def test_rewrite_does_not_stop(self) -> None:
        """A failing retry gate does not halt the pipeline, but is not success."""
        engine = GateEngine([_FailRewriteGate(), _PassGate()])
        ok, results = engine.run({})
        assert ok is False  # the gate never passed, so the run is not a success
        assert len(results) == 2  # second gate DID run

    def test_exception_in_stop_gate_stops(self) -> None:
        """An exception in a stop gate halts the pipeline."""
        engine = GateEngine([_ErrorGate(), _PassGate()])
        ok, results = engine.run({})
        assert ok is False
        assert len(results) == 1
        assert results[0]["passed"] is False
        assert "gate crashed" in results[0]["error"]

    def test_exception_in_rewrite_gate_continues(self) -> None:
        """A transient exception in a retry gate continues, but is not success."""
        engine = GateEngine([_ErrorRewriteGate(), _PassGate()])
        ok, results = engine.run({})
        assert ok is False  # the gate never passed, so the run is not a success
        assert len(results) == 2

    def test_gate_context_gets_gate_name(self) -> None:
        """gate_context['_gate_name'] is set before each gate runs."""
        cap = _ContextCaptureGate()
        engine = GateEngine([cap])
        engine.run({"topic": "test"})
        assert cap.captured_context["_gate_name"] == "G80"

    def test_multiple_passing_gates(self) -> None:
        engine = GateEngine([_PassGate(), _PassGate(), _PassGate()])
        ok, results = engine.run({})
        assert ok is True
        assert len(results) == 3

    def test_fail_stop_in_middle(self) -> None:
        """Failing stop gate in the middle skips remaining gates."""
        engine = GateEngine([_PassGate(), _FailStopGate(), _PassGate()])
        ok, results = engine.run({})
        assert ok is False
        assert len(results) == 2  # third gate skipped

    def test_result_contains_duration_s(self) -> None:
        """Every result dict includes duration_s >= 0."""
        engine = GateEngine([_PassGate(), _FailRewriteGate(), _ErrorGate()])
        _, results = engine.run({})
        assert len(results) >= 1
        for r in results:
            assert "duration_s" in r, f"Missing duration_s in {r.get('gate', '?')}"
            assert r["duration_s"] >= 0.0, f"Negative duration_s in {r.get('gate', '?')}"


# =========================================================================
# GateEngine.run_with_results() tests
# =========================================================================


class TestGateEngineRunWithResults:
    """GateEngine.run_with_results() always returns full result list."""

    def test_empty_gates(self) -> None:
        engine = GateEngine([])
        results = engine.run_with_results({})
        assert results == []

    def test_stop_gate_returns_only_up_to_failure(self) -> None:
        engine = GateEngine([_PassGate(), _FailStopGate(), _PassGate()])
        results = engine.run_with_results({})
        assert len(results) == 2  # stops after fail_stop

    def test_rewrite_gate_allows_full_run(self) -> None:
        engine = GateEngine([_FailRewriteGate(), _PassGate()])
        results = engine.run_with_results({})
        assert len(results) == 2

    def test_all_passing(self) -> None:
        engine = GateEngine([_PassGate(), _PassGate()])
        results = engine.run_with_results({})
        assert len(results) == 2
        assert all(r["passed"] for r in results)


# =========================================================================
# Hook dispatch tests
# =========================================================================


class TestHookDispatch:
    """Hooks are called at the correct lifecycle points."""

    def test_before_gate_called(self) -> None:
        hook = _RecordingHook()
        engine = GateEngine([_PassGate()], hooks=[hook])
        engine.run({})
        assert len(hook.before_calls) == 1
        assert hook.before_calls[0][0] == "G85"

    def test_after_gate_called_on_pass(self) -> None:
        hook = _RecordingHook()
        engine = GateEngine([_PassGate()], hooks=[hook])
        engine.run({})
        assert len(hook.after_calls) == 1
        assert hook.after_calls[0][2]["passed"] is True

    def test_on_gate_failed_called_on_exception(self) -> None:
        hook = _RecordingHook()
        engine = GateEngine([_ErrorGate()], hooks=[hook])
        engine.run({})
        assert len(hook.failed_calls) == 1
        assert "gate crashed" in str(hook.failed_calls[0][2])

    def test_on_gate_failed_not_called_on_result_failure(self) -> None:
        """on_gate_failed is only for exceptions, not result-level failures."""
        hook = _RecordingHook()
        engine = GateEngine([_FailStopGate()], hooks=[hook])
        engine.run({})
        assert len(hook.failed_calls) == 0
        # But before_gate was called
        assert len(hook.before_calls) == 1

    def test_stop_failure_calls_after_gate(self) -> None:
        """A result-level stop failure dispatches after_gate, like retry exhaustion."""
        hook = _RecordingHook()
        engine = GateEngine([_FailStopGate()], hooks=[hook])
        engine.run({})
        assert len(hook.after_calls) == 1
        assert hook.after_calls[0][2]["passed"] is False
        assert len(hook.failed_calls) == 0

    def test_hook_exception_does_not_abort_pipeline(self) -> None:
        class _BoomHook(GateObserver):
            def before_gate(self, gate_name: str, context: dict[str, Any]) -> None:
                raise RuntimeError("boom")

        recorder = _RecordingHook()
        engine = GateEngine([_PassGate()], hooks=[_BoomHook(), recorder])
        success, results = engine.run({})
        assert success is True
        assert results[0]["passed"] is True
        assert recorder.before_calls

    def test_to_dict_detaches_mutable_fields(self) -> None:
        ctx = GateContext(
            config={"nested": {"n": 1}},
            output_files=[{"path": "a"}],
            body_images=["a.png"],
        )
        ctx.extra["nested"] = {"n": 1}
        snapshot = ctx.to_dict()
        snapshot["config"]["nested"]["n"] = 2
        snapshot["output_files"][0]["path"] = "b"
        snapshot["body_images"].append("b.png")
        snapshot["nested"]["n"] = 2
        assert ctx.config["nested"]["n"] == 1
        assert ctx.output_files[0]["path"] == "a"
        assert ctx.body_images == ["a.png"]
        assert ctx.extra["nested"]["n"] == 1

    def test_rewrite_failure_calls_after_gate(self) -> None:
        """A failing rewrite gate still calls after_gate (not on_gate_failed)."""
        hook = _RecordingHook()
        engine = GateEngine([_FailRewriteGate()], hooks=[hook])
        engine.run({})
        assert len(hook.after_calls) == 1
        assert len(hook.failed_calls) == 0

    def test_context_shared_with_hook(self) -> None:
        """Hook receives the same context dict as the gate."""
        hook = _RecordingHook()
        engine = GateEngine([_PassGate()], hooks=[hook])
        ctx = {"key": "value"}
        engine.run(ctx)
        assert hook.before_calls[0][1] is ctx

    def test_multiple_hooks(self) -> None:
        h1 = _RecordingHook()
        h2 = _RecordingHook()
        engine = GateEngine([_PassGate()], hooks=[h1, h2])
        engine.run({})
        assert len(h1.before_calls) == 1
        assert len(h2.before_calls) == 1

    def test_no_hooks_does_not_crash(self) -> None:
        engine = GateEngine([_PassGate()], hooks=None)
        ok, _ = engine.run({})
        assert ok is True


# =========================================================================
# Pipeline alias
# =========================================================================


class TestPipelineAlias:
    """Pipeline is an alias for GateEngine."""

    def test_pipeline_is_gate_engine(self) -> None:
        assert Pipeline is GateEngine

    def test_pipeline_works(self) -> None:
        p = Pipeline([_PassGate()])
        ok, _ = p.run({})
        assert ok is True


# =========================================================================
# Context mutation
# =========================================================================


class TestContextMutation:
    """Gates can mutate the context for downstream gates."""

    def test_output_gate_writes_to_context(self, tmp_path: Any) -> None:
        engine = GateEngine([_OutputGate(base_dir=str(tmp_path))])
        ctx: dict[str, Any] = {}
        engine.run(ctx)
        assert "output_files" in ctx
        assert ctx["output_files"][0]["type"] == "video"


# =========================================================================
# Exception categorization helpers (TDD — Issue #2)
# =========================================================================

# Permanent exceptions — should fail immediately even in rewrite mode
_PERMANENT_EXCEPTION_TYPES = (KeyError, ValueError, TypeError)

# Transient exceptions — retriable, may continue in retry mode
_TRANSIENT_EXCEPTION_TYPES = (ConnectionError, TimeoutError)


class _PermanentErrorRewriteGate(BaseGate):
    """Raises ValueError (permanent) with failure_mode='retry'."""

    _gate_name = "G78"
    _failure_mode = "retry"

    def execute(self, gate_context: dict[str, Any]) -> dict[str, Any]:
        raise ValueError("permanent error — bad input")


class _KeyErrorRewriteGate(BaseGate):
    """Raises KeyError (permanent) with failure_mode='retry'."""

    _gate_name = "G77"
    _failure_mode = "retry"

    def execute(self, gate_context: dict[str, Any]) -> dict[str, Any]:
        raise KeyError("missing required key")


class _TypeErrorRewriteGate(BaseGate):
    """Raises TypeError (permanent) with failure_mode='retry'."""

    _gate_name = "G76"
    _failure_mode = "retry"

    def execute(self, gate_context: dict[str, Any]) -> dict[str, Any]:
        raise TypeError("wrong argument type")


class _TransientConnectionErrorGate(BaseGate):
    """Raises ConnectionError (transient) with failure_mode='retry'."""

    _gate_name = "G75"
    _failure_mode = "retry"

    def execute(self, gate_context: dict[str, Any]) -> dict[str, Any]:
        raise ConnectionError("transient — network down")


class _TransientTimeoutErrorGate(BaseGate):
    """Raises TimeoutError (transient) with failure_mode='retry'."""

    _gate_name = "G74"
    _failure_mode = "retry"

    def execute(self, gate_context: dict[str, Any]) -> dict[str, Any]:
        raise TimeoutError("transient — request timed out")


class _UnknownErrorRewriteGate(BaseGate):
    """Raises RuntimeError (unknown category) with failure_mode='retry'."""

    _gate_name = "G73"
    _failure_mode = "retry"

    def execute(self, gate_context: dict[str, Any]) -> dict[str, Any]:
        raise RuntimeError("unknown error type")


# =========================================================================
# TDD: Exception categorization (Issue #2)
# =========================================================================


class TestExceptionCategorization:
    """Permanent exceptions in retry-mode gates should halt the pipeline.

    Currently (bug): ALL exceptions in retry-mode gates are silently swallowed
    and the pipeline continues.  Permanent exceptions (KeyError, ValueError,
    TypeError) should cause an immediate halt — they cannot be fixed by
    re-running the gate.
    """

    @pytest.mark.parametrize(
        "gate_cls, exc_name",
        [
            (_PermanentErrorRewriteGate, "ValueError"),
            (_KeyErrorRewriteGate, "KeyError"),
            (_TypeErrorRewriteGate, "TypeError"),
        ],
        ids=["ValueError", "KeyError", "TypeError"],
    )
    def test_permanent_exception_in_rewrite_gate_halts_pipeline(
        self, gate_cls: type[BaseGate], exc_name: str
    ) -> None:
        """Permanent exceptions in retry-mode gates must halt the pipeline."""
        trailing = _PassGate()
        engine = GateEngine([gate_cls(), trailing])
        ok, results = engine.run({})

        assert ok is False, f"{exc_name} in retry gate should fail pipeline"
        assert len(results) >= 1
        error_result = results[-1] if not results[0].get("passed", True) else results[0]
        assert error_result["passed"] is False
        assert len(results) == 1, (
            f"{exc_name} in rewrite gate should halt before the next gate, "
            f"but {len(results)} results were returned (expected 1)"
        )

    def test_transient_connection_error_in_rewrite_gate_continues(self) -> None:
        """Transient ConnectionError in a rewrite gate allows continuation."""
        trailing = _PassGate()
        engine = GateEngine([_TransientConnectionErrorGate(), trailing])
        ok, results = engine.run({})

        assert ok is False  # the gate never passed, so the run is not a success
        assert len(results) == 2, "Transient error should not halt pipeline"
        assert results[0]["passed"] is False
        assert results[1]["passed"] is True

    def test_transient_timeout_error_in_rewrite_gate_continues(self) -> None:
        """Transient TimeoutError in a rewrite gate allows continuation."""
        trailing = _PassGate()
        engine = GateEngine([_TransientTimeoutErrorGate(), trailing])
        ok, results = engine.run({})

        assert ok is False  # the gate never passed, so the run is not a success
        assert len(results) == 2
        assert results[0]["passed"] is False
        assert results[1]["passed"] is True

    def test_unknown_exception_in_rewrite_gate_re_raised(self) -> None:
        """Unknown exceptions in rewrite gates must be re-raised, not swallowed."""
        engine = GateEngine([_UnknownErrorRewriteGate(), _PassGate()])

        with pytest.raises(RuntimeError, match="unknown error type"):
            engine.run({})


# =========================================================================
# PipelineProgress tests (gates_done / gates_remaining / total_gates)
# =========================================================================


class TestPipelineProgress:
    """PipelineProgress.gates_done / gates_remaining / total_gates."""

    def test_initial_state(self) -> None:
        """At init: gates_done empty, gates_remaining = all, total_gates set."""
        progress = PipelineProgress(project_id="test-1")
        progress.set_gate_names(["G0", "G1", "G2"])
        p = progress.get_progress()
        assert p["gates_done"] == []
        assert p["gates_remaining"] == ["G0", "G1", "G2"]
        assert p["total_gates"] == 3

    def test_after_one_gate(self) -> None:
        """After one gate completes: gates_done=[G0], remaining=[G1, G2]."""
        progress = PipelineProgress(project_id="test-2")
        progress.set_gate_names(["G0", "G1", "G2"])
        progress.on_gate_start("G0")
        progress.on_gate_end("G0", True, 1.0)
        p = progress.get_progress()
        assert p["gates_done"] == ["G0"]
        assert p["gates_remaining"] == ["G1", "G2"]
        assert p["total_gates"] == 3

    def test_after_two_gates(self) -> None:
        """After two gates complete: gates_done=[G0, G1], remaining=[G2]."""
        progress = PipelineProgress(project_id="test-3")
        progress.set_gate_names(["G0", "G1", "G2"])
        progress.on_gate_start("G0")
        progress.on_gate_end("G0", True, 1.0)
        progress.on_gate_start("G1")
        progress.on_gate_end("G1", False, 0.5)
        p = progress.get_progress()
        assert p["gates_done"] == ["G0", "G1"]
        assert p["gates_remaining"] == ["G2"]
        assert p["total_gates"] == 3

    def test_all_gates_complete(self) -> None:
        """All gates complete: gates_done all, gates_remaining empty."""
        progress = PipelineProgress(project_id="test-4")
        progress.set_gate_names(["G0", "G1", "G2"])
        for g in ["G0", "G1", "G2"]:
            progress.on_gate_start(g)
            progress.on_gate_end(g, True, 1.0)
        p = progress.get_progress()
        assert p["gates_done"] == ["G0", "G1", "G2"]
        assert p["gates_remaining"] == []
        assert p["total_gates"] == 3

    def test_retry_does_not_duplicate_gate(self) -> None:
        """Retry calls on_gate_end multiple times for same gate — only one entry."""
        progress = PipelineProgress(project_id="test-5")
        progress.set_gate_names(["G0", "G1"])
        # First attempt — fails
        progress.on_gate_start("G0")
        progress.on_gate_end("G0", False, 1.0)
        # Retry — mark end of failed attempt, then start again
        progress.on_gate_end("G0", False, 0.0)
        progress.on_gate_start("G0")
        progress.on_gate_end("G0", True, 2.0)
        p = progress.get_progress()
        assert p["gates_done"] == ["G0"], "retried gate should appear only once"
        assert p["gates_remaining"] == ["G1"]
        assert p["total_gates"] == 2

    def test_set_gate_names_sets_total_gates(self) -> None:
        """set_gate_names should set total_gates."""
        progress = PipelineProgress()
        assert progress.total_gates == 0
        progress.set_gate_names(["pre-gate", "CW", "G0", "G1", "G2", "G3", "G4", "G5"])
        assert progress.total_gates == 8

    def test_default_total_gates_zero(self) -> None:
        """Without calling set_gate_names, total_gates is 0."""
        progress = PipelineProgress(project_id="test-6")
        p = progress.get_progress()
        assert p["total_gates"] == 0
        assert p["gates_done"] == []
        assert p["gates_remaining"] == []


class TestTracebackLogging:
    """All exception types must log full tracebacks, not just str(exc)."""

    def test_permanent_error_logs_traceback(self, caplog: pytest.LogCaptureFixture) -> None:
        """Permanent exceptions must include traceback in the log."""
        engine = GateEngine([_PermanentErrorRewriteGate()])
        with caplog.at_level(logging.ERROR, logger="automedia.pipelines.gate_engine"):
            engine.run({})

        error_records = [r for r in caplog.records if r.levelno >= logging.ERROR]
        assert len(error_records) >= 1, "Expected at least one ERROR log record"
        combined = "\n".join(r.getMessage() for r in error_records)
        assert "ValueError" in combined or "permanent error" in combined

    def test_transient_error_logs_traceback(self, caplog: pytest.LogCaptureFixture) -> None:
        """Transient exceptions must include traceback in the log."""
        engine = GateEngine([_TransientConnectionErrorGate()])
        with caplog.at_level(logging.ERROR, logger="automedia.pipelines.gate_engine"):
            engine.run({})

        error_records = [r for r in caplog.records if r.levelno >= logging.ERROR]
        assert len(error_records) >= 1
        combined = "\n".join(r.getMessage() for r in error_records)
        assert "ConnectionError" in combined or "transient" in combined


# ---------------------------------------------------------------------------
# media_stage hook — health-assessment P0-1 wiring
# ---------------------------------------------------------------------------


class _MediaProbeGate(BaseGate):
    """Pass-through gate that records execution order.

    The gate name is per-instance (``G0`` / ``V1`` / ``V6`` …) so one class
    covers the "immediately before the first V gate" positioning without
    registering a new gate class per name.  ``gate_name`` is overridden as a
    property, leaving the registry-visible ``_gate_name`` class attribute
    untouched.
    """

    _gate_name = "V9"
    _failure_mode = "stop"

    def __init__(self, name: str, order: list[str]) -> None:
        self._probe_name = name
        self._order = order

    @property
    def gate_name(self) -> str:
        return self._probe_name

    @gate_name.setter
    def gate_name(self, _value: str) -> None:
        raise AttributeError("gate_name is read-only")

    def execute(self, gate_context: GateContext | dict[str, Any]) -> dict[str, Any]:
        self._order.append(f"gate:{self._probe_name}")
        return {"passed": True, "gate": self._probe_name}


class _ArtifactProbeGate(BaseGate):
    """Probe that also records whether media artifacts were present on entry.

    Standalone (not a ``_MediaProbeGate`` subclass) because gate classes
    auto-register by ``_gate_name`` on ``__init_subclass__`` — a subclass
    would collide with the parent's ``V9``.
    """

    _gate_name = "V10"
    _failure_mode = "stop"

    def __init__(self, name: str, order: list[str], seen: list[bool]) -> None:
        self._probe_name = name
        self._order = order
        self._seen = seen

    @property
    def gate_name(self) -> str:
        return self._probe_name

    @gate_name.setter
    def gate_name(self, _value: str) -> None:
        raise AttributeError("gate_name is read-only")

    def execute(self, gate_context: GateContext | dict[str, Any]) -> dict[str, Any]:
        self._order.append(f"gate:{self._probe_name}")
        self._seen.append(bool(gate_context.get("required_files")))
        return {"passed": True, "gate": self._probe_name}


class TestMediaStageHook:
    """``media_stage`` fires exactly once, immediately before the first V gate.

    中文说明：V 门校验的是媒体产物（音频/转写/SRT/视频），而产物必须由流水线
    先产出。回调因此挂在"第一个 V 门之前"这一位置——它同时保证：文本轨门
    （CW / G 门）已经跑完（内容已存在），且所有 V 门都能看到产物。默认 ``None``
    使既有调用方行为完全不变。
    """

    def test_invoked_before_first_v_gate(self) -> None:
        """回调在第一个 V 门之前、文本轨门之后触发。"""
        order: list[str] = []

        def _stage(_ctx: GateContext | dict[str, Any]) -> None:
            order.append("media_stage")

        engine = GateEngine(
            [_MediaProbeGate("G0", order), _MediaProbeGate("V1", order)],
            media_stage=_stage,
        )
        engine.run({})

        assert order == ["gate:G0", "media_stage", "gate:V1"]

    def test_invoked_only_once_for_multiple_v_gates(self) -> None:
        """一次 run 内只触发一次（多次产出没有意义）。"""
        calls: list[int] = []

        def _stage(_ctx: GateContext | dict[str, Any]) -> None:
            calls.append(1)

        engine = GateEngine(
            [_MediaProbeGate("V1", []), _MediaProbeGate("V6", [])],
            media_stage=_stage,
        )
        engine.run({})

        assert len(calls) == 1

    def test_not_invoked_without_v_gate(self) -> None:
        """无 V 门的模式不触发（那些模式的产出由 runner 的 finalize 兜底）。"""
        calls: list[int] = []

        def _stage(_ctx: GateContext | dict[str, Any]) -> None:
            calls.append(1)

        engine = GateEngine([_MediaProbeGate("G0", [])], media_stage=_stage)
        engine.run({})

        assert calls == []

    def test_default_none_is_noop(self) -> None:
        """默认 ``None`` ⇒ 行为与改动前一致（既有调用方零影响）。"""
        engine = GateEngine([_MediaProbeGate("V1", [])])
        success, results = engine.run({})

        assert success is True
        assert [r["gate"] for r in results] == ["V1"]

    def test_callback_failure_does_not_crash_the_loop(self) -> None:
        """回调抛异常时门循环继续（产出失败表现为门内部 skipped）。"""
        order: list[str] = []

        def _stage(_ctx: GateContext | dict[str, Any]) -> None:
            raise RuntimeError("media engine missing")

        engine = GateEngine(
            [_MediaProbeGate("V1", order), _MediaProbeGate("G0", order)],
            media_stage=_stage,
        )
        success, _results = engine.run({})

        assert success is True
        assert order == ["gate:V1", "gate:G0"]


class TestLevel2KeepsMediaStage:
    """A level-2 regeneration re-runs the V gates, so it needs the producer (#374).

    中文说明：文案门触发 level-2 重生时，子引擎从 CW 起重跑整条链路，其中包含
    全部 V 门。子引擎此前没有继承父引擎的 ``media_stage``，媒体阶段因此不触发，
    V0–V7 只能按"没有产物"如实 skip —— 视频从未被任何门检查过。
    """

    def test_level2_sub_run_fires_media_stage(self) -> None:
        order: list[str] = []
        saw_artifacts: list[bool] = []

        def _stage(ctx: GateContext | dict[str, Any]) -> None:
            order.append("media_stage")
            ctx["required_files"] = ["03_video/output.mp4"]

        engine = GateEngine(
            [
                _ArtifactProbeGate("CW", order, saw_artifacts),
                _ArtifactProbeGate("G2", order, saw_artifacts),
                _ArtifactProbeGate("V1", order, saw_artifacts),
            ],
            media_stage=_stage,
        )

        ok, _results = engine._handle_level2_regeneration({}, "G2", {"error": "boom"})

        assert ok is True
        # Media production lands between the text gates and the first V gate,
        # exactly as it does in the first pass.
        assert order == ["gate:CW", "gate:G2", "media_stage", "gate:V1"]
        # And the V gate actually sees the artifacts instead of skipping.
        assert saw_artifacts[-1] is True


# ---------------------------------------------------------------------------
# Level-2 restart point (#761)
# ---------------------------------------------------------------------------


class _ScriptedGate(BaseGate):
    """Per-instance gate name with a scripted verdict sequence.

    Records every execution in ``order`` and the ``content`` it saw, so a
    test can tell which gates a regeneration pass actually re-ran.
    ``_gate_name`` is unique to avoid colliding with a registered gate.
    """

    _gate_name = "V11"
    _failure_mode = "retry"

    def __init__(
        self,
        name: str,
        order: list[str],
        verdicts: list[bool],
        *,
        writes_content: str | None = None,
    ) -> None:
        self._scripted_name = name
        self._order = order
        self._verdicts = list(verdicts)
        self._writes_content = writes_content
        self.content_seen: list[Any] = []

    @property
    def gate_name(self) -> str:
        return self._scripted_name

    @gate_name.setter
    def gate_name(self, _value: str) -> None:
        raise AttributeError("gate_name is read-only")

    def execute(self, gate_context: GateContext | dict[str, Any]) -> dict[str, Any]:
        self._order.append(self._scripted_name)
        self.content_seen.append(gate_context.get("content"))
        if self._writes_content is not None:
            gate_context["content"] = self._writes_content
        passed = self._verdicts.pop(0) if self._verdicts else True
        result: dict[str, Any] = {"passed": passed, "gate": self._scripted_name}
        if not passed:
            result["error"] = "scripted failure"
        return result


class TestLevel2RestartPoint:
    """#761 — level 2 resumes at the failing gate for publish-only / H0 gates.

    中文说明：发布类门（P*）失败时重写全文并不能让发布通过；只有内容门
    （CW/G*/L*/D*/V*/pre-gate）失败才值得清空正文从 CW 重跑。
    """

    def test_p2_failure_resumes_at_p2_without_rewriting(self) -> None:
        order: list[str] = []
        cw = _ScriptedGate("CW", order, [True], writes_content="draft-1")
        p2 = _ScriptedGate("P2", order, [False, True])
        engine = GateEngine(
            [cw, p2],
            max_quality_retries=0,
            max_regenerations=1,
        )

        ctx: dict[str, Any] = {"topic": "test"}
        ok, results = engine.run(ctx)

        assert ok is True
        # The regeneration pass starts at P2: CW ran exactly once, P2 twice.
        assert order == ["CW", "P2", "P2"]
        # Content/draft were left intact across the pass.
        assert p2.content_seen == ["draft-1", "draft-1"]
        assert [r["gate"] for r in results] == ["CW", "P2"]

    def test_g3_failure_still_rewrites_from_cw(self) -> None:
        order: list[str] = []
        cw = _ScriptedGate("CW", order, [True, True])
        g0 = _ScriptedGate("G0", order, [True, True])
        g3 = _ScriptedGate("G3", order, [False, True])
        engine = GateEngine(
            [cw, g0, g3],
            max_quality_retries=0,
            max_regenerations=1,
        )

        ok, results = engine.run({"topic": "test"})

        assert ok is True
        # Content gates keep the historical behaviour: the pass restarts at CW.
        assert order == ["CW", "G0", "G3", "CW", "G0", "G3"]
        assert [r["gate"] for r in results] == ["CW", "G0", "G3"]


class TestLevel2Exhaustion:
    """#761 — an exhausted regeneration produces an explicit failure record.

    The sub-engine stops at its first failure, so H0 can never appear in its
    results; the old "did H0 approve?" lookup was unreachable.  Exhaustion
    now records a typed failure instead of relying on that phantom result.
    """

    def test_exhausted_regeneration_records_typed_failure(self) -> None:
        order: list[str] = []
        cw = _ScriptedGate("CW", order, [True] * 5)
        g0 = _ScriptedGate("G0", order, [False] * 5)
        engine = GateEngine(
            [cw, g0],
            max_quality_retries=0,
            max_regenerations=1,
        )

        ctx: dict[str, Any] = {"topic": "test"}
        ok, results = engine.run(ctx)

        assert ok is False
        assert ctx.get("_level2_exhausted") is True
        assert ctx.get("_regeneration_count") == 1

        exhaustion = [r for r in results if r.get("gate") == "level2_exhausted"]
        assert len(exhaustion) == 1
        record = exhaustion[0]
        assert record["status"] == "failed"
        assert record["passed"] is False
        assert record["escalation_required"] is True
        assert record["failed_gate"] == "G0"
        assert "human review required" in record["reason"]
        # No dependency on H0 showing up in the sub-run's results.
        assert all(r.get("gate") != "H0" for r in results)

