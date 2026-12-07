"""HITL approval delivery — issue #105 regression coverage.

Before this change the H0 pause could only be resolved from inside the process
that was running the pipeline (the in-memory ``_hitl_waiters`` registry), the
file-backed branch of ``wait_for_hitl`` was unreachable because the engine
passed ``project_dir=""``, and a timed-out pause auto-approved after a hardcoded
24 hours.  These tests pin the delivered behaviour:

* a decision written to ``.hitl_state.json`` by *another* process is honoured;
* the engine actually passes the project dir (the wiring that made the file
  branch dead code);
* a timeout no longer silently approves, and the default budget is one hour
  rather than 24;
* a stale decision file cannot leak into a later run.
"""

from __future__ import annotations

import json
import threading
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from automedia.gates.h0_human_review import H0HumanReviewGate
from automedia.pipelines.gate_engine import GateEngine
from automedia.pipelines.gate_types import PipelineProgress

pytestmark = pytest.mark.filterwarnings("ignore::DeprecationWarning")


def _write_decision(project_dir: Path, decision: str) -> None:
    (project_dir / ".hitl_state.json").write_text(
        json.dumps({"decision": decision}), encoding="utf-8"
    )


class _AwaitingGate:
    """Stub gate that always pauses for review, like H0 does.

    Duck-typed rather than a ``BaseGate`` subclass on purpose: subclassing
    auto-registers in the global ``GateRegistry`` singleton, which would both
    trip the RL6 gate-naming red line and leak state into other test files
    (the failure mode behind issue #28).  ``GateEngine`` only ever touches
    ``gate_name``, ``execute`` and ``failure_mode``.
    """

    gate_name = "STUB"
    failure_mode = "stop"

    def __init__(self, on_timeout: str | None = None, timeout_s: float = 10.0) -> None:
        self._on_timeout = on_timeout
        self._timeout_s = timeout_s

    def execute(self, gate_context: Any) -> dict[str, Any]:
        result: dict[str, Any] = {
            "passed": True,
            "gate": self.gate_name,
            "status": "awaiting_hitl",
            "timeout_s": self._timeout_s,
        }
        if self._on_timeout is not None:
            result["on_timeout"] = self._on_timeout
        return result


# -- the pause budget and the timeout outcome (H0) ---------------------------


def test_h0_default_timeout_is_one_hour_not_24h() -> None:
    """Given no configuration, H0 pauses for 1h — not the old hardcoded 24h."""
    result = H0HumanReviewGate().execute({"skip_review": False, "hitl_config": {}})
    assert result["timeout_s"] == 3600


def test_h0_timeout_outcome_defaults_to_reject() -> None:
    """A timed-out pause must not silently approve by default."""
    result = H0HumanReviewGate().execute({"skip_review": False, "hitl_config": {}})
    assert result["on_timeout"] == "reject"


def test_h0_timeout_outcome_honours_config() -> None:
    """An operator can restore fail-open explicitly."""
    result = H0HumanReviewGate().execute(
        {"skip_review": False, "hitl_config": {"on_timeout": "approve"}}
    )
    assert result["on_timeout"] == "approve"


def test_h0_explicit_gate_context_timeout_wins() -> None:
    """The pre-existing ``hitl_timeout`` override still takes precedence."""
    result = H0HumanReviewGate().execute(
        {"skip_review": False, "hitl_timeout": 90, "hitl_config": {"timeout_s": 3600}}
    )
    assert result["timeout_s"] == 90


# -- cross-process delivery through .hitl_state.json -------------------------


def test_wait_for_hitl_honours_delivered_approve(tmp_path: Path) -> None:
    """Given a decision file written by another process, the wait approves.

    ``on_timeout="reject"`` makes the outcome the structural proof: a wait
    that timed out instead of reading the delivered file would return
    ``False``, so the bare ``decision is True`` cannot be satisfied by the
    timeout policy — no wall clock needed.
    """
    progress = PipelineProgress(project_id="p1")
    threading.Timer(0.2, lambda: _write_decision(tmp_path, "approve")).start()
    decision = progress.wait_for_hitl(project_dir=str(tmp_path), timeout=5.0, on_timeout="reject")
    assert decision is True


