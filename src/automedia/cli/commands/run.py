"""``automedia run`` — execute the full production pipeline."""

from __future__ import annotations

import inspect
import json
import os
import shutil
import sys
import threading
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import asdict
from functools import wraps
from pathlib import Path
from typing import TYPE_CHECKING, Any, TypeVar

import typer
import yaml

from automedia.cli.output import (
    AUTOMEDIA_CONFIG_MISSING,
    AUTOMEDIA_CREDENTIALS_MISSING,
    AUTOMEDIA_UNKNOWN_PLATFORM,
    OutputMode,
    get_output_mode,
    output_error,
    output_text,
)
from automedia.cli.output_format import output_formatted_error, output_pipeline_error
from automedia.core.env_overlay import env_lookup
from automedia.core.llm_client import (
    AGENT_ENGINE,
    BYOM_ANSWERS_ENV,
    BYOM_PLAN_ENV,
    LLM_ENGINE_ENV,
    AgentAnswerPending,
    agent_provenance,
    pending_answer_count,
    reset_agent_pending,
    resolve_llm_engine,
)
from automedia.core.paths import get_user_config_dir
from automedia.core.platforms import PLATFORMS, platform_names
from automedia.hitl.constants import HITL_DEFAULT_TIMEOUT_S
from automedia.pipelines.gate_plan import VALID_MODES
from automedia.pipelines.gate_types import PipelineProgress

if TYPE_CHECKING:
    from automedia.pipelines.gate_engine import PipelineResult


def run_full_pipeline(*args: Any, **kwargs: Any) -> PipelineResult:  # noqa: ANN401  # transparent lazy forwarder to the real pipeline entry point
    """Lazy wrapper so importing this module does not pull the full pipeline.

    Kept as a module attribute so tests can patch
    ``automedia.cli.commands.run.run_full_pipeline``.  The declared return
    type mirrors the real entry point so ``pipeline_result`` narrows below.
    """
    from automedia.pipelines.runner import run_full_pipeline as _real

    return _real(*args, **kwargs)


def _bind_correlation_id() -> None:
    from automedia.core.logging import bind_correlation_id

    bind_correlation_id()


_MODEL_CONFIG_PATH = get_user_config_dir() / "model_config.yaml"

#: Per-gate status marker for the post-run summary.  ``skipped`` gets its own
#: marker instead of ✗ because a skipped gate did not fail — it evaluated
#: nothing (health-assessment P0-1: an un-run V gate must not read as either a
#: pass or a failure).
#: Process exit codes for ``automedia run``: 0 success, 1 failure, 2 is the
#: typer/click usage error, 3 = awaiting human review (the run parked at a
#: HITL gate — neither success nor failure).
EXIT_AWAITING_REVIEW = 3

#: BYOM (#913): engine=agent round ended with unanswered requests still in
#: plan.jsonl — write answers and re-run the same command.
EXIT_PENDING = 4

_TA = TypeVar("_TA", bound=Callable[..., Any])


@contextmanager
def _byom_env(
    engine: str | None,
    plan: str | None,
    answers: str | None,
) -> Iterator[None]:
    """Temporarily export BYOM engine/plan/answers env vars for the run."""
    keys = (LLM_ENGINE_ENV, BYOM_PLAN_ENV, BYOM_ANSWERS_ENV)
    previous = {k: os.environ.get(k) for k in keys}
    try:
        if engine is not None:
            resolved_engine = engine.strip().lower()
            if resolved_engine not in ("llm", "agent"):
                raise ValueError(f"Unknown --engine {engine!r}: expected 'llm' or 'agent'")
            os.environ[LLM_ENGINE_ENV] = resolved_engine
        effective_engine = env_lookup(LLM_ENGINE_ENV, "").strip().lower()
        byom_dir = Path.cwd() / ".automedia" / "byom"
        if plan is not None:
            os.environ[BYOM_PLAN_ENV] = plan
        elif effective_engine == "agent" and not env_lookup(BYOM_PLAN_ENV, "").strip():
            os.environ[BYOM_PLAN_ENV] = str(byom_dir / "plan.jsonl")
        if answers is not None:
            os.environ[BYOM_ANSWERS_ENV] = answers
        elif effective_engine == "agent" and not env_lookup(BYOM_ANSWERS_ENV, "").strip():
            os.environ[BYOM_ANSWERS_ENV] = str(byom_dir / "answers.jsonl")
        reset_agent_pending()
        yield
    finally:
        for key, value in previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


