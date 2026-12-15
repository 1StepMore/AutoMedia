"""Gate engine — sequential pipeline executor with hook dispatch.

Runs an ordered list of :class:`BaseGate` instances, dispatches lifecycle
hooks, and respects each gate's ``failure_mode`` to decide whether to
STOP the pipeline or continue on failure.
"""

from __future__ import annotations

import json
import threading
import time
import traceback
import warnings
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeoutError
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

import tenacity
from structlog import get_logger

from automedia.exceptions import GateError
from automedia.gates._context import GateContext
from automedia.gates.base import BaseGate
from automedia.hitl.constants import HITL_DEFAULT_TIMEOUT_S
from automedia.hooks.protocol import GateHook
from automedia.pipelines.gate_types import (
    GateErrorResult,  # noqa: F401 — re-exported for backward compatibility
    GateProgressEvent,  # noqa: F401 — re-exported for backward compatibility
    PipelineProgress,
    ProgressData,  # noqa: F401 — re-exported for backward compatibility
    _hitl_lock,  # noqa: F401 — re-exported for backward compatibility
    _hitl_waiters,  # noqa: F401 — re-exported for backward compatibility
    consume_hitl_decision_file,
)

log = get_logger(__name__)


def _hitl_project_dir(gate_context: GateContext | dict[str, Any]) -> str:
    """Return the project directory a HITL decision may be delivered to.

    Both ``wait_for_hitl`` call sites used to hardcode ``project_dir=""``,
    which forced the in-memory branch and left the ``.hitl_state.json`` branch
    unreachable — so a decision could only ever arrive from inside this process.
    Passing the real project dir is what makes ``automedia hitl approve`` (a
    separate process) able to resolve the pause.
    """
    return str(gate_context.get("project_dir", "") or "")


# Exception categorization for gate error handling.
_PERMANENT_EXCEPTIONS: tuple[type[Exception], ...] = (KeyError, ValueError, TypeError, GateError)
_TRANSIENT_EXCEPTIONS: tuple[type[Exception], ...] = (ConnectionError, TimeoutError)


def _verdict_from_results(results: list[dict[str, Any]]) -> bool:
    """Return ``True`` only when every executed gate ended in a passing state.

    A gate that was skipped for missing inputs reports ``passed=True``
    (``gates/_result.missing_input_result``), so skipped gates do not fail the
    run.  A retry-mode gate that exhausted its retries leaves ``passed=False``
    and therefore fails the run even though the engine kept executing.
    """
    return all(r.get("passed", True) for r in results)


def _failure_reason(result: dict[str, Any]) -> str | None:
    """Return why *result* failed: its error, else its first failing check.

    ``build_gate_result`` leaves ``error`` as ``None`` for quality failures —
    the payload lives in ``checks[*].detail`` — so reading only ``error`` made
    a failed gate look reasonless in logs and history (#442).
    """
    error = result.get("error")
    if error:
        return str(error)
    for check in result.get("checks") or []:
        if isinstance(check, dict) and check.get("passed") is False:
            detail = check.get("detail") or check.get("suggestion")
            if detail:
                return str(detail)
    return None


# Content gates whose failing results may apply ``modified_content`` into the
# main content flow (quality-retry branch).  G0 (fact check), G1 (humanizer)
# and G2 (copy review) are ``failure_mode="retry"`` gates that emit
# ``modified_content`` only when their checks fail.  The explicit allowlist
# guards the master draft in ``01_content/drafts/`` against D-gate/P-gate
# style platform rewrites, which also produce ``modified_content`` but must
# never clobber the main flow.
_CONTENT_GATES_WITH_REWRITE: frozenset[str] = frozenset({"G0", "G1", "G2"})

# Per-diff size cap (characters) for gate diff records under
# ``.automedia/gate_diffs/``.  A rewrite larger than this is stored
# truncated with ``"truncated": true`` instead of failing the pipeline.
_GATE_DIFF_MAX_CHARS = 200_000

# ``_hitl_lock`` and ``_hitl_waiters`` live in ``gate_types.py`` and are
# re-exported above for backward compatibility.

# Engine registry for MCP approve/reject tools (director mode).
# Maps ``project_id`` to ``GateEngine``.  Populated by ``run_full_pipeline``
# in ``runner.py`` and consumed by ``approve_gate`` / ``reject_gate`` /
# ``get_pending_approvals`` in ``tools.py``.
_engine_registry: dict[str, GateEngine] = {}
_engine_registry_lock = threading.Lock()


def get_registered_engine(project_id: str) -> GateEngine | None:
    with _engine_registry_lock:
        return _engine_registry.get(project_id)


def register_engine(project_id: str, engine: GateEngine) -> None:
    with _engine_registry_lock:
        _engine_registry[project_id] = engine


def unregister_engine(project_id: str) -> None:
    with _engine_registry_lock:
        _engine_registry.pop(project_id, None)


def list_registered_engines() -> dict[str, GateEngine]:
    with _engine_registry_lock:
        return dict(_engine_registry)


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------


@dataclass
class AssetInfo:
    """Metadata about a produced asset file."""

    type: str
    path: str
    platform: str = ""
    md5: str = ""


@dataclass
class GateLogEntry:
    """Log entry for a single gate execution.

    ``status`` is the gate's own reported status when it reported one,
    otherwise a ``passed``/``failed`` derivation from its ``passed`` flag.

    ``"skipped"`` means the gate deliberately did not evaluate anything —
    e.g. a V gate when HyperFrames is absent, or H0 when ``skip_review`` is
    set.  It is a *first-class* status, not a flavour of ``"passed"``: a
    skipped gate makes no claim about the artifact, and collapsing it into
    ``"passed"`` was health-assessment finding P0-1 (the report showed
    "pass" for gates that never ran).

    ``"review"`` (issue #498) means the gate ran and judged *part* of the
    artifact, but coverage was incomplete — the unjudged remainder needs
    human attention.  Distinct from ``"skipped"`` ("evaluated nothing") and
    from ``"failed"`` ("evaluated and failed"): V1 with some scenes judged
    and some unjudged is neither, and flattening either way hides the gap.
    """

    gate_name: str
    status: Literal["passed", "failed", "error", "skipped", "review"]
    duration_s: float
    error: str | None = None
    #: Why a gate was skipped, in the gate's own words (issue #285).  A skip
    #: is a first-class status, and "the gate did not run" is only honest when
    #: the report can also say WHY: a missing input key set, HyperFrames being
    #: absent, and ``--skip-review`` are three different facts an operator must
    #: be able to tell apart.  ``None`` for non-skipped gates and for older
    #: persisted rows that never recorded one.
    skip_reason: str | None = None
    #: The gate's own explanation for a non-verdict outcome that is not a
    #: skip — currently V1's partial-coverage ``review`` (issue #498, carries
    #: the ``judged=X/Y`` counts).  ``None`` for verdict gates; a review
    #: without its accounting would be exactly the opacity #498 fixes.
    reason: str | None = None


@dataclass
class PipelineResult:
    """Result of a full pipeline execution.

    ``status`` is ``"awaiting_review"`` when the run parked at a HITL gate
    with ``wait_for_hitl=False``: the gates that ran passed, but a human
    decision is still outstanding, so the run is neither success nor failure.
    ``affected_downstream`` is failure-localization metadata: when a gate
    fails, the runner fills it with the gates downstream of the first
    failed gate (restricted to the mode's gate list) — the gates that did
    not run because of the failure. Empty on success. ``error`` is only
    set for pipeline-level (unexpected) errors, never for gate failures.
    """

    status: Literal["success", "failed", "partial", "awaiting_review"] = "success"
    project_id: str = ""
    project_dir: str = ""
    topic: str = ""
    brand: str = ""
    assets: list[AssetInfo] = field(default_factory=list)
    gates_log: list[GateLogEntry] = field(default_factory=list)
    start_time: float = 0.0
    end_time: float = 0.0
    total_duration_s: float = 0.0
    error: str | None = None
    affected_downstream: list[str] = field(default_factory=list)
    usage: dict[str, Any] = field(default_factory=dict)
    workflow: str = ""
    """Name of the workflow used for this pipeline run, if any."""
    blocked_by: list[str] = field(default_factory=list)
    """Job-level explicit blockers (#476).

    A run that owed a video artifact but produced none must not hide that
    fact in gate-report notes alone: every such run carries
    ``video_render_failed: <reason>`` here — visible on the result object
    whether the run ended ``partial`` or parked at ``awaiting_review``.
    """


# GateErrorResult, ProgressData, GateProgressEvent, and PipelineProgress
# are defined in gate_types.py and re-exported via the import above.


# ---------------------------------------------------------------------------
# GateEngine
# ---------------------------------------------------------------------------