def test_wait_for_hitl_honours_delivered_reject(tmp_path: Path) -> None:
    """Given a decision file saying reject, the wait rejects.

    The timeout policy fails open (``on_timeout="approve"``, passed
    explicitly here): the delivered rejection is the only outcome that can
    yield ``False``, so no wall clock is needed to tell delivery apart from
    a timeout.
    """
    progress = PipelineProgress(project_id="p2")
    threading.Timer(0.2, lambda: _write_decision(tmp_path, "reject")).start()
    decision = progress.wait_for_hitl(project_dir=str(tmp_path), timeout=5.0, on_timeout="approve")
    assert decision is False


def test_wait_for_hitl_consumes_the_decision_file(tmp_path: Path) -> None:
    """The decision file is single-use so it cannot re-decide a later pause."""
    progress = PipelineProgress(project_id="p3")
    _write_decision(tmp_path, "approve")
    assert progress.wait_for_hitl(project_dir=str(tmp_path), timeout=5.0) is True
    assert not (tmp_path / ".hitl_state.json").exists()


def test_wait_for_hitl_in_process_decision_wins(tmp_path: Path) -> None:
    """The in-memory path (MCP review_decision) must keep working unchanged."""
    progress = PipelineProgress(project_id="p4")
    progress.on_gate_awaiting_hitl("H0")
    progress.approve_hitl()
    assert progress.wait_for_hitl(project_dir=str(tmp_path), timeout=5.0) is True


def test_a_delivered_decision_is_not_wiped_by_registering_the_pause(tmp_path: Path) -> None:
    """A decision may land before the engine registers the pause.

    Regression guard: resetting the tracker when a gate *begins* awaiting review
    turned such a decision into a timeout, which under the old fail-open default
    silently auto-approved a human rejection.  It shipped as a broken
    ``test_h0_reject_in_quality_retry_path_halts``.  A timeout would fail open
    (``True``), so ``decision is False`` is the structural proof the
    pre-delivered rejection was honoured.
    """
    progress = PipelineProgress(project_id="p5a")
    progress.reject_hitl()
    progress.on_gate_awaiting_hitl("H0")
    decision = progress.wait_for_hitl(project_dir=str(tmp_path), timeout=5.0, on_timeout="approve")
    assert decision is False


def test_a_decision_stays_sticky_across_quality_retries(tmp_path: Path) -> None:
    """A decision must survive a re-wait, not be consumed by the first one.

    The quality-retry loop re-executes a gate that returned ``awaiting_hitl`` and
    waits again.  If the first wait consumed the answer, the re-wait would block
    for the full budget and then fall through to the timeout policy — which
    turned a human *rejection* into an approval and let the pipeline publish.
    This is the invariant ``test_h0_reject_in_quality_retry_path_halts`` relies
    on at the engine level.  The re-wait's ``decision is False`` is structural:
    a re-wait that blocked to its budget would fail open (``approve``) and
    return ``True``.
    """
    progress = PipelineProgress(project_id="p5")
    progress.on_gate_awaiting_hitl("H0")
    progress.reject_hitl()

    assert progress.wait_for_hitl(project_dir=str(tmp_path), timeout=5.0) is False

    progress.on_gate_awaiting_hitl("H0")
    decision = progress.wait_for_hitl(project_dir=str(tmp_path), timeout=5.0, on_timeout="approve")
    assert decision is False


# -- the timeout outcome is honoured by the wait -----------------------------


def test_wait_for_hitl_timeout_rejects_when_configured() -> None:
    """Given no decision and on_timeout=reject, the wait rejects."""
    progress = PipelineProgress(project_id="p6")
    assert progress.wait_for_hitl(timeout=0.3, on_timeout="reject") is False