def _with_byom_env(func: _TA) -> _TA:
    """Wrap a CLI callback so --engine/--plan/--answers scope the env vars."""

    @wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:  # noqa: ANN401
        try:
            bound = inspect.signature(func).bind_partial(*args, **kwargs)
        except TypeError:
            bound = None
        arguments = bound.arguments if bound is not None else kwargs
        engine = arguments.get("engine")
        plan = arguments.get("plan")
        answers = arguments.get("answers")
        with _byom_env(engine, plan, answers):
            return func(*args, **kwargs)

    return wrapper  # type: ignore[return-value]


def _emit_pending(exc: BaseException) -> None:
    """BYOM (#913): unanswered plan requests remain — pending line + exit 4."""
    count = max(pending_answer_count(), 1)
    typer.echo(f"pending={count}")
    raise typer.Exit(code=EXIT_PENDING) from exc


def _write_agent_provenance(project_dir: str | None) -> None:
    """Write the BYOM provenance sidecar for agent-engine output (E2, #913)."""
    if resolve_llm_engine() != AGENT_ENGINE:
        return
    prov = agent_provenance()
    targets: list[Path] = [Path(str(prov["answers_path"])).parent / "prov.json"]
    if project_dir:
        sidecar = Path(project_dir) / "prov.json"
        if sidecar not in targets:
            targets.append(sidecar)
    for prov_path in targets:
        try:
            prov_path.parent.mkdir(parents=True, exist_ok=True)
            prov_path.write_text(
                json.dumps(prov, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except OSError:
            continue

#: Printed whenever a run parks at H0 without a human present.  It explains
#: both why the run stopped (no blocking wait: non-interactive stdin, or
#: ``gate_engine.wait_for_hitl: false``) and the three supported ways to make
#: an unattended run proceed.
HITL_PARK_FIX_HINT = (
    "H0 parked without blocking: no human review decision has been delivered, "
    "so the run stopped instead of waiting out gate_engine.hitl_timeout_s.\n"
    "  fix_hint: pass `--skip-review` (auto-pass H0), set "
    "`gate_engine.wait_for_hitl: false` (always park, even on a TTY), or block "
    "with `--hitl-block --hitl-on-timeout approve` to auto-approve at timeout."
)

_GATE_ICONS: dict[str, str] = {
    "passed": "✓",
    "failed": "✗",
    "error": "✗",
    "skipped": "⊘",
}


class CLIPipelineProgress(PipelineProgress):
    """Streams gate progress to the CLI terminal in real time."""

    def __init__(self, project_id: str = "") -> None:
        super().__init__(project_id)
        self._completed: int = 0
        self._heartbeat_stop = threading.Event()
        self._heartbeat_thread: threading.Thread | None = None

    def on_gate_start(
        self,
        gate_name: str,
        attempt_number: int = 1,
        retry_level: str | None = None,
        strategy_delta: dict[str, Any] | None = None,
    ) -> None:
        super().on_gate_start(
            gate_name,
            attempt_number=attempt_number,
            retry_level=retry_level,
            strategy_delta=strategy_delta,
        )
        sys.stdout.write(f"  {gate_name}...\n")
        sys.stdout.flush()

        self._heartbeat_stop.clear()
        self._heartbeat_thread = threading.Thread(
            target=self._heartbeat_loop,
            daemon=True,
        )
        self._heartbeat_thread.start()

    def on_gate_end(
        self,
        gate_name: str,
        passed: bool,
        duration: float,
        detail: str = "",
        attempt_number: int = 1,
        retry_level: str | None = None,
        strategy_delta: dict[str, Any] | None = None,
    ) -> None:
        self._heartbeat_stop.set()
        if self._heartbeat_thread is not None and self._heartbeat_thread.is_alive():
            self._heartbeat_thread.join(timeout=2)

        super().on_gate_end(
            gate_name,
            passed,
            duration,
            detail=detail,
            attempt_number=attempt_number,
            retry_level=retry_level,
            strategy_delta=strategy_delta,
        )
        self._completed = len(self._gates_done)

        if passed:
            typer.secho(
                f"  {gate_name} ✅ ({duration:.1f}s) — passed",
                fg=typer.colors.GREEN,
                bold=True,
            )
        else:
            fail_reason = detail if detail else "failed"
            typer.secho(
                f"  {gate_name} ❌ ({duration:.1f}s) — {fail_reason}",
                fg=typer.colors.RED,
                bold=True,
            )

        total = self.total_gates or self._completed
        typer.secho(
            f"  [{self._completed}/{total} gates complete]",
            fg=typer.colors.BLUE,
        )

    def _heartbeat_loop(self) -> None:
        while not self._heartbeat_stop.wait(10):
            sys.stdout.write("  ·\n")
            sys.stdout.flush()


def _validate_brand(value: str) -> str:
    """Validate brand identifier is non-empty.

    An empty value means "not supplied": it is filled in from the parked
    project when ``--project-id`` is given, and rejected with a clear message
    afterwards if there is no project to take it from.
    """
    if not value:
        return value
    if not value.strip():
        raise typer.BadParameter("Brand identifier must not be empty")
    return value


class UnknownPlatformError(typer.BadParameter):
    """A bad ``--platform`` value, tagged for the JSON error envelope.

    Click turns this into a normal usage error (exit 2, stderr text); the
    class attribute is what lets the envelope report
    ``AUTOMEDIA_UNKNOWN_PLATFORM`` instead of the generic
    ``AUTOMEDIA_USAGE_ERROR``.
    """

    error_code = AUTOMEDIA_UNKNOWN_PLATFORM


def _validate_mode(value: str) -> str:
    """Reject an unknown pipeline mode before any pipeline work starts.

    The ``--mode`` choices used to ride on ``typer.Option(click_type=...)``,
    which typer 0.29 removed (and its vendored click no longer accepts an
    external ``click.Choice``).  Validating in a callback keeps the same
    exit-2 rejection on every typer version the project supports.
    """
    if value not in VALID_MODES:
        raise typer.BadParameter(
            f"{value!r} is not a valid mode; choose from {', '.join(VALID_MODES)}"
        )
    return value


#: A short-video run names the vertical format, so an unspecified platform
#: defaults to douyin — the same default the UI applies (#494, #630).  Without
#: it the prompt loader sees ``platform=None``, skips every
#: ``prompts/platforms/<platform>/`` template (douyin's writer asks for a
#: 100-250-character script with shot markers) and renders the generic template
#: instead, which injects no length target: the writer emits a ~100-character
#: social caption and the video stages cannot stretch it to 30s.
_SHORT_VIDEO_DEFAULT_PLATFORM = "douyin"
_SHORT_VIDEO_MODES: tuple[str, ...] = ("short-video", "video_only")


def _split_platforms(value: str | None) -> list[str] | None:
    """Split a comma-separated ``--platform`` value; ``None`` when it is unset."""
    if value is None:
        return None
    items = [part.strip() for part in value.split(",") if part.strip()]
    return items or None


def _validate_platforms(value: str | None) -> str | None:
    """Reject unknown platform names at parse time.

    This runs as an option callback, so a typo is rejected before the command
    body (and therefore before any config is loaded) instead of entering the
    pipeline and running until it times out (#809).  The valid set is the
    canonical :data:`automedia.core.platforms.PLATFORMS` registry, never a
    second hard-coded list.
    """
    names = _split_platforms(value)
    if not names:
        return value
    unknown = [name for name in names if name not in PLATFORMS]
    if unknown:
        raise UnknownPlatformError(
            f"Unknown platform(s): {', '.join(unknown)}. "
            f"Valid platforms: {', '.join(platform_names())}",
            param_hint="'--platform' / '-p'",
        )
    return value


def _load_model_config() -> dict[str, Any] | None:
    """Parse the user model config; ``None`` when absent or unreadable."""
    try:
        with open(_MODEL_CONFIG_PATH, encoding="utf-8") as fh:
            raw = yaml.safe_load(fh)
    except (OSError, yaml.YAMLError):
        return None
    return raw if isinstance(raw, dict) else None


def _declared_text_generation(raw: dict[str, Any]) -> tuple[str, str] | None:
    """Return ``(provider, api_key)`` declared in the model config, if any.

    ``None`` when the file does not declare a text-generation slot at all, so
    a placeholder config is not mistaken for a real-but-keyless one.
    """
    llm = raw.get("llm")
    slot = llm.get("text_generation") if isinstance(llm, dict) else None
    if not isinstance(slot, dict):
        slot = raw.get("text_generation")
    if not isinstance(slot, dict):
        return None
    return str(slot.get("provider") or ""), str(slot.get("api_key") or "")


def _missing_llm_credentials() -> str | None:
    """Return the provider whose API key cannot be resolved, or ``None``.

    Fake LLM mode is exempt: it substitutes the model, so no key is needed and
    reporting one as missing would block the documented offline workflow.
    The full credential chain (keyring, ``oscreds.yaml``, legacy files) is
    consulted only when the model config lives in the real user config root:
    tests routinely point ``_MODEL_CONFIG_PATH`` at a temp dir and must never
    read this machine's credentials.
    """
    if resolve_llm_engine() == AGENT_ENGINE:
        return None
    raw = _load_model_config()
    if raw is None:
        return None
    if _fake_llm_enabled(raw):
        return None
    declared = _declared_text_generation(raw)
    if declared is None:
        return None
    provider, api_key = declared
    if api_key:
        return None

    from automedia.core.env_overlay import env_lookup

    if env_lookup("AUTOMEDIA_LLM_API_KEY"):
        return None
    if provider and env_lookup(f"AUTOMEDIA_{provider.upper()}"):
        return None
    if _MODEL_CONFIG_PATH.parent == get_user_config_dir():
        from automedia.core.credential_loader import resolve_api_key

        if resolve_api_key(provider or "openai"):
            return None
    return provider or "openai"


def _fake_llm_enabled(raw: dict[str, Any]) -> bool:
    """True when fake LLM mode is on (env var or ``llm.fake_mode``).

    Mirrors :func:`automedia.core.llm_client._is_fake_mode` for the two
    mechanisms a config pre-flight can see without loading the whole config.
    """
    from automedia.core.env_overlay import env_lookup

    if env_lookup("AUTOMEDIA_FAKE_LLM", "").strip().lower() in {"1", "true", "yes"}:
        return True
    llm = raw.get("llm")
    return bool(isinstance(llm, dict) and llm.get("fake_mode"))


def _resolve_platforms(value: str | None, mode: str) -> list[str] | None:
    """Resolve the platform list handed to the pipeline (#630).

    An explicit ``--platform`` always wins.  Otherwise a video mode
    (``short-video`` / ``video_only``) defaults to douyin, and every other mode
    returns ``None`` so the brand profile's platforms stay in charge — the
    pre-#630 behaviour, unchanged.

    Args:
        value: Raw ``--platform`` option value (comma-separated), or ``None``.
        mode: Validated pipeline mode.

    Returns:
        The platforms to pass to ``run_full_pipeline``, or ``None``.
    """
    explicit = _split_platforms(value)
    if explicit is not None:
        return explicit
    if mode in _SHORT_VIDEO_MODES:
        return [_SHORT_VIDEO_DEFAULT_PLATFORM]
    return None


def _resolve_resume_identity(project_id: str) -> tuple[str, str] | None:
    """Return ``(topic, brand)`` recorded on the parked *project_id*.

    ``None`` when the project cannot be found, so the caller can emit its own
    "no such project" error rather than a confusing missing-option one.
    """
    from automedia.core.project import Project, find_project_dir

    project_dir = find_project_dir(project_id)
    if project_dir is None:
        return None
    project = Project.load(project_dir)
    return project.topic, project.brand


def _is_failure_status(status: str, allow_partial: bool) -> bool:
    """Return ``True`` when *status* must exit non-zero.

    ``failed`` (pipeline-level error) always fails.  ``partial`` (a gate
    stopped the run) fails unless the caller explicitly opted in with
    ``--allow-partial``.  ``awaiting_review`` is neither success nor
    failure — it exits with its own code (3), so it never reads as a
    failure here.
    """
    if status == "failed":
        return True
    if status == "awaiting_review":
        return False
    return status == "partial" and not allow_partial


@_with_byom_env
def run_cmd(
    topic: str | None = typer.Option(None, "--topic", "-t", help="Content topic / subject."),
    topics: str | None = typer.Option(
        None,
        "--topics",
        help="Comma-separated topics for batch mode (overrides --topic).",
    ),
    brand: str = typer.Option(
        "",
        "--brand",
        "-b",
        callback=_validate_brand,
        help="Brand identifier. Optional when --project-id is given; taken from the project.",
    ),
    mode: str = typer.Option(
        "auto",
        "--mode",
        "-m",
        callback=_validate_mode,
        help=(
            "Pipeline mode: auto, text_only, text_with_cover, "
            "video_only, qa_only, image-carousel, social-thread, "
            "short-video, repurpose. video_only and short-video produce a "
            "video: without a configured video engine (or with no image/audio "
            "input to build it from) their V gates are reported as skipped and "
            "the run is marked partial."
        ),
    ),
    platform: str | None = typer.Option(
        None,
        "--platform",
        "-p",
        callback=_validate_platforms,
        help=(
            "Target platform(s), comma-separated (e.g. douyin, xiaohongshu). "
            "Defaults to douyin for short-video/video_only; other modes fall "
            "back to the brand profile's platforms."
        ),
    ),
    decision_mode: str = typer.Option(
        "build",
        "--decision-mode",
        help="(DEPRECATED) Decision mode for pipeline execution — no longer functional",
    ),
    resume_from: str | None = typer.Option(
        None,
        "--resume-from",
        help="Gate name to resume from (skip preceding gates).",
    ),
    auto_resume: bool = typer.Option(
        False,
        "--auto-resume",
        help="Resume from the last passed gate (reads history.db).",
    ),
    allow_partial: bool = typer.Option(
        False,
        "--allow-partial",
        help=(
            "Exit 0 when the pipeline stops at a gate (status 'partial'). "
            "A failed pipeline still exits non-zero."
        ),
    ),
    skip_review: bool = typer.Option(
        False,
        "--skip-review",
        help=(
            "Auto-pass the H0 human-review gate for unattended runs. Without "
            "it, H0 parks immediately (exit 3) when stdin is not a TTY, and "
            "waits for a human on an interactive terminal."
        ),
    ),
    wait_for_review: bool = typer.Option(
        False,
        "--wait-for-review",
        help=(
            "Prompt on stdin when the H0 gate pauses, so a human can approve or "
            "reject in this terminal. No-op when stdin is not a terminal; use "
            "`automedia hitl approve|reject <project_id>` instead."
        ),
    ),
    hitl_block: bool = typer.Option(
        False,
        "--hitl-block",
        help=(
            "Block at H0 even when stdin is not a TTY; for a human watching "
            "logs who will decide out-of-band."
        ),
    ),
    project_id: str | None = typer.Option(
        None,
        "--project-id",
        help=(
            "Resume an existing (parked) project by id, consuming a decision "
            "delivered by `automedia hitl approve`."
        ),
    ),
    hitl_timeout: float = typer.Option(
        None,
        "--hitl-timeout",
        help=(
            "Seconds to wait for an H0 decision before applying the timeout "
            f"policy. Overrides gate_engine.hitl_timeout_s (default {HITL_DEFAULT_TIMEOUT_S})."
        ),
    ),
    hitl_on_timeout: str = typer.Option(
        None,
        "--hitl-on-timeout",
        help=(
            "What an undecided H0 pause does when the timeout expires: 'reject' "
            "fails the pipeline (default), 'approve' ships unreviewed content. "
            "Overrides gate_engine.hitl_on_timeout."
        ),
    ),
    verbose: bool = typer.Option(
        False,
        "--verbose",
        "-v",
        help="Show full error traceback for debugging.",
    ),
    source_path: str = typer.Option(
        "",
        "--source-path",
        help="Path to a source document (.md, .txt, .pdf). Content is loaded into the pipeline.",
    ),
    source_url: str = typer.Option(
        "",
        "--source-url",
        help="URL to fetch source content from. Content is loaded into the pipeline.",
    ),
    engine: str | None = typer.Option(
        None,
        "--engine",
        help=(
            "LLM engine: 'llm' (default, live provider) or 'agent' (BYOM: "
            "answer from --answers, record misses in --plan; exit 4 = pending)."
        ),
    ),
    plan: str | None = typer.Option(
        None,
        "--plan",
        help="BYOM plan JSONL path for engine=agent (default .automedia/byom/plan.jsonl).",
    ),
    answers: str | None = typer.Option(
        None,
        "--answers",
        help="BYOM answers JSONL path for engine=agent (default .automedia/byom/answers.jsonl).",
    ),
) -> None:
    """Run the full AutoMedia pipeline for a given topic and brand.

    Use --topic for a single topic or --topics for batch production
    (comma-separated, sequential execution with per-topic reporting).

    A run parked at the H0 human-review gate reports status
    "awaiting_review" and exits with code 3 — neither success (0) nor
    failure (1).  Decide out-of-band with `automedia hitl pending` /
    `automedia hitl approve <id>`, then resume the same project by
    passing `--project-id <id>`.
    """

    if not _MODEL_CONFIG_PATH.is_file() and resolve_llm_engine() != AGENT_ENGINE:
        output_error(
            f"Model config not found: {_MODEL_CONFIG_PATH}\n"
            "Run 'automedia init' first to create it.",
            error_code=AUTOMEDIA_CONFIG_MISSING,
            hint="run 'automedia init'",
        )

    missing_provider = _missing_llm_credentials()
    if missing_provider is not None:
        output_error(
            f"No API key for provider {missing_provider!r}. "
            "Set AUTOMEDIA_LLM_API_KEY, add it to model_config.yaml, "
            "or run 'automedia init'.",
            error_code=AUTOMEDIA_CREDENTIALS_MISSING,
            hint="set AUTOMEDIA_LLM_API_KEY or run 'automedia init'",
        )

    # Resolved once for both entry paths so batch and single-topic runs hand the
    # pipeline the same platform list (#630).
    platforms = _resolve_platforms(platform, mode)

    # ------------------------------------------------------------------
    # Batch mode (--topics)
    # ------------------------------------------------------------------
    if topics:
        topic_list = [t.strip() for t in topics.split(",") if t.strip()]
        if not topic_list:
            output_error("No topics provided after splitting --topics.")
            raise typer.Exit(code=1)

        # Warn once if HyperFrames is missing and mode may need video
        if (
            get_output_mode() == OutputMode.TEXT
            and mode != "text_only"
            and shutil.which("hyperframes") is None
        ):
            typer.secho(
                "⚠ HyperFrames not detected. Video quality gates (V0-V7) will be skipped.",
                fg=typer.colors.YELLOW,
            )
            typer.echo(
                "   Install HyperFrames for full video QA, or use --mode text_only to skip video."
            )

        batch_results: list[dict[str, Any]] = []
        for t in topic_list:
            if get_output_mode() == OutputMode.TEXT:
                typer.echo(f"\n{'=' * 60}")
                typer.echo(f"Batch topic: {t!r}  brand={brand!r}  mode={mode}")
                typer.echo(f"{'=' * 60}")

            try:
                _bind_correlation_id()
                cli_progress = (
                    CLIPipelineProgress() if get_output_mode() == OutputMode.TEXT else None
                )
                result = run_full_pipeline(
                    t,
                    brand,
                    mode=mode,
                    decision_mode=decision_mode,
                    resume_from=resume_from,
                    auto_resume=auto_resume,
                    skip_review=skip_review,
                    hitl_timeout_s=hitl_timeout,
                    hitl_on_timeout=hitl_on_timeout,
                    wait_for_review=wait_for_review,
                    progress=cli_progress,
                    source_path=source_path,
                    source_url=source_url,
                    platforms=platforms,
                    block_on_hitl=(True if hitl_block else None),
                    resume_project_id=project_id,
                )
                batch_results.append(
                    {
                        "topic": t,
                        "status": result.status,
                        "project_id": result.project_id,
                        "error": result.error,
                    }
                )
            except AgentAnswerPending as exc:
                _emit_pending(exc)
            except Exception as exc:
                batch_results.append(
                    {
                        "topic": t,
                        "status": "failed",
                        "project_id": "",
                        "error": {
                            "code": "CLI_ERROR",
                            "message": str(exc),
                            "resolution": (
                                "Check the error message and fix the issue before retrying"
                            ),
                        },
                    }
                )
                if verbose:
                    import traceback as _tb

                    _tb.print_exc()

        # Batch summary
        passed = sum(1 for r in batch_results if r["status"] == "success")
        awaiting = sum(1 for r in batch_results if r["status"] == "awaiting_review")
        failed = len(batch_results) - passed - awaiting

        if get_output_mode() == OutputMode.JSON:
            batch_data: dict[str, Any] = {
                "results": batch_results,
                "passed": passed,
                "awaiting": awaiting,
                "failed": failed,
            }
            if awaiting:
                batch_data["fix_hint"] = HITL_PARK_FIX_HINT
            output_text(None, data=batch_data)
        else:
            if failed:
                icon = typer.colors.YELLOW
            elif awaiting:
                icon = typer.colors.CYAN
            else:
                icon = typer.colors.GREEN
            typer.secho(
                f"\n{'=' * 60}\n"
                f"Batch complete — {passed}/{len(batch_results)} passed, "
                f"{awaiting} awaiting, {failed} failed",
                fg=icon,
                bold=True,
            )
            for r in batch_results:
                if r["status"] == "success":
                    status_icon = "✓"
                elif r["status"] == "awaiting_review":
                    status_icon = "⊘"
                else:
                    status_icon = "✗"
                pid = r["project_id"] or "(none)"
                typer.echo(f"  {status_icon} {r['topic']!r} → {r['status']}  [{pid}]")
                if r["error"]:
                    typer.secho(f"       error: {r['error']}", fg=typer.colors.RED)
            if awaiting:
                typer.echo(HITL_PARK_FIX_HINT)

        if failed:
            raise typer.Exit(code=1)
        if awaiting:
            raise typer.Exit(code=EXIT_AWAITING_REVIEW)
        return

    # ------------------------------------------------------------------
    # Single topic mode (--topic)
    # ------------------------------------------------------------------
    if not topic:
        if project_id:
            # A parked project already knows its own topic/brand, so resuming it
            # must not force the operator to retype them (#108).
            resolved = _resolve_resume_identity(project_id)
            if resolved is not None:
                topic, brand = topic or resolved[0], brand or resolved[1]
        if not topic:
            output_error("Either --topic or --topics is required.")
            raise typer.Exit(code=1)
    if not brand:
        output_error("--brand is required unless --project-id supplies it.")
        raise typer.Exit(code=1)

    if skip_review and wait_for_review:
        output_error(
            "--skip-review and --wait-for-review are mutually exclusive: the "
            "first removes the pause, the second waits for it."
        )
        raise typer.Exit(code=1)

    if skip_review and hitl_block:
        output_error(
            "--skip-review and --hitl-block are mutually exclusive: the "
            "first removes the pause, the second forces the run to wait at it."
        )
        raise typer.Exit(code=1)

    if hitl_on_timeout is not None and hitl_on_timeout not in ("approve", "reject"):
        output_error(f"--hitl-on-timeout must be 'approve' or 'reject', got {hitl_on_timeout!r}.")
        raise typer.Exit(code=1)

    if hitl_timeout is not None and hitl_timeout <= 0:
        output_error("--hitl-timeout must be a positive number of seconds.")
        raise typer.Exit(code=1)

    if get_output_mode() == OutputMode.TEXT:
        typer.echo(f"Starting pipeline: topic={topic!r}  brand={brand!r}  mode={mode}")
        if platforms:
            typer.echo(f"Platforms: {', '.join(platforms)}")
        if resume_from:
            typer.echo(f"Resuming from gate: {resume_from}")
        if source_path:
            typer.echo(f"Source path: {source_path}")
        if source_url:
            typer.echo(f"Source URL: {source_url}")

    # Warn if HyperFrames is missing and mode may need video
    if (
        get_output_mode() == OutputMode.TEXT
        and mode != "text_only"
        and shutil.which("hyperframes") is None
    ):
        typer.secho(
            "⚠ HyperFrames not detected. Video quality gates (V0-V7) will be skipped.",
            fg=typer.colors.YELLOW,
        )
        typer.echo(
            "   Install HyperFrames for full video QA, or use --mode text_only to skip video."
        )

    pipeline_result: PipelineResult | None = None
    try:
        _bind_correlation_id()
        cli_progress = CLIPipelineProgress() if get_output_mode() == OutputMode.TEXT else None
        pipeline_result = run_full_pipeline(
            topic,
            brand,
            mode=mode,
            decision_mode=decision_mode,
            resume_from=resume_from,
            auto_resume=auto_resume,
            skip_review=skip_review,
            hitl_timeout_s=hitl_timeout,
            hitl_on_timeout=hitl_on_timeout,
            wait_for_review=wait_for_review,
            progress=cli_progress,
            source_path=source_path,
            source_url=source_url,
            platforms=platforms,
            block_on_hitl=(True if hitl_block else None),
            resume_project_id=project_id,
        )
    except AgentAnswerPending as exc:
        _emit_pending(exc)
    except Exception as exc:
        output_formatted_error(
            "Pipeline stopped",
            error=str(exc),
            verbose=verbose,
            exc_info=exc,
            gates_log=pipeline_result.gates_log if pipeline_result else None,
        )
        raise typer.Exit(code=1) from exc

    _write_agent_provenance(pipeline_result.project_dir)
    data: dict[str, Any] = {
        "status": pipeline_result.status,
        "project_id": pipeline_result.project_id,
        "project_dir": pipeline_result.project_dir,
        "total_duration_s": pipeline_result.total_duration_s,
    }
    if pipeline_result.gates_log:
        data["gates_log"] = [asdict(e) for e in pipeline_result.gates_log]
    if pipeline_result.assets:
        data["assets"] = [asdict(a) for a in pipeline_result.assets]
    if pipeline_result.error:
        data["error"] = pipeline_result.error
    if pipeline_result.status == "awaiting_review":
        data["fix_hint"] = HITL_PARK_FIX_HINT

    if output_text(None, data=data):
        if pipeline_result.status == "awaiting_review":
            raise typer.Exit(code=EXIT_AWAITING_REVIEW)
        if _is_failure_status(pipeline_result.status, allow_partial):
            raise typer.Exit(code=1)
        return

    # Print summary
    if pipeline_result.status == "success":
        colour = typer.colors.GREEN
    elif pipeline_result.status == "awaiting_review":
        colour = typer.colors.CYAN
    else:
        colour = typer.colors.YELLOW
    typer.secho(f"\nPipeline finished: {pipeline_result.status}", fg=colour, bold=True)

    if pipeline_result.project_id:
        typer.echo(f"  Project ID : {pipeline_result.project_id}")
    if pipeline_result.project_dir:
        typer.echo(f"  Project dir: {pipeline_result.project_dir}")
    typer.echo(f"  Duration   : {pipeline_result.total_duration_s:.1f}s")

    if pipeline_result.gates_log:
        typer.echo(f"\n  Gates executed: {len(pipeline_result.gates_log)}")
        for entry in pipeline_result.gates_log:
            icon = _GATE_ICONS.get(entry.status, "")
            typer.echo(f"    {icon} {entry.gate_name} ({entry.duration_s:.2f}s)")

    if pipeline_result.affected_downstream:
        typer.secho(
            f"⚠ Downstream affected: {', '.join(pipeline_result.affected_downstream)}",
            fg=typer.colors.YELLOW,
        )

    if pipeline_result.assets:
        typer.echo(f"\n  Assets produced: {len(pipeline_result.assets)}")
        for asset in pipeline_result.assets:
            typer.echo(f"    - [{asset.type}] {asset.path}")

    if pipeline_result.error:
        output_pipeline_error(
            pipeline_result.error,
            gates_log=pipeline_result.gates_log,
            verbose=verbose,
        )

    if pipeline_result.status == "awaiting_review":
        parked_id = pipeline_result.project_id or "<project_id>"
        typer.secho(
            "\n⚠ Project is parked awaiting human review (H0).",
            fg=typer.colors.CYAN,
            bold=True,
        )
        typer.echo(
            "  Decide out-of-band: `automedia hitl pending` / "
            f"`automedia hitl approve {parked_id}`."
        )
        typer.echo(
            f"  Then resume it: `automedia run --topic {topic!r} --brand {brand!r} "
            f"--project-id {parked_id}`."
        )
        typer.echo(HITL_PARK_FIX_HINT)
        raise typer.Exit(code=EXIT_AWAITING_REVIEW)

    if _is_failure_status(pipeline_result.status, allow_partial):
        raise typer.Exit(code=1)