class GateEngine:
    """Sequential pipeline executor.

    Parameters
    ----------
    gates:
        Ordered list of :class:`BaseGate` instances to execute.
    hooks:
        Optional list of :class:`GateHook` observers notified at each
        lifecycle event.
    max_retries:
        Maximum retry attempts for gates with ``failure_mode="retry"``
        when a transient exception is raised.  Default: 3.
    retry_delay:
        Base delay in seconds for exponential backoff between retries.
        Actual delay = ``retry_delay * 2 ** (attempt - 1)``.  Default: 1.0.
    max_quality_retries:
        Maximum retry attempts for gates that return ``passed=False``
        with ``failure_mode="retry"`` (level 1 quality-feedback retry).
        The same gate is re-executed with the same content up to this
        many times.  Default: 3.  Set to 0 to disable quality retry.
    max_regenerations:
        Maximum content regeneration attempts when level 1 quality retries
        are exhausted for a gate with ``failure_mode="retry"``.  Each
        regeneration re-runs with failure feedback from the CW (content
        writer) gate — or, for publish-only / H0 failures, from the failing
        gate itself (#761, see ``_PUBLISH_ONLY_REGEN_PREFIXES``).  Default: 2.
        Set to 0 to disable level 2 regeneration.
    wait_for_hitl:
        When ``True`` (default), a gate returning ``awaiting_hitl`` blocks
        the run until a human approves or rejects — the pre-existing
        behaviour, so every current caller and test is unchanged.  When
        ``False`` the engine never blocks: it consumes an already-delivered
        decision if present, otherwise parks the run (``hitl_awaiting``)
        for an external reviewer.
    gate_timeout_s:
        Soft watchdog (#733): maximum wall-clock seconds for ONE gate
        execution.  ``0`` (default) disables the watchdog and keeps the
        historical direct-call path byte-identical — long video renders and
        H0 human-review waits are legitimate, so opting in is the deployer's
        call.  When enabled, each gate runs in a worker thread; on expiry a
        deterministic failed result (``soft_timeout: True``) is recorded and
        the engine proceeds per the gate's ``failure_mode``.  The abandoned
        worker is not interrupted — it is bounded by the LLM client's
        socket-level timeouts (#733) — and its token-usage accounting may be
        lost (same caveat as the bounded LLM helper threads).
    """

    # Level-2 restart policy (#761) — owner-tunable.
    # A gate whose name starts with one of these prefixes is "publish-only":
    # its verdict says nothing about the draft, so re-writing the whole
    # article to fix it burns tokens and wall clock for no quality gain.
    _PUBLISH_ONLY_REGEN_PREFIXES: tuple[str, ...] = ("P",)
    # Gates that never justify a content rewrite: re-running them without a
    # human decision cannot converge, so level 2 resumes at the failing gate
    # and leaves the content untouched.
    _NO_REGEN_GATES: frozenset[str] = frozenset({"H0"})

    def __init__(
        self,
        gates: list[BaseGate],
        hooks: list[GateHook] | None = None,
        max_retries: int = 3,
        retry_delay: float = 1.0,
        max_quality_retries: int = 3,
        max_regenerations: int = 2,
        pause_on_approval: bool = False,
        media_stage: Callable[[GateContext | dict[str, Any]], None] | None = None,
        wait_for_hitl: bool = True,
        gate_timeout_s: float = 0.0,
    ) -> None:
        """Initialize the gate engine with an ordered list of gates.

        Args:
            gates: Ordered list of BaseGate instances to execute sequentially.
            hooks: Optional lifecycle observers notified at each gate event.
            max_retries: Max retry attempts for gates with failure_mode="retry".
            retry_delay: Base delay in seconds for exponential backoff.
            max_quality_retries: Max quality retry attempts for gates that
                return ``passed=False`` with ``failure_mode='retry'``.
            max_regenerations: Max content regeneration attempts when level 1
                quality retries are exhausted.  Default: 2.
            pause_on_approval: When ``True``, gates with ``requires_approval``
                in their context will pause after execution and wait for an
                external call to ``resume()``.  Default: ``False`` (backward
                compatible).
            media_stage: Optional callback invoked **once**, right before the
                first ``V*`` gate runs, so video/audio gates inspect artifacts
                this pipeline actually produced (TTS audio, transcription,
                SRT, rendered video) rather than the declared field defaults.
                ``None`` (default) disables it, leaving every existing caller
                unchanged.  Exceptions raised by the callback are logged and
                swallowed — an unavailable media engine must never crash the
                gate loop; the affected gates then report ``skipped`` (see
                ``gates/_result.missing_input_result``).
            wait_for_hitl: When ``True`` (default), block at a gate returning
                ``awaiting_hitl`` until a human decides.  When ``False``, never
                block — consume a delivered decision or park the run.
            gate_timeout_s: Soft watchdog per gate execution in seconds (#733).
                ``0`` (default) disables it.  On expiry the gate fails
                deterministically (``soft_timeout: True``) and the engine
                proceeds per the gate's ``failure_mode``.
        """
        self._gates = list(gates)
        self._hooks: list[GateHook] = list(hooks) if hooks else []
        self._max_retries = max_retries
        self._retry_delay = retry_delay
        self._max_quality_retries = max_quality_retries
        self._max_regenerations = max_regenerations
        self._pause_on_approval = pause_on_approval
        self._media_stage = media_stage
        self._wait_for_hitl = wait_for_hitl
        self._gate_timeout_s = float(gate_timeout_s)
        # Per-gate approval coordination (thread-safe via lock + Event).
        self._approval_events: dict[str, threading.Event] = {}
        self._approval_results: dict[str, dict[str, Any]] = {}
        self._approval_lock = threading.Lock()
        # Per-run gate-diff sequence counters, keyed by gate name
        # (todo 8: <gate>_<seq>.json under .automedia/gate_diffs/).
        self._gate_diff_seq: dict[str, int] = {}
        # Sub-engines created by level-2 regeneration inherit this flag so
        # the outer engine can tell reject-halts from mere retry exhaustion.
        self._hitl_rejected_halt = False
        # Set when this run parked at a HITL gate instead of blocking
        # (wait_for_hitl=False).  The runner reads it to report status
        # "awaiting_review".
        self._hitl_awaiting = False

    @property
    def hitl_awaiting(self) -> bool:
        """Whether the run parked at a HITL gate awaiting a human decision."""
        return self._hitl_awaiting

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _invoke_media_stage(self, gate_context: GateContext | dict[str, Any]) -> None:
        """Run the media-production callback, swallowing any failure.

        中文说明：媒体产出是"尽力而为"的阶段——外部命令（edge-tts / whisper /
        ffmpeg）缺失、引擎不可用或渲染报错时，本阶段必须静默降级：依赖其产物的
        V 门随后报 ``skipped``（见 ``gates/_result.missing_input_result``），而
        不是让整个门循环崩溃。因此这里的异常只记告警。

        Args:
            gate_context: 门之间共享的上下文（回调就地写入产物路径）。
        """
        if self._media_stage is None:
            return
        try:
            self._media_stage(gate_context)
        except Exception as exc:
            log.warning("gate_engine.media_stage_failed", error=str(exc))

    def _resolve_awaiting_hitl(
        self,
        result: dict[str, Any],
        gate_name: str,
        gate_context: GateContext | dict[str, Any],
        duration: float,
        progress: PipelineProgress | None,
    ) -> Literal["approved", "rejected", "parked"]:
        """Resolve a gate that reported ``awaiting_hitl``.

        Returns ``"parked"`` when the engine is configured not to block and no
        decision has been delivered yet: the caller stops the run and the runner
        reports ``status="awaiting_review"``.  Returns ``"approved"`` or
        ``"rejected"`` once a decision is known — from the blocking wait, or,
        when blocking is disabled, from a single non-blocking poll.  A rejection
        also flips *result* to the stop-failure shape and sets
        ``_hitl_rejected_halt`` so the pipeline halts exactly like a failed
        ``stop`` gate.

        A gate that omits ``on_timeout`` defaults to ``"reject"``: an undecided
        pause must fail closed, and only an explicit ``approve`` (gate result,
        ``gate_engine.hitl_on_timeout``, or ``--hitl-on-timeout``) may let an
        unreviewed run through.
        """
        if progress:
            progress.on_gate_awaiting_hitl(gate_name)

        project_dir = _hitl_project_dir(gate_context)

        if self._wait_for_hitl and progress is not None:
            hitl_ok = progress.wait_for_hitl(
                project_dir=project_dir,
                timeout=result.get("timeout_s", HITL_DEFAULT_TIMEOUT_S),
                on_timeout=str(result.get("on_timeout", "reject")),
            )
        else:
            delivered = (
                progress.poll_hitl_decision(project_dir)
                if progress
                else consume_hitl_decision_file(project_dir)
            )
            if delivered is None:
                self._hitl_awaiting = True
                result["_hitl_awaiting"] = True
                if progress:
                    progress.on_gate_end(gate_name, True, duration, detail="awaiting human review")
                return "parked"
            hitl_ok = delivered

        result["_hitl_approved"] = hitl_ok
        if not hitl_ok:
            result["passed"] = False
            result["error"] = result.get("error") or f"gate {gate_name} rejected by human review"
            self._hitl_rejected_halt = True
            return "rejected"
        return "approved"

    def _dispatch_before(self, gate_name: str, context: GateContext | dict[str, Any]) -> None:
        """Notify all registered hooks that *gate_name* is about to run."""
        log.debug("hooks.dispatch_before", gate_name=gate_name, hook_count=len(self._hooks))
        ctx = context.to_dict() if isinstance(context, GateContext) else context
        for hook in self._hooks:
            try:
                hook.before_gate(gate_name, ctx)
            except Exception as exc:
                log.warning(
                    "hooks.before_failed",
                    hook=type(hook).__name__,
                    gate_name=gate_name,
                    error=str(exc),
                )

    def _dispatch_after(
        self, gate_name: str, context: GateContext | dict[str, Any], result: dict[str, Any]
    ) -> None:
        """Notify all registered hooks that *gate_name* completed successfully."""
        log.debug("hooks.dispatch_after", gate_name=gate_name, hook_count=len(self._hooks))
        ctx = context.to_dict() if isinstance(context, GateContext) else context
        for hook in self._hooks:
            try:
                hook.after_gate(gate_name, ctx, result)
            except Exception as exc:
                log.warning(
                    "hooks.after_failed",
                    hook=type(hook).__name__,
                    gate_name=gate_name,
                    error=str(exc),
                )

    def _dispatch_failed(
        self, gate_name: str, context: GateContext | dict[str, Any], error: Exception
    ) -> None:
        """Notify all registered hooks that *gate_name* raised an exception."""
        log.debug(
            "hooks.dispatch_failed",
            gate_name=gate_name,
            error=str(error),
            hook_count=len(self._hooks),
        )
        ctx = context.to_dict() if isinstance(context, GateContext) else context
        for hook in self._hooks:
            try:
                hook.on_gate_failed(gate_name, ctx, error)
            except Exception as exc:
                log.warning(
                    "hooks.failed_failed",
                    hook=type(hook).__name__,
                    gate_name=gate_name,
                    error=str(exc),
                )

    def _gate_requires_approval(
        self, gate_name: str, gate_context: GateContext | dict[str, Any]
    ) -> bool:
        """Check whether *gate_name* needs approval before continuing.

        Returns ``True`` only when ``pause_on_approval`` is enabled AND
        the gate context indicates this gate requires approval.
        ``requires_approval`` can be a boolean (applies to all gates) or
        a sequence of gate names (applies only to named gates).
        """
        if not self._pause_on_approval:
            return False
        ra = gate_context.get("requires_approval", False)
        if isinstance(ra, list | tuple | set):
            return gate_name in ra
        return bool(ra)

    def _apply_modified_content(
        self,
        gate_name: str,
        gate_context: GateContext | dict[str, Any],
        result: dict[str, Any],
        apply_state: dict[str, Any],
    ) -> None:
        """Apply a failing attempt's ``modified_content`` into the main flow.

        Content gates (G1 humanizer, G2 copy review) emit ``modified_content``
        ONLY when their checks fail (``passed=False``), so the apply point is
        the quality-retry loop — the retry must evaluate the improved text
        instead of the original.  The applied change is also persisted to the
        current draft file registered by CW in ``gate_context["output_files"]``
        (type ``"article"``), so the on-disk draft in ``01_content/drafts/``
        matches what downstream gates consume.

        *apply_state* snapshots the pre-apply content and draft text on the
        first apply so :meth:`_rollback_applied_content` can restore them when
        the gate ultimately fails through all retries — a failed chain must
        never leave a rewrite behind as final content (no partial write).

        md5 consequence: rewriting the draft post-CW invalidates the CW md5
        recorded by the md5 hook (runner ``_record_gate_md5s``).  After
        applying a rewrite we refresh that record so downstream gate md5
        comparisons do not go stale.  We only refresh when a CW record already
        exists — a standalone engine run without md5 state must not gain one
        as a side effect.  Rolling back restores the original draft bytes,
        which restores the original md5 too (re-recorded for symmetry).

        Note: ``after_gate`` hook observers dispatched for the *failing*
        attempt see the pre-apply content — acceptable, hooks observe gate
        events, not the retry-apply handoff.

        Before the rewrite is applied, a per-gate diff record is persisted to
        ``<project_dir>/.automedia/gate_diffs/<gate>_<seq>.json`` (texts only —
        before/after content plus the failing result's per-check reasons; the
        unified diff is computed at render time).  The rewrite is also carried
        as an entry in the record's ``candidates[]`` (#637) so a chain of
        candidates stays inspectable even though only the applied text lands
        in the flow.  A write failure never fails the pipeline.

        An explicit allowlist scopes this to the main content flow so a
        D-gate/P-gate style platform rewrite (which also emits
        ``modified_content``) can never clobber the master draft — and, by the
        same guard, produces no diff record either.
        """
        rewrite = result.get("modified_content")
        if not rewrite or gate_name not in _CONTENT_GATES_WITH_REWRITE:
            return

        before = gate_context.get("content", "")

        # First apply snapshots the pre-apply state.  Keyed on the snapshot
        # marker rather than dict emptiness: the gate may have written its
        # rewrite-budget counters (#651) into this same shared dict before
        # the first apply — those must not suppress the snapshot.
        if "original_content" not in apply_state:
            apply_state["original_content"] = gate_context.get("content", "")
            apply_state["gate_name"] = gate_name
            draft_path = self._resolve_current_draft(gate_context)
            if draft_path is not None:
                try:
                    with open(draft_path, encoding="utf-8") as fh:
                        apply_state["original_draft"] = fh.read()
                    apply_state["draft_path"] = draft_path
                except OSError as exc:
                    # Cannot snapshot → cannot restore → do not touch the
                    # draft at all; apply into context only.
                    log.warning(
                        "gate.modified_content_draft_unreadable",
                        gate_name=gate_name,
                        draft_path=draft_path,
                        error=str(exc),
                    )

        # Record this rewrite as a retry candidate BEFORE applying (#637).
        # Without a per-attempt record the chain only keeps the first-apply
        # original and the last applied rewrite, so "which candidate was
        # best" is unanswerable and the last round always wins.
        apply_state.setdefault("candidates", []).append(
            {
                "attempt": int(gate_context.get("_quality_retry_count", 1) or 1),
                "gate": gate_name,
                "chars": len(rewrite),
                "content": rewrite,
            }
        )

        gate_context["content"] = rewrite
        apply_state["applied"] = True
        try:
            self._write_gate_diff_record(
                gate_name=gate_name,
                gate_context=gate_context,
                before=str(before),
                after=str(rewrite),
                result=result,
                applied=True,
                candidates=list(apply_state.get("candidates") or []),
            )
        except Exception as exc:  # diff capture must never fail the pipeline
            log.warning("gate.diff_record.write_failed", gate_name=gate_name, error=str(exc))
        log.info(
            "gate.modified_content_applied",
            gate_name=gate_name,
            content_length=len(rewrite),
        )

        draft_path = apply_state.get("draft_path")
        if draft_path is None:
            log.warning(
                "gate.modified_content_draft_missing",
                gate_name=gate_name,
                hint="no article output_file registered; context updated only",
            )
            return
        try:
            with open(draft_path, "w", encoding="utf-8") as fh:
                fh.write(rewrite)
        except OSError as exc:
            # Context carries the improved text either way; the pipeline must
            # not fail because the draft rewrite could not be persisted.
            log.error(
                "gate.modified_content_draft_write_failed",
                gate_name=gate_name,
                draft_path=str(draft_path),
                error=str(exc),
            )
            return

        self._refresh_cw_md5(gate_name, gate_context, draft_path)

    def _rollback_applied_content(
        self,
        gate_context: GateContext | dict[str, Any],
        apply_state: dict[str, Any],
        result: dict[str, Any] | None = None,
    ) -> None:
        """Restore context and draft to their pre-apply state.

        Called when a content gate fails through all quality retries (or an
        exception aborts the retry chain): the failed chain's rewrites must
        not survive as final content — the pipeline failure state must match
        the pre-change behavior exactly (no partial write).  Downstream
        consumers treat the draft as quality-checked output, so the restore
        is unconditional once the chain failed.

        When *result* carries the final failing attempt's ``modified_content``
        and no diff record was written during the retry chain (i.e. the chain
        aborted before any apply), that would-be rewrite is still recorded
        with ``applied=False`` so the director can see what the gate wanted to
        change — a failed chain never promotes the rewrite, but the record
        preserves it.  When rewrites WERE applied during the chain, the last
        failing attempt's unapplied rewrite is recorded with ``applied=False``
        BEFORE the restore, so the director also sees the final attempt that
        exhausted the budget (and still sees every applied rewrite, whose
        records were written at apply time with ``applied=True``).  Every
        candidate the chain produced is carried in the record's
        ``candidates[]`` (#637) — diagnostics only; the content flow keeps
        the original.
        """
        rewrite = (result or {}).get("modified_content")
        if (
            rewrite
            and apply_state.get("gate_name") in _CONTENT_GATES_WITH_REWRITE
            and not apply_state.get("final_attempt_recorded")
        ):
            applied = bool(apply_state.get("applied"))
            try:
                self._write_gate_diff_record(
                    gate_name=str(apply_state.get("gate_name", "")),
                    gate_context=gate_context,
                    before=str(
                        apply_state.get("original_content", "")
                        if not applied
                        else gate_context.get("content", "")
                    ),
                    after=str(rewrite),
                    result=result or {},
                    applied=False,
                    candidates=list(apply_state.get("candidates") or []),
                )
            except Exception as exc:  # diff capture must never fail the pipeline
                log.warning(
                    "gate.diff_record.write_failed",
                    gate_name=str(apply_state.get("gate_name", "")),
                    error=str(exc),
                )
            apply_state["final_attempt_recorded"] = True
        if not apply_state.get("applied"):
            return
        gate_context["content"] = apply_state.get("original_content", "")
        draft_path = apply_state.get("draft_path")
        original_draft = apply_state.get("original_draft")
        if draft_path is None or original_draft is None:
            return
        try:
            with open(draft_path, "w", encoding="utf-8") as fh:
                fh.write(original_draft)
        except OSError as exc:
            log.error(
                "gate.modified_content_rollback_failed",
                draft_path=str(draft_path),
                error=str(exc),
            )
            return
        # The restored bytes match the original CW md5 again; re-record in
        # case the apply step refreshed the record with the rewrite's md5.
        self._refresh_cw_md5("CW", gate_context, draft_path)
        apply_state.clear()

    def _next_gate_diff_seq(self, gate_name: str) -> int:
        """Next per-run sequence number for *gate_name*'s diff records."""
        seq = self._gate_diff_seq.get(gate_name, 0) + 1
        self._gate_diff_seq[gate_name] = seq
        return seq

    def _write_gate_diff_record(
        self,
        *,
        gate_name: str,
        gate_context: GateContext | dict[str, Any],
        before: str,
        after: str,
        result: dict[str, Any],
        applied: bool,
        candidates: list[dict[str, Any]] | None = None,
    ) -> None:
        """Persist one original-vs-modified diff record for *gate_name*.

        Writes ``<project_dir>/.automedia/gate_diffs/<gate>_<seq>.json`` with
        the pre-change content, the rewrite, the failing result's per-check
        reasons, and the applied flag.          TEXTS ONLY — the unified diff is
        computed at render time, never stored.

        *candidates* (#637) carries the retry chain's rewrite candidates —
        each entry ``{attempt, chars, content}`` — so the candidate bodies
        stay inspectable in the diff records even though a failed chain never
        promotes any of them into the content flow.  Entries are individually
        capped at the same per-record size limit.
        """
        try:
            project_dir = str(gate_context.get("project_dir", "") or "")
            if not project_dir:
                return

            max_chars = _GATE_DIFF_MAX_CHARS
            truncated = len(before) > max_chars or len(after) > max_chars
            if truncated:
                log.warning(
                    "gate.diff_record.truncated",
                    gate_name=gate_name,
                    before_len=len(before),
                    after_len=len(after),
                    max_chars=max_chars,
                )
                before = before[:max_chars]
                after = after[:max_chars]

            record: dict[str, Any] = {
                "gate": gate_name,
                "timestamp": datetime.now(UTC).isoformat(),
                "before": before,
                "after": after,
                "reasons": result.get("checks", []),
                "error": result.get("error"),
                "applied": applied,
                "truncated": truncated,
            }
            if candidates:
                capped: list[dict[str, Any]] = []
                for c in candidates:
                    content = str(c.get("content", ""))
                    over = len(content) > max_chars
                    capped.append(
                        {
                            "attempt": int(c.get("attempt", 0)),
                            "chars": int(c.get("chars", 0)),
                            "content": content[:max_chars] if over else content,
                            "truncated": over,
                        }
                    )
                record["candidates"] = capped

            diffs_dir = Path(project_dir) / ".automedia" / "gate_diffs"
            diffs_dir.mkdir(parents=True, exist_ok=True)
            seq = self._next_gate_diff_seq(gate_name)
            path = diffs_dir / f"{gate_name}_{seq}.json"
            path.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
            log.info(
                "gate.diff_record.written",
                gate_name=gate_name,
                path=str(path),
                applied=applied,
            )
        except Exception as exc:  # diff capture must never fail the pipeline
            log.warning(
                "gate.diff_record.write_failed",
                gate_name=gate_name,
                error=str(exc),
            )

    @staticmethod
    def _refresh_cw_md5(
        gate_name: str,
        gate_context: GateContext | dict[str, Any],
        draft_path: str,
    ) -> None:
        """Re-record the CW md5 entry for *draft_path* when one already exists.

        Rewriting the draft post-CW invalidates the CW md5 recorded by the
        md5 hook; refreshing keeps downstream comparisons from going stale.
        Guarded: never creates md5 state as a side effect.
        """
        try:
            from automedia.core.md5_tracker import get_pipeline_md5, record_md5

            project_dir = gate_context.get("project_dir", "")
            if project_dir and get_pipeline_md5(project_dir).get("gates", {}).get("CW"):
                record_md5(project_dir, "CW", draft_path)
        except (OSError, FileNotFoundError, ValueError) as exc:
            log.warning(
                "gate.modified_content_md5_refresh_failed",
                gate_name=gate_name,
                error=str(exc),
            )

    @staticmethod
    def _resolve_current_draft(
        gate_context: GateContext | dict[str, Any],
    ) -> str | None:
        """Return the current article draft path from ``output_files``.

        CW is the only writer of ``01_content/drafts/`` and registers its
        output as ``{"type": "article", "path": ...}``.  Returns ``None``
        when no article entry exists (e.g. engine runs without CW).
        """
        output_files = gate_context.get("output_files") or []
        if not isinstance(output_files, list):
            return None
        for entry in reversed(output_files):
            if isinstance(entry, dict) and entry.get("type") == "article":
                path = entry.get("path")
                if path:
                    return str(path)
        return None

    # ------------------------------------------------------------------
    # Soft watchdog (issue #733) — opt-in per-gate wall-clock bound
    # ------------------------------------------------------------------

    def _execute_gate_once(
        self,
        gate: BaseGate,
        gate_context: GateContext | dict[str, Any],
        gate_name: str,
    ) -> dict[str, Any]:
        """Run ONE gate execution, through the soft watchdog when enabled.

        With ``gate_timeout_s <= 0`` this is a plain direct call — byte
        identical to the historical behavior.  When the watchdog is on, the
        gate runs in a worker thread; on expiry a deterministic failed
        result with ``soft_timeout`` + ``non_retryable`` is returned (the
        engine's existing non-retryable branch skips the quality-retry
        loop, and ``failure_mode`` still routes stop/retry as before).  The
        executor is shut down WITHOUT waiting — an abandoned gate thread is
        not interrupted; the LLM client's socket-level timeouts (#733) reap
        it.
        """
        if self._gate_timeout_s <= 0:
            return gate.execute(gate_context)
        start = time.monotonic()
        executor = ThreadPoolExecutor(max_workers=1)
        try:
            future = executor.submit(gate.execute, gate_context)
            return future.result(timeout=self._gate_timeout_s)
        except FutureTimeoutError:
            duration = time.monotonic() - start
            log.error(
                "gate.soft_timeout",
                gate_name=gate_name,
                timeout_s=self._gate_timeout_s,
                duration_s=duration,
            )
            message = (
                f"gate soft timeout exceeded ({duration:.1f}s elapsed, "
                f"limit {self._gate_timeout_s:.0f}s)"
            )
            return {
                "passed": False,
                "gate": gate_name,
                "error": message,
                "duration_s": duration,
                "soft_timeout": True,
                # A hung gate is not a quality defect: re-running with
                # quality feedback cannot converge — skip level-1 retries.
                "non_retryable": True,
                "non_retryable_reason": "soft timeout",
            }
        finally:
            executor.shutdown(wait=False)

    # ------------------------------------------------------------------
    # Retry helper
    # ------------------------------------------------------------------

    def _execute_gate_with_retry(
        self,
        gate: BaseGate,
        gate_context: GateContext | dict[str, Any],
        fm: str,
        gate_name: str,
        progress: PipelineProgress | None = None,
    ) -> dict[str, Any]:
        """Execute *gate* with tenacity retry for transient exceptions.

        Only applies when ``fm == "retry"``.  Permanent and unknown
        exceptions are never retried — they propagate immediately.
        """
        if fm != "retry":
            return self._execute_gate_once(gate, gate_context, gate_name)

        _attempt_counter = {"n": 0}

        def _before_sleep(retry_state: tenacity.RetryCallState) -> None:
            """Log retry attempt info and update progress before sleeping."""
            _attempt_counter["n"] += 1
            attempt = _attempt_counter["n"]
            delay = float(retry_state.upcoming_sleep or 0)
            exc = retry_state.outcome.exception() if retry_state.outcome else None
            log.info(
                "gate.retry.attempt",
                gate_name=gate_name,
                attempt=attempt,
                max_retries=self._max_retries,
                delay_s=delay,
                error=str(exc) if exc else "",
            )
            if progress:
                progress.on_gate_end(
                    gate_name,
                    False,
                    0.0,
                    attempt_number=_attempt_counter["n"],
                    retry_level="tenacity",
                )
                progress.on_gate_start(
                    gate_name,
                    attempt_number=_attempt_counter["n"] + 1,
                    retry_level="tenacity",
                )

        retryer = tenacity.Retrying(
            stop=tenacity.stop_after_attempt(self._max_retries),
            wait=tenacity.wait_exponential(multiplier=self._retry_delay),
            retry=tenacity.retry_if_exception_type(_TRANSIENT_EXCEPTIONS),
            before_sleep=_before_sleep,
            reraise=True,
        )
        result = retryer(
            lambda ctx: self._execute_gate_once(gate, ctx, gate_name),
            gate_context,
        )

        if _attempt_counter["n"] > 0:
            result.setdefault("retry_count", _attempt_counter["n"])
        return result

    # ------------------------------------------------------------------
    # Level 2: content regeneration (re-run from the failing gate or CW)
    # ------------------------------------------------------------------

    def _index_of_gate(self, gate_name: str) -> int | None:
        """Return the position of *gate_name* in this engine, or ``None``."""
        for i, gate in enumerate(self._gates):
            if gate.gate_name == gate_name:
                return i
        return None

    def _handle_level2_regeneration(
        self,
        gate_context: GateContext | dict[str, Any],
        failed_gate_name: str,
        failure_result: dict[str, Any],
        progress: PipelineProgress | None = None,
    ) -> tuple[bool, list[dict[str, Any]]]:
        """Level 2 recovery — regenerate content, or resume at the failing gate.

        Increments ``gate_context["_regeneration_count"]`` and, when the
        count is below ``_max_regenerations``, re-runs gates with
        ``gate_context["failure_feedback"]`` set so the content writer
        receives information about what failed.

        Restart point (#761): a publish-only gate (``P*``) or an
        ``_NO_REGEN_GATES`` gate that failed re-runs from **its own index**
        with content and draft left intact — rewriting the article cannot
        fix a publish-stage defect.  Every other gate keeps the historical
        behaviour: clear the content and rewrite from CW.

        When the regeneration budget is exhausted, sets
        ``gate_context["_level2_exhausted"] = True`` (and records the
        escalation) and returns ``(False, [])``; the caller turns that into
        an explicit failure record.

        Returns
        -------
        tuple[bool, list[dict]]
            ``(all_ok, results)`` where *results* covers the gates re-run
            by this pass (from the failing gate or from CW to the end).
        """
        _local_max_regen = gate_context.get("max_regenerations", self._max_regenerations)
        current = gate_context.get("_regeneration_count", 0)
        if current >= _local_max_regen:
            gate_context["_level2_exhausted"] = True

            # Populate _escalated_gates for H0 human escalation (Task 20)
            escalated: list[dict[str, Any]] = gate_context.setdefault(  # type: ignore[typeddict-unknown-key]  # _escalated_gates is not a key in GateContext TypedDict
                "_escalated_gates", []
            )
            escalated.append(
                {
                    "gate_name": failed_gate_name,
                    "error": failure_result.get("error", "unknown"),
                    "regeneration_count": current,
                }
            )

            log.warning(
                "engine.level2.exhausted",
                regenerations_attempted=current,
                max_regenerations=_local_max_regen,
                failed_gate=failed_gate_name,
                escalated_gates=list(escalated),
            )
            return False, []

        new_count = current + 1
        gate_context["_regeneration_count"] = new_count

        feedback: dict[str, Any] = {
            "failed_gate": failed_gate_name,
            "error": failure_result.get("error", "unknown"),
            "regeneration_attempt": new_count,
            "max_regenerations": _local_max_regen,
        }
        gate_context["failure_feedback"] = feedback

        log.info(
            "engine.level2.regeneration",
            failed_gate=failed_gate_name,
            attempt=new_count,
            max_regenerations=_local_max_regen,
            error=feedback["error"],
        )

        # Decide where this pass restarts (#761).  A publish-only gate (P*)
        # or an _NO_REGEN_GATES gate failing says nothing about the draft:
        # restarting at CW would burn a full rewrite to fix something the
        # content cannot fix.  Every other gate keeps the historical
        # behaviour — clear the content and rewrite from CW.
        failed_idx = self._index_of_gate(failed_gate_name)
        if failed_idx is not None and (
            failed_gate_name in self._NO_REGEN_GATES
            or failed_gate_name.startswith(self._PUBLISH_ONLY_REGEN_PREFIXES)
        ):
            start_idx = failed_idx
            log.info(
                "engine.level2.resume_at_failed_gate",
                failed_gate=failed_gate_name,
                start_index=start_idx,
                gates_remaining=len(self._gates) - start_idx,
            )
        else:
            if failed_idx is None:
                log.warning(
                    "engine.level2.failed_gate_not_found",
                    failed_gate=failed_gate_name,
                    hint="falling back to a full regeneration from CW",
                )
            cw_idx = self._index_of_gate("CW")
            if cw_idx is None:
                log.error(
                    "engine.level2.no_cw_gate",
                    hint="Cannot regenerate without a CW gate in the list",
                )
                return False, []
            start_idx = cw_idx
            # Clear content fields so CW regenerates fresh content
            gate_context["content"] = ""
            gate_context["draft"] = None
            # The media stage is one-shot per pipeline run: the runner records
            # ``_media_stage_done`` on this shared context.  Rewritten content
            # invalidates the audio/subtitles/video produced from the old
            # draft, so clear the marker and let the sub-run's media stage
            # actually re-produce them before the V gates inspect them again
            # (#825).  Deliberately not done on the resume-at-gate branch
            # above: there the content is unchanged, so its media stays valid.
            gate_context["_media_stage_done"] = False

        # Build a sub-engine with the remaining gates and re-run
        sub_gates = self._gates[start_idx:]
        sub_engine = GateEngine(
            gates=sub_gates,
            hooks=self._hooks,
            max_retries=self._max_retries,
            retry_delay=self._retry_delay,
            max_quality_retries=self._max_quality_retries,
            max_regenerations=_local_max_regen,
            wait_for_hitl=self._wait_for_hitl,
            # The sub-run re-executes the V gates, so it needs the same media
            # producer as the parent.  Without it the media stage never fired
            # and every V gate reported ``skipped`` ("no video artifact to
            # inspect") while the runner's finalize pass produced mp3/srt/mp4
            # afterwards — i.e. the video was never inspected at all (#374).
            media_stage=self._media_stage,
        )
        sub_ok, sub_results = sub_engine._run(
            gate_context,
            early_stop=True,
            progress=progress,
        )
        # Propagate a human rejection (or a park) out of the sub-run: a
        # rejected HITL gate is a director decision, not a recoverable
        # quality failure, and a parked gate must park the whole pipeline.
        if sub_engine._hitl_rejected_halt:
            self._hitl_rejected_halt = True
        if sub_engine._hitl_awaiting:
            self._hitl_awaiting = True

        return sub_ok, sub_results  # type: ignore[return-value]  # sub_engine._run() returns union; cannot narrow on early_stop param

    # ------------------------------------------------------------------
    # Private gate execution loop
    # ------------------------------------------------------------------

    def _run(
        self,
        gate_context: GateContext | dict[str, Any],
        *,
        early_stop: bool = True,
        progress: PipelineProgress | None = None,
    ) -> tuple[bool, list[dict[str, Any]]] | list[dict[str, Any]]:
        """Execute gates sequentially. Returns ``(success, results)`` when
        *early_stop* is ``True``, or just *results* when ``False``."""
        results: list[dict[str, Any]] = []
        total_gates = len(self._gates)

        _gate_loop_idx = 0
        # The media stage fires at most once per run: one production pass, many
        # V gates inspecting it.  Kept local so each _run() starts fresh.
        _media_stage_done = False
        # Gates that failed earlier in this run.  A gate may declare explicit
        # ``requires_upstream`` dependencies; when one of them failed it is
        # recorded as ``skipped:upstream-<gate>`` rather than silently dropped
        # (#626).  Gates without declared dependencies still run and report
        # their own verdict.
        _failed_gates: set[str] = set()
        while _gate_loop_idx < len(self._gates):
            gate = self._gates[_gate_loop_idx]
            gate_idx = _gate_loop_idx + 1
            gate_name = gate.gate_name
            gate_context["_gate_name"] = gate_name
            gate_context["_quality_retry_count"] = 0  # Reset per gate for quality retry tracking
            # Snapshot/rollback state for modified_content applies in the
            # quality-retry branch (no partial writes on exhausted retries).
            _rewrite_apply_state: dict[str, Any] = {}
            # Expose the SAME dict to gates (#639/#651): G1's rewrite budget
            # counters live in it, reachable via gate_context, so they persist
            # across this gate's quality-retry rounds and die with the gate —
            # no module-level globals.  Rebound per gate, so counters reset.
            gate_context["_rewrite_apply_state"] = _rewrite_apply_state

            # NEW: Check cancellation
            if progress and progress.is_cancelled():
                log.warning("gate_engine.cancelled", gate_name=gate_name)
                break

            # NEW: Check skip flag
            if progress and progress.consume_skip_gate() == gate_name:
                log.info("gate_engine.skipped", gate_name=gate_name)
                if progress:
                    progress.on_gate_end(gate_name, True, 0.0, detail="skipped via MCP")
                _gate_loop_idx += 1
                continue

            # NEW: Wait if paused (between gates, not during a gate)
            if progress and not progress.wait_if_paused():
                break  # cancelled during pause

            # Explicit upstream dependency: a gate that cannot judge anything
            # because a gate it declares as required already failed is recorded
            # as a first-class skip (with the reason), never silently dropped.
            _missing_upstream = [
                upstream
                for upstream in getattr(gate, "requires_upstream", ())
                if upstream in _failed_gates
            ]
            if _missing_upstream:
                upstream = _missing_upstream[0]
                skip_reason = f"skipped:upstream-{upstream.lower()}"
                skip_result: dict[str, Any] = {
                    "passed": True,
                    "gate": gate_name,
                    "status": "skipped",
                    "skip_reason": skip_reason,
                    "reason": (
                        f"{gate_name} requires upstream gate {upstream}, which failed "
                        f"earlier in this run; its own verdict is unavailable "
                        f"({skip_reason})"
                    ),
                }
                log.info(
                    "gate_engine.skipped_upstream",
                    gate_name=gate_name,
                    upstream=upstream,
                    skip_reason=skip_reason,
                )
                results.append(skip_result)
                if progress:
                    progress.on_gate_end(gate_name, True, 0.0, detail=skip_result["reason"])
                _gate_loop_idx += 1
                continue

            # Media production: a V gate inspects artifacts this pipeline must
            # produce first (TTS audio, transcription, SRT, rendered video).
            # The hook fires once, immediately before the *first* V gate, so
            # those gates see real artifacts instead of declared field defaults.
            # A run with no V gate never fires it — the runner's finalize step
            # covers those modes.  Failure is non-fatal: see
            # :meth:`_invoke_media_stage` (the gates then report ``skipped``).
            if (
                self._media_stage is not None
                and not _media_stage_done
                and gate_name.startswith("V")
            ):
                _media_stage_done = True
                self._invoke_media_stage(gate_context)

            # Backward compatibility: accept "rewrite" → map to "retry"
            fm = gate.failure_mode
            if fm == "rewrite":
                warnings.warn(
                    f"failure_mode='rewrite' is deprecated for gate '{gate_name}', "
                    f"use failure_mode='retry' instead.",
                    DeprecationWarning,
                    stacklevel=2,
                )
                fm = "retry"

            log.info(
                "gate.start",
                gate_name=gate_name,
                gate_idx=gate_idx,
                total_gates=total_gates,
                failure_mode=fm,
            )

            if progress:
                progress.on_gate_start(gate_name)

            self._dispatch_before(gate_name, gate_context)
            start = time.monotonic()

            try:
                result = self._execute_gate_with_retry(
                    gate,
                    gate_context,
                    fm,
                    gate_name,
                    progress,
                )
                duration = time.monotonic() - start
                result["duration_s"] = duration
                results.append(result)

                # HITL: when gate returns awaiting_hitl, pause for human review
                if result.get("status") == "awaiting_hitl":
                    hitl_outcome = self._resolve_awaiting_hitl(
                        result, gate_name, gate_context, duration, progress
                    )
                    if hitl_outcome == "parked":
                        if early_stop:
                            return _verdict_from_results(results), results
                        return results

                passed = result.get("passed", True)
                if progress:
                    progress.on_gate_end(
                        gate_name, passed, duration, detail=result.get("error", "")
                    )

                if passed:
                    log.info("gate.passed", gate_name=gate_name, duration_s=duration)
                    self._dispatch_after(gate_name, gate_context, result)
                else:
                    result["failure_reason"] = _failure_reason(result)
                    log.warning(
                        "gate.failed",
                        gate_name=gate_name,
                        duration_s=duration,
                        failure_mode=fm,
                        failure_reason=result["failure_reason"],
                    )
                    if fm == "stop":
                        self._dispatch_after(gate_name, gate_context, result)
                        if early_stop:
                            return False, results
                        return results

                    # Non-retryable failure (#640): the gate's own verdict
                    # says the findings are structural/style-level and no
                    # rewrite can fix them — skip the quality-retry loop
                    # entirely instead of burning the remaining budget on
                    # attempts that can never converge.
                    if result.get("non_retryable"):
                        result["retries_skipped"] = True
                        log.warning(
                            "gate.non_retryable",
                            gate_name=gate_name,
                            reason=result.get("non_retryable_reason"),
                        )

                    # Level 1: quality-feedback retry.  A gate's own
                    # ``max_quality_retries`` ClassVar wins when not None.
                    _gate_max_quality = getattr(gate, "max_quality_retries", None)
                    _local_max_quality = (
                        _gate_max_quality
                        if _gate_max_quality is not None
                        else gate_context.get("max_quality_retries", self._max_quality_retries)
                    )
                    _quality_attempt = 0
                    while _quality_attempt < _local_max_quality and not result.get("non_retryable"):
                        _quality_attempt += 1
                        gate_context["_quality_retry_count"] = _quality_attempt
                        _remaining = _local_max_quality - _quality_attempt

                        # Apply the previous failing attempt's rewrite BEFORE
                        # the re-execution so the retry evaluates the improved
                        # text (G1/G2 emit modified_content only on failure).
                        self._apply_modified_content(
                            gate_name, gate_context, result, _rewrite_apply_state
                        )

                        log.info(
                            "gate.quality_retry",
                            gate_name=gate_name,
                            attempt=_quality_attempt,
                            max_quality_retries=_local_max_quality,
                            remaining=_remaining,
                            failure_reason=_failure_reason(result) or "quality check failed",
                        )

                        if progress:
                            progress.on_gate_end(
                                gate_name,
                                False,
                                0.0,
                                attempt_number=_quality_attempt,
                                retry_level="quality",
                            )
                            progress.on_gate_start(
                                gate_name,
                                attempt_number=_quality_attempt + 1,
                                retry_level="quality",
                            )

                        start = time.monotonic()
                        try:
                            result = self._execute_gate_with_retry(
                                gate,
                                gate_context,
                                fm,
                                gate_name,
                                progress,
                            )
                            duration = time.monotonic() - start
                            result["duration_s"] = duration
                            result["quality_retry_count"] = _quality_attempt
                            results[-1] = result

                            if result.get("status") == "awaiting_hitl":
                                hitl_outcome = self._resolve_awaiting_hitl(
                                    result, gate_name, gate_context, duration, progress
                                )
                                if hitl_outcome == "parked":
                                    if early_stop:
                                        return _verdict_from_results(results), results
                                    return results

                            passed = result.get("passed", True)
                            if progress:
                                progress.on_gate_end(
                                    gate_name,
                                    passed,
                                    duration,
                                    detail=result.get("error", ""),
                                    attempt_number=_quality_attempt,
                                    retry_level="quality",
                                )

                            if passed:
                                log.info(
                                    "gate.passed",
                                    gate_name=gate_name,
                                    duration_s=duration,
                                )
                                self._dispatch_after(gate_name, gate_context, result)
                                break

                            log.warning(
                                "gate.quality_retry.attempt_failed",
                                gate_name=gate_name,
                                attempt=_quality_attempt,
                                remaining=_remaining,
                            )

                            # Non-retryable verdict surfaced mid-chain (#640):
                            # a retry attempt re-entered the LLM judge and it
                            # still reports unfixable findings — stop here
                            # rather than spending the remaining budget.
                            if result.get("non_retryable"):
                                result["retries_skipped"] = True
                                log.warning(
                                    "gate.non_retryable",
                                    gate_name=gate_name,
                                    reason=result.get("non_retryable_reason"),
                                )
                                break

                            # Non-convergence detection (#637): when the two
                            # most recent transitions each shrank the rewrite
                            # to <=50% of its predecessor, the retry chain is
                            # compressing instead of improving — further
                            # attempts only burn tokens.  The just-failed
                            # attempt's rewrite is not yet a candidate (it is
                            # recorded at the next apply), so the observed
                            # sequence is candidates + the current rewrite.
                            _candidates = _rewrite_apply_state.get("candidates") or []
                            _chars_seq = [int(c["chars"]) for c in _candidates]
                            _current_rewrite = result.get("modified_content")
                            if _current_rewrite:
                                _chars_seq.append(len(_current_rewrite))
                            if (
                                len(_chars_seq) >= 3
                                and _chars_seq[-1] <= 0.5 * _chars_seq[-2]
                                and _chars_seq[-2] <= 0.5 * _chars_seq[-3]
                            ):
                                result["retry_non_converging"] = True
                                result["retry_shrinking"] = _chars_seq[-3:]
                                log.warning(
                                    "gate.retry_non_converging",
                                    gate=gate_name,
                                    chars=_chars_seq[-3:],
                                )
                                break

                        except _PERMANENT_EXCEPTIONS as exc:
                            duration = time.monotonic() - start
                            tb = traceback.format_exc()
                            log.error(
                                "gate.quality_retry.error.permanent",
                                gate_name=gate_name,
                                duration_s=duration,
                                error=str(exc),
                                attempt=_quality_attempt,
                                traceback=tb,
                            )
                            error_result = {
                                "passed": False,
                                "gate": gate_name,
                                "error": str(exc),
                                "duration_s": duration,
                                "quality_retry_count": _quality_attempt,
                            }
                            results[-1] = error_result
                            self._rollback_applied_content(
                                gate_context, _rewrite_apply_state, result
                            )
                            if progress:
                                progress.on_gate_end(
                                    gate_name,
                                    False,
                                    duration,
                                    detail=str(exc),
                                    attempt_number=_quality_attempt,
                                    retry_level="quality",
                                )
                            self._dispatch_failed(gate_name, gate_context, exc)
                            if early_stop:
                                return False, results
                            return results

                        except _TRANSIENT_EXCEPTIONS as exc:
                            duration = time.monotonic() - start
                            tb = traceback.format_exc()
                            log.error(
                                "gate.quality_retry.error.transient",
                                gate_name=gate_name,
                                duration_s=duration,
                                error=str(exc),
                                attempt=_quality_attempt,
                                traceback=tb,
                            )
                            error_result = {
                                "passed": False,
                                "gate": gate_name,
                                "error": str(exc),
                                "duration_s": duration,
                                "retry_count": self._max_retries,
                                "retry_delay_s": self._retry_delay,
                                "quality_retry_count": _quality_attempt,
                            }
                            results[-1] = error_result
                            if progress:
                                progress.on_gate_end(
                                    gate_name,
                                    False,
                                    duration,
                                    detail=str(exc),
                                    attempt_number=_quality_attempt,
                                    retry_level="quality",
                                )
                            self._dispatch_failed(gate_name, gate_context, exc)
                            break

                        except Exception as exc:
                            # Unknown error during quality retry — log, record, and re-raise
                            duration = time.monotonic() - start
                            tb = traceback.format_exc()
                            log.error(
                                "gate.quality_retry.error.unknown",
                                gate_name=gate_name,
                                duration_s=duration,
                                error=str(exc),
                                attempt=_quality_attempt,
                                traceback=tb,
                            )
                            error_result = {
                                "passed": False,
                                "gate": gate_name,
                                "error": str(exc),
                                "duration_s": duration,
                                "quality_retry_count": _quality_attempt,
                            }
                            results[-1] = error_result
                            self._rollback_applied_content(
                                gate_context, _rewrite_apply_state, result
                            )
                            if progress:
                                progress.on_gate_end(
                                    gate_name,
                                    False,
                                    duration,
                                    detail=str(exc),
                                    attempt_number=_quality_attempt,
                                    retry_level="quality",
                                )
                            self._dispatch_failed(gate_name, gate_context, exc)
                            raise

                    if not passed:
                        # Retries exhausted — no partial write (#637): the
                        # failed chain's rewrites must never survive as final
                        # content.  Downstream consumers (publishing,
                        # distribution, human review) treat the draft as
                        # quality-checked output, so context and disk draft
                        # are restored to the pre-apply original
                        # unconditionally.  The chain's candidates survive
                        # only as diagnostics: result fields (metadata only)
                        # and candidate bodies inside the gate-diff records.
                        _retry_candidates = _rewrite_apply_state.get("candidates") or []
                        if _retry_candidates:
                            result["degraded"] = True
                            result["degraded_reason"] = (
                                "all retries failed; candidate list recorded for diagnosis"
                            )
                            result["retry_candidates"] = [
                                {
                                    "attempt": int(c.get("attempt", 0)),
                                    "chars": int(c.get("chars", 0)),
                                }
                                for c in _retry_candidates
                            ]
                            log.warning(
                                "gate.retry_all_failed_rolled_back",
                                gate=gate_name,
                                candidates=result["retry_candidates"],
                            )
                        self._rollback_applied_content(gate_context, _rewrite_apply_state, result)
                        _failed_gates.add(gate_name)
                        if self._hitl_rejected_halt:
                            # A human rejection is terminal — it must not be
                            # consumed by level-2 regeneration retries.
                            if early_stop:
                                return False, results
                            return results
                        if getattr(gate, "continue_on_exhaustion", False):
                            # Gate opted into continuing: record the failure
                            # and let the remaining gates run and report their
                            # own verdicts (#626).  No level-2 regeneration and
                            # no halt — a fact-check failure must not erase the
                            # downstream gates from the report.
                            log.warning(
                                "gate.quality_retry.continue_on_exhaustion",
                                gate_name=gate_name,
                                quality_retry_count=_quality_attempt,
                                max_quality_retries=_local_max_quality,
                            )
                            self._dispatch_after(gate_name, gate_context, result)
                        elif getattr(gate, "halt_on_exhaustion", False):
                            # Gate opted into halting once its own quality
                            # retries are exhausted: no level-2 regeneration.
                            # dispatch_after records the failed result (with
                            # its error) exactly once before the halt.
                            log.warning(
                                "gate.quality_retry.halt_on_exhaustion",
                                gate_name=gate_name,
                                quality_retry_count=_quality_attempt,
                                max_quality_retries=_local_max_quality,
                            )
                            self._dispatch_after(gate_name, gate_context, result)
                            if early_stop:
                                return False, results
                            return results
                        else:
                            level2 = gate_context.get("_level2_handler")
                            if level2:
                                log.info(
                                    "gate.quality_retry.level2",
                                    gate_name=gate_name,
                                    quality_retry_count=_quality_attempt,
                                    handler=str(level2),
                                )
                                _regen_ok, regen_results = level2(
                                    gate_context=gate_context,
                                    failed_gate_name=gate_name,
                                    failure_result=result,
                                    progress=progress,
                                )
                                if regen_results:
                                    # Stitch regen results into full result list,
                                    # anchored at the first gate the pass actually
                                    # re-ran — CW for a content rewrite, or the
                                    # failing publish-only gate (#761).  Anchoring
                                    # on CW unconditionally would drop the passing
                                    # gates upstream of a publish-only restart.
                                    anchor_gate = regen_results[0].get("gate")
                                    anchor_idx = next(
                                        (
                                            i_r
                                            for i_r, r in enumerate(results)
                                            if r.get("gate") == anchor_gate
                                        ),
                                        None,
                                    )
                                    if anchor_idx is not None:
                                        results = results[:anchor_idx] + regen_results
                                    else:
                                        results = results + regen_results
                                    all_ok = all(r.get("passed", True) for r in regen_results)
                                    if early_stop:
                                        return all_ok, results
                                    return results
                                if gate_context.get("_level2_exhausted"):
                                    # #761: the regeneration budget is gone and the
                                    # pass returned nothing to stitch, so there is
                                    # no result here to inspect for an H0 verdict —
                                    # the removed lookup could never see a real
                                    # approval anyway (H0's passed=True is a review
                                    # pause, #760).  Record an explicit failure so
                                    # the verdict is never silently lenient; H0
                                    # still runs later in this chain and pauses for
                                    # the human review this exhaustion calls for.
                                    results.append(
                                        {
                                            "passed": False,
                                            "gate": "level2_exhausted",
                                            "gate_name": "level2_exhausted",
                                            "status": "failed",
                                            "failed_gate": gate_name,
                                            "escalation_required": True,
                                            "reason": (
                                                "content regeneration budget exhausted after "
                                                f"{gate_context.get('_regeneration_count', 0)} "
                                                f"attempt(s); {gate_name} is still failing — "
                                                "human review required"
                                            ),
                                        }
                                    )
                            else:
                                log.info(
                                    "gate.quality_retry.exhausted",
                                    gate_name=gate_name,
                                    quality_retry_count=_quality_attempt,
                                    max_quality_retries=_local_max_quality,
                                )
                            self._dispatch_after(gate_name, gate_context, result)

            except _PERMANENT_EXCEPTIONS as exc:
                duration = time.monotonic() - start
                tb = traceback.format_exc()
                log.error(
                    "gate.error.permanent",
                    gate_name=gate_name,
                    duration_s=duration,
                    error=str(exc),
                    failure_mode=fm,
                    traceback=tb,
                )
                error_result = {
                    "passed": False,
                    "gate": gate_name,
                    "error": str(exc),
                    "duration_s": duration,
                }
                results.append(error_result)
                if progress:
                    progress.on_gate_end(gate_name, False, duration, detail=str(exc))
                self._dispatch_failed(gate_name, gate_context, exc)
                if early_stop:
                    return False, results
                return results

            except _TRANSIENT_EXCEPTIONS as exc:
                duration = time.monotonic() - start
                tb = traceback.format_exc()
                log.error(
                    "gate.error.transient",
                    gate_name=gate_name,
                    duration_s=duration,
                    error=str(exc),
                    failure_mode=fm,
                    traceback=tb,
                )
                error_result = {
                    "passed": False,
                    "gate": gate_name,
                    "error": str(exc),
                    "duration_s": duration,
                }
                if fm == "retry":
                    error_result["retry_count"] = self._max_retries
                    error_result["retry_delay_s"] = self._retry_delay
                results.append(error_result)
                if progress:
                    progress.on_gate_end(gate_name, False, duration, detail=str(exc))
                self._dispatch_failed(gate_name, gate_context, exc)
                if fm == "stop":
                    if early_stop:
                        return False, results
                    return results
                # failure_mode == "retry" → transient error, exhausted retries, continue

            except Exception as exc:
                # Unknown error during gate execution — log, record, stop pipeline
                duration = time.monotonic() - start
                tb = traceback.format_exc()
                log.error(
                    "gate.error.unknown",
                    gate_name=gate_name,
                    duration_s=duration,
                    error=str(exc),
                    failure_mode=fm,
                    traceback=tb,
                )
                error_result = {
                    "passed": False,
                    "gate": gate_name,
                    "error": str(exc),
                    "duration_s": duration,
                }
                results.append(error_result)
                if progress:
                    progress.on_gate_end(gate_name, False, duration, detail=str(exc))
                self._dispatch_failed(gate_name, gate_context, exc)
                if fm == "stop":
                    if early_stop:
                        return False, results
                    return results
                raise

            # NEW: Check retry flag after gate completes
            if progress:
                retry_target = progress.consume_retry_gate()
                if retry_target == gate_name:
                    log.info("gate_engine.retry", gate_name=gate_name)
                    continue  # _gate_loop_idx unchanged — re-runs same gate

            # NEW: Pause on approval — block until resume() is called
            if self._gate_requires_approval(gate_name, gate_context):
                _approval_evt = threading.Event()
                with self._approval_lock:
                    self._approval_events[gate_name] = _approval_evt
                if progress:
                    progress.on_gate_awaiting_hitl(gate_name, detail="awaiting_approval")
                log.info(
                    "gate_engine.pause_on_approval",
                    gate_name=gate_name,
                    message="Waiting for resume() — gate requires approval",
                )
                _approval_evt.wait()
                with self._approval_lock:
                    _approval = self._approval_results.pop(gate_name, {"approved": True})
                    self._approval_events.pop(gate_name, None)
                result["_approval"] = _approval
                log.info(
                    "gate_engine.resumed",
                    gate_name=gate_name,
                    approved=_approval.get("approved"),
                )

            _gate_loop_idx += 1

        if early_stop:
            return _verdict_from_results(results), results
        return results

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def run(
        self,
        gate_context: GateContext | dict[str, Any],
        *,
        progress: PipelineProgress | None = None,
    ) -> tuple[bool, list[dict[str, Any]]]:
        """Execute all gates sequentially.

        Parameters
        ----------
        gate_context:
            Pipeline context passed from gate to gate.
        progress:
            Optional progress tracker.  When provided, ``GateProgressEvent``
            entries are emitted for each gate (start / end) so that agents
            polling via ``get_pipeline_progress`` can observe execution.

        Returns
        -------
        tuple[bool, list[dict]]
            ``(success, results)`` where *success* is ``True`` only when every
            executed gate ended in a passing state.  A retry-mode gate that
            exhausted its retries fails the run even though the engine kept
            executing later gates; an exhausted level-2 regeneration adds a
            ``level2_exhausted`` failure record, which no later gate can
            override (H0's pass is a review pause, not a quality verdict).
            *results* is the list of per-gate result dicts.
        """
        # Wire level 2 handler when regeneration is enabled
        _local_max_regen = gate_context.get(  # type: ignore[typeddict-unknown-key]  # max_regenerations not a known key in GateContext TypedDict
            "max_regenerations", self._max_regenerations
        )
        if _local_max_regen > 0 and "_level2_handler" not in gate_context:  # type: ignore[operator]  # _local_max_regen is Any from TypedDict.get(); "in" not valid on TypedDict
            gate_context["_level2_handler"] = self._handle_level2_regeneration  # type: ignore[arg-type]  # dynamic key not defined in GateContext TypedDict
        try:
            result = self._run(gate_context, early_stop=True, progress=progress)  # type: ignore[return-value]  # _run() return is union; cannot narrow on early_stop param
        finally:
            if progress:
                progress.mark_finished()
        return result  # type: ignore[return-value]  # _run() return is union; cannot narrow on early_stop param

    def run_with_results(
        self,
        gate_context: GateContext | dict[str, Any],
        *,
        progress: PipelineProgress | None = None,
    ) -> list[dict[str, Any]]:
        """Execute all gates and return per-gate result dicts.

        Unlike :meth:`run`, this always returns the full result list
        regardless of early-stop.
        """
        try:
            result = self._run(gate_context, early_stop=False, progress=progress)  # type: ignore[return-value]  # _run() return is union; cannot narrow on early_stop param
        finally:
            if progress:
                progress.mark_finished()
        return result  # type: ignore[return-value]  # _run() return is union; cannot narrow on early_stop param

    def resume(
        self,
        gate_name: str,
        approved: bool = True,
        modifications: dict[str, Any] | None = None,
    ) -> None:
        """Resume a gate paused for approval.

        Unblocks the execution loop when ``pause_on_approval`` is enabled
        and a gate with ``requires_approval`` in its context is waiting.

        Args:
            gate_name: Name of the gate to resume.
            approved: Whether the gate output is approved.
            modifications: Optional modifications to apply to the gate
                result before continuing.

        Raises:
            KeyError: If no gate named *gate_name* is currently awaiting
                approval.
        """
        with self._approval_lock:
            evt = self._approval_events.get(gate_name)
            if evt is None:
                raise KeyError(
                    f"No gate awaiting approval: {gate_name!r}. "
                    f"Active waiters: {set(self._approval_events.keys())}"
                )
            self._approval_results[gate_name] = {
                "approved": approved,
                "modifications": modifications or {},
            }
            evt.set()
        log.info(
            "gate_engine.resume.called",
            gate_name=gate_name,
            approved=approved,
        )

    def list_pending_approvals(self) -> list[dict[str, Any]]:
        """Return metadata for every gate currently awaiting approval.

        Returns
        -------
        list[dict]
            Each entry has ``gate_name`` and ``status`` keys.
            Empty list when no gates are paused for approval.
        """
        with self._approval_lock:
            return [
                {"gate_name": gate_name, "status": "awaiting_approval"}
                for gate_name in self._approval_events
            ]


# Keep a backward-compatible alias so existing ``from ... import Pipeline``
# in __init__.py continues to work.
Pipeline = GateEngine