def test_wait_for_hitl_timeout_approves_when_configured() -> None:
    """The legacy fail-open behaviour stays available on request."""
    progress = PipelineProgress(project_id="p7")
    assert progress.wait_for_hitl(timeout=0.3, on_timeout="approve") is True


# -- precedence: CLI override > gate config > default reject -----------------


def _resolved_context(
    tmp_path: Path,
    config: dict[str, Any],
    *,
    cli_on_timeout: str | None = None,
) -> dict[str, Any]:
    from automedia.pipelines.runner import _build_pipeline_context

    return _build_pipeline_context(
        "topic",
        "brand",
        "text_only",
        SimpleNamespace(project_id="precedence", project_dir=str(tmp_path)),
        config,
        "default",
        None,
        False,
        False,
        None,
        "",
        "",
        "corr",
        ["pre-gate", "CW", "G0", "G1", "G2", "G3", "G6", "H0"],
        hitl_on_timeout=cli_on_timeout,
    )


def test_cli_hitl_on_timeout_overrides_the_gate_config(tmp_path: Path) -> None:
    """``--hitl-on-timeout`` outranks ``gate_engine.hitl_on_timeout``."""
    context = _resolved_context(
        tmp_path,
        {"gate_engine": {"hitl_on_timeout": "reject"}},
        cli_on_timeout="approve",
    )
    assert context["hitl_config"]["on_timeout"] == "approve"
    assert H0HumanReviewGate().execute(context)["on_timeout"] == "approve"


def test_gate_config_hitl_on_timeout_reaches_the_pause_contract(tmp_path: Path) -> None:
    """Without a CLI override the configured policy wins over the default."""
    context = _resolved_context(tmp_path, {"gate_engine": {"hitl_on_timeout": "approve"}})
    assert context["hitl_config"]["on_timeout"] == "approve"
    assert H0HumanReviewGate().execute(context)["on_timeout"] == "approve"


def test_unconfigured_hitl_on_timeout_falls_back_to_reject(tmp_path: Path) -> None:
    """With neither source configured, the gate contract defaults to reject."""
    context = _resolved_context(tmp_path, {})
    assert "on_timeout" not in context["hitl_config"]
    assert H0HumanReviewGate().execute(context)["on_timeout"] == "reject"


# -- the engine actually wires the project dir through -----------------------


def test_engine_delivers_an_external_approval_to_a_paused_gate(tmp_path: Path) -> None:
    """The engine must pass a real project_dir, or the file branch is dead code.

    The stub gate's ``on_timeout`` is set to ``"reject"`` so the discriminator
    is structural: with the old ``project_dir=""`` the engine ignored the
    delivered file, waited out the stub's 10s budget and applied the timeout
    policy — "reject" turns that silent trap into ``ok is False``, so the
    ``ok is True`` below can only be produced by consuming the delivered
    decision, never by machine speed.
    """
    engine = GateEngine(gates=[_AwaitingGate(on_timeout="reject")])
    progress = PipelineProgress(project_id="p8")
    context: dict[str, Any] = {"project_dir": str(tmp_path), "topic": "t", "brand": "b"}
    threading.Timer(0.3, lambda: _write_decision(tmp_path, "approve")).start()

    ok, results = engine.run(context, progress=progress)

    assert ok is True
    assert results[0]["_hitl_approved"] is True


def test_engine_delivers_an_external_rejection_to_a_paused_gate(tmp_path: Path) -> None:
    """A delivered rejection must halt the pipeline, exactly like an in-process one.

    ``on_timeout="approve"`` is passed explicitly so the discriminator is
    structural: had the engine timed out instead of consuming the file, the
    gate would have failed open and the run would be ``ok`` — ``ok is False``
    can only come from the delivered rejection.
    """
    engine = GateEngine(gates=[_AwaitingGate(on_timeout="approve")])
    progress = PipelineProgress(project_id="p9")
    context: dict[str, Any] = {"project_dir": str(tmp_path), "topic": "t", "brand": "b"}
    threading.Timer(0.3, lambda: _write_decision(tmp_path, "reject")).start()

    ok, results = engine.run(context, progress=progress)

    assert ok is False
    assert results[0]["_hitl_approved"] is False


def test_engine_applies_on_timeout_from_the_gate_result(tmp_path: Path) -> None:
    """With no decision delivered, the gate's on_timeout decides the outcome."""
    engine = GateEngine(gates=[_AwaitingGate(on_timeout="reject")])
    progress = PipelineProgress(project_id="p10")
    context: dict[str, Any] = {"project_dir": str(tmp_path), "topic": "t", "brand": "b"}

    ok, results = engine.run(context, progress=progress)

    assert ok is False
    assert results[0]["_hitl_approved"] is False


def test_engine_defaults_to_reject_when_the_gate_omits_on_timeout(tmp_path: Path) -> None:
    """An undecided pause must fail closed when the gate states no policy."""
    engine = GateEngine(gates=[_AwaitingGate(timeout_s=0.05)])
    progress = PipelineProgress(project_id="p10b")
    context: dict[str, Any] = {"project_dir": str(tmp_path), "topic": "t", "brand": "b"}

    ok, results = engine.run(context, progress=progress)

    assert ok is False
    assert results[0]["_hitl_approved"] is False
    assert "rejected by human review" in results[0]["error"]


def test_engine_explicit_approve_still_fails_open(tmp_path: Path) -> None:
    """An explicit ``approve`` policy keeps the legacy fail-open behaviour."""
    engine = GateEngine(gates=[_AwaitingGate(on_timeout="approve", timeout_s=0.05)])
    progress = PipelineProgress(project_id="p10c")
    context: dict[str, Any] = {"project_dir": str(tmp_path), "topic": "t", "brand": "b"}

    ok, results = engine.run(context, progress=progress)

    assert ok is True
    assert results[0]["_hitl_approved"] is True


# -- stale decision hygiene -------------------------------------------------


def test_stale_decision_file_is_cleared_at_run_start(tmp_path: Path) -> None:
    """A leftover decision must not auto-approve the next run."""
    from automedia.pipelines.runner import clear_stale_hitl_state

    _write_decision(tmp_path, "approve")
    clear_stale_hitl_state(str(tmp_path))
    assert not (tmp_path / ".hitl_state.json").exists()


def test_runner_resolves_the_review_prompt_at_runtime() -> None:
    """The runner must import the prompt helper for real, not only for typing.

    Regression guard for a shipped bug: the helper was imported inside
    ``if TYPE_CHECKING:``, so ``automedia run --wait-for-review`` died with
    ``NameError: name 'start_interactive_review_prompt' is not defined`` on
    every invocation.  Mypy, the full suite, CI and the regression scenario
    all passed, because every test called the helper directly and nothing
    exercised the runner's own call site.  A TYPE_CHECKING-only import still
    type-checks perfectly, so the only reliable guard is to resolve the name.
    """
    from automedia.pipelines import runner

    assert callable(getattr(runner, "start_interactive_review_prompt", None)), (
        "runner.start_interactive_review_prompt is not a runtime attribute — "
        "it is probably only imported under TYPE_CHECKING"
    )


def test_clear_stale_hitl_state_is_safe_when_absent(tmp_path: Path) -> None:
    """Clearing a directory with no decision file is a no-op, not an error."""
    from automedia.pipelines.runner import clear_stale_hitl_state

    clear_stale_hitl_state(str(tmp_path))


def test_clear_stale_hitl_state_rejects_a_non_directory(tmp_path: Path) -> None:
    """A bad project dir must not crash the run before it starts."""
    from automedia.pipelines.runner import clear_stale_hitl_state

    target = tmp_path / "not-a-dir"
    target.write_text("x", encoding="utf-8")
    clear_stale_hitl_state(str(target))
    assert target.exists()
