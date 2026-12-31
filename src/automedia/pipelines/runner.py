"""Pipeline runner — high-level entry point for the full AutoMedia pipeline.

Orchestrates configuration loading, project creation, gate construction,
execution, and MD5 recording.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import warnings
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal, cast

from structlog import get_logger

from automedia.core.env_overlay import env_lookup
from automedia.core.layout import AUDIO, DRAFTS, IMAGES, SUBTITLE, VIDEO
from automedia.core.overrides import OverridesLoader
from automedia.core.platforms import platform_categories
from automedia.pipelines import gate_plan
from automedia.pipelines.review_prompt import start_interactive_review_prompt

if TYPE_CHECKING:
    from automedia.core.project import Project
    from automedia.core.workflow import Workflow
    from automedia.gates._context import GateContext
    from automedia.gates.base import BaseGate, GateRegistry
    from automedia.hooks.protocol import GateHook
    from automedia.manifests.brand_profile_schema import BrandProfile
    from automedia.pipelines.gate_engine import AssetInfo, GateLogEntry, PipelineResult
    from automedia.pipelines.gate_types import PipelineProgress

log = get_logger(__name__)

# ---------------------------------------------------------------------------
# Gate name lists per mode
# ---------------------------------------------------------------------------

# The per-mode gate plan lives in ``pipelines.gate_plan`` — the single
# authority for gate order (issue #282).  The names above are imported from
# there and re-exported unchanged, so the historical private imports (tests,
# the CLI, coverage's static scan) keep working while the declaration exists
# in exactly one place.  A test asserts each name IS the gate_plan list
# object, so a local redefinition cannot silently fork the plan again.
_AUTO_GATE_NAMES: list[str] = gate_plan._AUTO_GATE_NAMES
_TEXT_ONLY_GATE_NAMES: list[str] = gate_plan._TEXT_ONLY_GATE_NAMES
_TEXT_WITH_COVER_GATE_NAMES: list[str] = gate_plan._TEXT_WITH_COVER_GATE_NAMES
_VIDEO_ONLY_GATE_NAMES: list[str] = gate_plan._VIDEO_ONLY_GATE_NAMES
_QA_ONLY_GATE_NAMES: list[str] = gate_plan._QA_ONLY_GATE_NAMES
_IMAGE_CAROUSEL_GATE_NAMES: list[str] = gate_plan._IMAGE_CAROUSEL_GATE_NAMES
_SOCIAL_THREAD_GATE_NAMES: list[str] = gate_plan._SOCIAL_THREAD_GATE_NAMES
_SHORT_VIDEO_GATE_NAMES: list[str] = gate_plan._SHORT_VIDEO_GATE_NAMES
_REPURPOSE_GATE_NAMES: list[str] = gate_plan._REPURPOSE_GATE_NAMES

_MODE_MAP: dict[str, list[str]] = gate_plan.MODE_GATE_NAMES

# Lifecycle gates — required where they apply and never removable via a gate
# modifier.  Declared in ``gate_plan`` (see the plan block above).
_LIFECYCLE_GATE_NAMES: list[str] = gate_plan.LIFECYCLE_GATE_NAMES

#: Modes that owe a video artifact — the modes whose pipeline runs the
#: video-production stage in ``_finalize_pipeline`` and are therefore
#: downgraded to ``partial`` when that stage produced nothing.  Deliberately
#: narrow: ``auto`` is the mixed fallback whose text track is itself a valid
#: deliverable, and ``qa_only``/``repurpose`` carry V gates in their preset but
#: never run the video stage, so requiring a video from them would mark every
#: run incomplete for no reason.
_VIDEO_PRODUCING_MODES: tuple[str, ...] = ("video_only", "short-video")

# Valid modes tuple — shared reference for CLI/MCP/SDK validation
VALID_MODES: tuple[str, ...] = tuple(_MODE_MAP)

# Platform -> content-category mapping for auto-deriving pipeline mode.
# DERIVED from automedia.core.platforms (the single source of truth) rather
# than maintained here: the local copy had 21 entries while the media-spec
# table had 19 and the adapter registry 20, and nothing recorded why (issue
# #283). See that module for what each count means.
_PLATFORM_CATEGORIES: dict[str, str] = platform_categories()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _derive_mode_from_platforms(platforms: list[str]) -> str:
    """Derive pipeline mode from a brand's platform list.

    Returns ``"auto"`` when any platform is ``"mixed-social"``,
    ``"text_only"`` when all platforms are ``"text-first"`` or
    ``"notification-only"``, or ``""`` when *platforms* is empty.
    ``"text_with_cover"`` must be set explicitly (not auto-derived).

    Unknown platform names are treated as ``"text-first"``.
    """
    if not platforms:
        return ""

    has_multimedia = any(
        _PLATFORM_CATEGORIES.get(p, "text-first") in ("mixed-social", "video-first")
        for p in platforms
    )

    return "auto" if has_multimedia else "text_only"


def _check_hyperframes(mode: str) -> bool:
    """Check if the HyperFrames CLI tool is available on the system.

    HyperFrames is an external CLI tool for video rendering. This check
    looks for the ``hyperframes`` command in ``PATH``.

    Unlike the pre-flight check pattern, this function **never raises**:
    it returns a boolean flag that video gates (V0-V7) consume to decide
    whether to skip or degrade gracefully.  This separation ensures that
    pipeline tests mocking the GateEngine do not fail solely because
    HyperFrames is absent from the test environment.

    Returns ``True`` when the command is found, ``False`` otherwise.
    """
    try:
        available = shutil.which("hyperframes") is not None
    except Exception:
        available = False

    return available


def _compute_affected_downstream(gate_names: list[str], failed_gate: str | None) -> list[str]:
    """Gates downstream of the first failed gate, restricted to the mode's list.

    Failure localization: when a gate fails, every gate that transitively
    depends on it (per the canonical ``AUTO_GATE_DAG``) will not run. This
    returns that set — the DAG's reverse-topological closure of *failed_gate*
    intersected with *gate_names* (the mode's effective gate list) — so the
    result can name what the failure blocked. Empty when nothing failed or
    the failed gate is unknown to the DAG.
    """
    if failed_gate is None:
        return []
    from automedia.pipelines.dag import AUTO_GATE_DAG, downstream

    return [g for g in downstream(AUTO_GATE_DAG, failed_gate) if g in gate_names]


def _collect_assets(gate_context: GateContext | dict[str, Any]) -> list[AssetInfo]:
    """Extract ``AssetInfo`` items from the gate context after execution."""
    from automedia.pipelines.gate_engine import AssetInfo

    assets: list[AssetInfo] = []
    for key in ("output_files", "assets"):
        items = gate_context.get(key)
        if isinstance(items, list):
            for item in items:
                if isinstance(item, dict):
                    assets.append(
                        AssetInfo(
                            type=item.get("type", ""),
                            path=item.get("path", ""),
                            platform=item.get("platform", ""),
                            md5=item.get("md5", ""),
                        )
                    )
                elif isinstance(item, AssetInfo):
                    assets.append(item)
    return assets


def _verify_resume_integrity(
    project_dir: str,
    resume_from: str,
    gate_names_in_mode: list[str],
) -> None:
    """Verify MD5 of all gate outputs before *resume_from*.

    Reads the pipeline_md5.json and checks every gate recorded before
    the resume point.  Mismatches are logged as warnings — the pipeline
    will regenerate those outputs anyway.
    """
    from automedia.core.md5_tracker import get_pipeline_md5, verify_md5

    try:
        resume_idx = gate_names_in_mode.index(resume_from)
    except ValueError:
        return

    prior_gates = gate_names_in_mode[:resume_idx]
    if not prior_gates:
        return

    data = get_pipeline_md5(project_dir)
    gates_record = data.get("gates", {})

    for gate_name in prior_gates:
        record = gates_record.get(gate_name)
        if record is None:
            continue

        file_path = record.get("file_path", "")
        if not file_path:
            continue

        try:
            md5_ok = verify_md5(project_dir, gate_name, file_path)
        except (OSError, FileNotFoundError):
            md5_ok = False

        if not md5_ok:
            log.warning(
                "pipeline.resume.md5_mismatch",
                gate_name=gate_name,
                file_path=file_path,
                hint="The file has been modified or is missing since the original pipeline run. "
                "The resumed pipeline will regenerate this output.",
            )


def _find_auto_resume_point(
    project_dir: str,
    mode: str,
    gate_names: list[str],
) -> str | None:
    """Compute the auto-resume point from pipeline history for a project.

    Reads ``{project_dir}/.automedia/history.db`` and returns the gate
    AFTER the last passed gate, so a failed gate following the anchor IS
    re-run.  The anchor is the latest history row (by ``id``) with action
    ``"{gate}:completed"`` and ``metadata_json.passed == true``; the lookup
    computes against the EFFECTIVE *gate_names* list passed in.

    Never raises: missing history, no anchor, an anchor outside
    *gate_names*, or an anchor at the end of *gate_names* all return
    ``None`` (full run).  Contrast with explicit ``resume_from``, which
    raises ``ValueError``.

    Parameters
    ----------
    project_dir:
        Project directory containing ``00_project_info.json`` and
        (optionally) ``.automedia/history.db``.
    mode:
        Pipeline mode string.  Unused — *gate_names* already encodes the
        mode.  Kept for contract stability.
    gate_names:
        The EFFECTIVE gate list (post mode/brand/workflow modifiers).

    Returns
    -------
    str | None
        The gate name to resume from, or ``None`` to run from the beginning.
    """
    _ = mode

    from automedia.hooks.pipeline_history import _read_history

    info_path = Path(project_dir) / "00_project_info.json"
    if not info_path.is_file():
        return None
    try:
        info = json.loads(info_path.read_text(encoding="utf-8"))
        project_id = str(info.get("project_id", ""))
    except (OSError, ValueError):
        return None
    if not project_id:
        return None

    rows = _read_history(project_dir)

    anchor: str | None = None
    for row in rows:  # rows are ordered by id ASC — the last match wins
        if row.get("project_id") != project_id:
            continue
        action = str(row.get("action", ""))
        if not action.endswith(":completed"):
            continue
        try:
            meta = json.loads(row.get("metadata_json") or "{}")
        except ValueError:
            continue
        if meta.get("passed") is not True:
            continue
        anchor = str(meta.get("gate") or action.split(":", 1)[0])

    if anchor is None or anchor not in gate_names:
        return None

    idx = gate_names.index(anchor)
    if idx + 1 >= len(gate_names):
        return None
    return gate_names[idx + 1]


def _record_gate_md5s(
    project_dir: str,
    gate_results: list[dict[str, Any]],
) -> None:
    """Record MD5 for each gate result that includes ``output_path``."""
    from automedia.core.md5_tracker import record_md5

    for result in gate_results:
        output_path = result.get("output_path")
        gate_name = result.get("gate", "")
        if output_path and gate_name:
            try:
                record_md5(project_dir, gate_name, output_path)
            except (OSError, FileNotFoundError) as exc:
                log.warning(
                    "pipeline.md5_record_failed",
                    gate_name=gate_name,
                    output_path=output_path,
                    error=str(exc),
                )


# ---------------------------------------------------------------------------
# Gate modifier schema + validation (Wave 1)
# ---------------------------------------------------------------------------


def validate_gate_modifiers(
    modifiers: dict[str, Any],
    base_gates: list[str],
    registry: GateRegistry | None = None,
) -> tuple[list[str], dict[str, str]]:
    """Validate and apply gate include/exclude/override_failure_mode modifiers.

    Parameters
    ----------
    modifiers:
        Dict with optional keys: ``include`` (list[str] — gates to add),
        ``exclude`` (list[str] — gates to remove),
        ``override_failure_mode`` (dict[str, str] — gate -> new failure mode).
    base_gates:
        The base gate name list for the current pipeline mode.
    registry:
        Gate registry instance.  Defaults to module-level ``_registry``.

    Returns
    -------
    tuple[list[str], dict[str, str]]
        ``(modified_gate_list, override_failure_mode_dict)`` where the first
        element is the modified gate name list after applying includes and
        excludes, and the second element is the override failure mode mapping
        (gate_name -> new failure mode).

    Raises
    ------
    ValueError
        If any referenced gate is not registered,
        or a lifecycle gate (L1–L4) is excluded.
    """
    from automedia.gates.base import _registry

    reg = registry if registry is not None else _registry

    include_names: list[str] = modifiers.get("include", [])
    exclude_names: list[str] = modifiers.get("exclude", [])
    override_fm: dict[str, str] = modifiers.get("override_failure_mode", {})

    all_referenced: set[str] = set(include_names) | set(exclude_names) | set(override_fm.keys())

    # -- Validate all referenced gates exist in the registry --
    for name in all_referenced:
        if name not in reg:
            available = reg.list()
            raise ValueError(
                f"Gate {name!r} is not registered. Available gates: {sorted(available)}"
            )

    # -- Lifecycle gates (L1–L4) cannot be excluded --
    for name in _LIFECYCLE_GATE_NAMES:
        if name in exclude_names:
            raise ValueError(f"Gate {name!r} is a lifecycle gate and cannot be excluded")

    # -- Warn if excluding a stop-mode gate --
    for name in exclude_names:
        try:
            gate_cls = reg.get(name)
            failure_mode = getattr(gate_cls, "_failure_mode", "")
            if failure_mode == "stop":
                log.warning(
                    "pipeline.gate_exclude.stop_mode",
                    gate_name=name,
                    hint="Excluding a stop-mode gate means the pipeline will not halt "
                    "on failures in this gate.",
                )
        except KeyError:
            pass  # Already validated above

    # -- Apply includes and excludes --
    result = [g for g in base_gates if g not in exclude_names]
    for name in include_names:
        if name not in result:
            result.append(name)

    return result, override_fm


def _compose_gate_list(
    mode: str,
    platform_config: dict[str, Any] | None = None,
) -> tuple[list[str], dict[str, str]]:
    """Compose the gate list for a pipeline mode, applying platform modifiers.

    Starts from ``_MODE_MAP[mode]``, then applies gate modifiers from
    *platform_config* (if present).

    Parameters
    ----------
    mode:
        Pipeline mode string (e.g. ``"auto"``, ``"text_only"``).
    platform_config:
        Optional platform configuration dict.  When it contains a ``"gates"``
        key, the value is treated as gate modifiers and passed to
        :func:`validate_gate_modifiers`.

    Returns
    -------
    tuple[list[str], dict[str, str]]
        ``(gate_name_list, override_failure_mode_dict)``.

    Raises
    ------
    ValueError
        If *mode* is unknown or gate modifier validation fails.
    """
    base = _MODE_MAP.get(mode)
    if base is None:
        raise ValueError(f"Unknown pipeline mode {mode!r}. Choose from: {list(_MODE_MAP)}")

    if platform_config and "gates" in platform_config:
        names, ofm = validate_gate_modifiers(platform_config["gates"], list(base))
        return _filter_gates_by_tier(names), ofm

    return _filter_gates_by_tier(list(base)), {}


def _filter_gates_by_tier(names: list[str]) -> list[str]:
    """Drop gates whose feature tier is unavailable under the current override.

    Declarative open-core enforcement (plan todo 17): with no override every
    gate is available and the list passes through unchanged. Names unknown to
    the tier table (test probes, plugin gates) are never dropped. Each dropped
    gate logs a ``gate.<NAME>.skipped_tier_gate`` warning so a restricted
    deployment visibly loses gates instead of silently running them.
    """
    from automedia.features import check_tier

    kept: list[str] = []
    for name in names:
        tier_info = check_tier(name)
        if "tier" not in tier_info:
            # Unknown to the tier table — pass through untouched.
            kept.append(name)
            continue
        if tier_info["available"]:
            kept.append(name)
        else:
            log.warning(
                "gate." + name + ".skipped_tier_gate",
                feature=tier_info.get("feature", name),
                tier=tier_info.get("tier"),
            )
    return kept


def _collect_platform_gate_modifiers(
    brand_profile_dict: dict[str, Any],
    platforms: list[str],
) -> dict[str, Any] | None:
    """Collect gate modifiers from *platforms*, merging with union semantics.

    For each platform, checks whether the brand profile (converted to a
    dict via :func:`dataclasses.asdict`) contains a per-platform gate
    configuration.  When found, include/exclude/override_failure_mode
    entries are merged across all platforms:

    * **Include** — union: a gate is added if *any* platform requests it.
    * **Exclude** — union: a gate is removed if *any* platform excludes it.
      (The actual exclude logic is applied by downstream
      :func:`validate_gate_modifiers` — the lifecycle guard still holds.)
    * **override_failure_mode** — last platform wins for conflicting keys.

    Currently the ``BrandProfile`` dataclass stores ``platforms`` as a
    ``list[str]``, so there is no per-platform gate configuration to
    extract.  This function is primarily forward-compatible — it returns
    ``None`` (no-op) for the current schema and will activate when richer
    per-platform configs are introduced.

    Parameters
    ----------
    brand_profile_dict:
        Brand profile as a dict (e.g. ``asdict(brand_profile)``).
    platforms:
        List of platform name strings.

    Returns
    -------
    dict[str, Any] or None
        Merged modifiers dict with ``include``, ``exclude``, and/or
        ``override_failure_mode`` keys, or ``None`` if no platform has
        gate modifiers.
    """
    platforms_value = brand_profile_dict.get("platforms", [])

    # Current schema: platforms is list[str] — no per-platform gate config.
    if isinstance(platforms_value, list):
        return None

    # Future richer format: platforms is a dict with per-platform config.
    if isinstance(platforms_value, dict):
        combined: dict[str, set[str]] = {"include": set(), "exclude": set()}
        override_fm: dict[str, str] = {}
        has_modifiers = False

        for platform in platforms:
            p_config = platforms_value.get(platform, {})
            if not isinstance(p_config, dict):
                continue
            gates_cfg = p_config.get("gates", {})
            if not isinstance(gates_cfg, dict):
                continue

            inc = gates_cfg.get("include", [])
            if isinstance(inc, list):
                combined["include"].update(inc)
                if inc:
                    has_modifiers = True

            exc = gates_cfg.get("exclude", [])
            if isinstance(exc, list):
                combined["exclude"].update(exc)
                if exc:
                    has_modifiers = True

            ofm = gates_cfg.get("override_failure_mode", {})
            if isinstance(ofm, dict):
                override_fm.update(ofm)
                if ofm:
                    has_modifiers = True

        if not has_modifiers:
            return None

        result: dict[str, Any] = {}
        if combined["include"]:
            result["include"] = list(combined["include"])
        if combined["exclude"]:
            result["exclude"] = list(combined["exclude"])
        if override_fm:
            result["override_failure_mode"] = override_fm
        return result

    return None  # Unknown type — no modifiers.


# ---------------------------------------------------------------------------
# Workflow config merge
# ---------------------------------------------------------------------------


def _merge_workflow_config(workflow: Workflow, brand_profile: dict[str, Any]) -> dict[str, Any]:
    """Merge workflow overrides into a brand profile dict.

    Workflow is a higher-priority config layer that sits between explicit
    overrides and brand config.  The following fields are overridden:

    * ``platforms`` — replaced entirely when the workflow specifies them.
    * ``mode`` — noted but *not* applied here (applied by the caller via
      direct assignment to the ``mode`` variable).
    * ``gates`` — stored under ``brand_profile["workflow_gates"]`` so that
      downstream gate composition logic can consume them.
    * ``prompts`` — stored under ``brand_profile["workflow_prompts"]`` so
      that the prompt directory override can be injected into the gate
      context.
    * ``media`` — deep-merged into ``brand_profile["media"]``.

    Parameters
    ----------
    workflow:
        The loaded workflow instance.
    brand_profile:
        The brand profile as a plain dict (e.g. from ``asdict()``).

    Returns
    -------
    dict[str, Any]
        A new dict with workflow overrides applied.  The original
        *brand_profile* is not mutated.
    """
    result = dict(brand_profile)  # shallow copy — safe for scalar/list replacement

    # Platforms — full replacement (when workflow specifies non-empty list)
    if workflow.platforms:
        result["platforms"] = list(workflow.platforms)

    # Gates — store for downstream consumption by gate modifiers
    if workflow.gates is not None:
        result["workflow_gates"] = dict(workflow.gates)

    # Prompts — store directory path for later injection into gate context
    if workflow.prompts is not None:
        result["workflow_prompts"] = dict(workflow.prompts)

    # Media specs — deep-merge into existing media config
    if workflow.media is not None:
        from automedia.core.config_loader import deep_merge

        existing_media = result.get("media", {})
        if isinstance(existing_media, dict):
            result["media"] = deep_merge(existing_media, workflow.media)
        else:
            result["media"] = dict(workflow.media)

    return result


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def _stdin_is_interactive() -> bool:
    """Whether stdin is an interactive terminal, safe when stdin is absent.

    ``sys.stdin`` is ``None`` under interpreters launched without a console
    (``pythonw``, daemons, some embedded runtimes), where a bare
    ``sys.stdin.isatty()`` raises ``AttributeError``.  Guarding here keeps the
    blocking policy total: a missing stdin is simply not interactive.
    """
    stdin = sys.stdin
    return bool(stdin is not None and stdin.isatty())


def _resolve_block_on_hitl(
    config: dict[str, Any],
    block_on_hitl: bool | None,
    wait_for_review: bool,
    skip_review: bool,
) -> bool:
    """Resolve whether H0 may block, preferring the non-blocking park path.

    An explicit *block_on_hitl* wins.  *wait_for_review* still forces blocking.
    ``gate_engine.wait_for_hitl: false`` opts out of blocking permanently (it
    overrides the TTY default, so a terminal run can park too).  Otherwise the
    default policy applies: block on an interactive stdin, park everywhere else
    so a headless run never sleeps out the 3600s review budget.
    """
    if block_on_hitl is not None:
        return block_on_hitl
    if wait_for_review:
        return True
    raw_gate_config = config.get("gate_engine") if isinstance(config, dict) else None
    if isinstance(raw_gate_config, dict) and raw_gate_config.get("wait_for_hitl") is False:
        return False
    return not skip_review and _stdin_is_interactive()


def run_full_pipeline(
    topic: str,
    brand: str,
    *,
    hooks: list[GateHook] | None = None,
    mode: str = "auto",
    workflow: str | None = None,
    decision_mode: str = "build",
    resume_from: str | None = None,
    auto_resume: bool = False,
    config_dir: str | None = None,
    tenant_id: str = "default",
    default_lang: str | None = None,
    force_provenance: bool = False,
    director: bool = False,
    skip_review: bool = False,
    hitl_timeout_s: float | None = None,
    hitl_on_timeout: str | None = None,
    wait_for_review: bool = False,
    progress: PipelineProgress | None = None,
    source_path: str = "",
    source_url: str = "",
    platforms: list[str] | None = None,
    block_on_hitl: bool | None = None,
    resume_project_id: str | None = None,
) -> PipelineResult:
    """Execute the full AutoMedia production pipeline.

    Parameters
    ----------
    topic:
        Content topic / subject.
    brand:
        Brand identifier.
    hooks:
        Optional lifecycle hooks.
    mode:
        Pipeline execution mode — ``"auto"``, ``"text_only"``,
        ``"text_with_cover"``, ``"video_only"``, ``"qa_only"``,
        ``"image-carousel"``, ``"social-thread"``, or ``"short-video"``.
        When a *workflow* is provided and specifies a ``mode``, that value
        overrides this parameter.
    workflow:
        Optional named workflow to apply.  When provided, workflow config
        (mode, platforms, gates, prompts, media) is merged over the brand
        profile as a higher-priority config layer.
    decision_mode:
        **DEPRECATED** — kept for backward compatibility only.
        No longer consumed by any gate and will be removed in a
        future version.
    resume_from:
        Gate name to resume from (skip preceding gates).  ``None`` runs
        from the beginning.
    auto_resume:
        When ``True`` and *resume_from* is ``None``, compute a resume
        point from the project's pipeline history (the gate after the
        last passed gate).  Explicit *resume_from* takes precedence.
        Default: ``False``.
    config_dir:
        Explicit path to the project-level ``.automedia/`` config
        directory.
    tenant_id:
        Tenant / namespace identifier.
    default_lang:
        Default language for the pipeline (e.g. ``"zh"``, ``"en"``).
        ``None`` resolves to ``"zh"``.  The value is injected into
        ``gate_context["lang_config"]`` for downstream gates.
    force_provenance:
        Deprecated.  Kept for backward compatibility — no longer used.
    director:
        When ``True``, enables director mode: sets
        ``pause_on_approval=True`` on the gate engine and uses the
        ``director`` HITL preset so that gates with
        ``requires_approval`` pause for external approve/reject calls.
        Default: ``False`` (backward compatible).
    skip_review:
        When ``True``, sets ``skip_review`` in the gate context so the H0
        human-review gate auto-passes (``status="skipped"``) — for
        unattended runs.  Default: ``False`` (H0 pauses for a human).
    progress:
        Optional progress tracker.  When provided, ``GateEngine.run()``
        emits ``GateProgressEvent`` entries for each gate so agents
        polling via MCP can observe execution in real time.
    source_path:
        Path to a source document (``.md``, ``.txt``, or ``.pdf``).
        Content is loaded and injected into
        ``gate_context["source_content"]`` for downstream gates.
        Falls back gracefully on error.
    source_url:
        URL to fetch source content from.  Content is loaded and
        injected into ``gate_context["source_content"]``.  Falls back
        gracefully on error.
    platforms:
        Optional list of target platform names (e.g. ``["xiaohongshu", "zhihu"]``).
        When provided, only gates relevant to those platforms are applied.
        ``None`` (default) applies all gates for the brand profile's platforms.
    block_on_hitl:
        Whether a gate that parks for human review (``awaiting_hitl``) blocks
        the run.  ``None`` (default) resolves to ``wait_for_review`` on an
        interactive terminal, and to non-blocking everywhere else — a
        non-interactive run parks (``status="awaiting_review"``) instead of
        waiting out the review budget.  ``True`` always blocks; ``False`` never
        does (it consumes a delivered decision or parks).
    resume_project_id:
        Resume a previously parked project by its persisted ``project_id``.
        When set, the existing project directory is loaded
        (:meth:`Project.load`) instead of minting a new project, so the parked
        run's identity — and any ``.hitl_state.json`` decision — is preserved.
        Unknown ids fail the run with an actionable error.  ``None`` (default)
        starts a fresh project.

    Returns
    -------
    PipelineResult
        Structured result with status, logs, and asset metadata.
        On unexpected errors the result has ``status="failed"`` and
        ``error`` is populated instead of raising.
    """
    return _run_pipeline(
        topic=topic,
        brand=brand,
        hooks=hooks,
        mode=mode,
        workflow=workflow,
        decision_mode=decision_mode,
        resume_from=resume_from,
        auto_resume=auto_resume,
        config_dir=config_dir,
        tenant_id=tenant_id,
        default_lang=default_lang,
        force_provenance=force_provenance,
        director=director,
        skip_review=skip_review,
        hitl_timeout_s=hitl_timeout_s,
        hitl_on_timeout=hitl_on_timeout,
        wait_for_review=wait_for_review,
        progress=progress,
        source_path=source_path,
        source_url=source_url,
        platforms=platforms,
        block_on_hitl=block_on_hitl,
        resume_project_id=resume_project_id,
    )


def _run_pipeline(
    topic: str,
    brand: str,
    *,
    hooks: list[GateHook] | None = None,
    mode: str = "auto",
    workflow: str | None = None,
    decision_mode: str = "build",
    resume_from: str | None = None,
    auto_resume: bool = False,
    config_dir: str | None = None,
    tenant_id: str = "default",
    default_lang: str | None = None,
    force_provenance: bool = False,
    director: bool = False,
    skip_review: bool = False,
    hitl_timeout_s: float | None = None,
    hitl_on_timeout: str | None = None,
    wait_for_review: bool = False,
    progress: PipelineProgress | None = None,
    source_path: str = "",
    source_url: str = "",
    platforms: list[str] | None = None,
    block_on_hitl: bool | None = None,
    resume_project_id: str | None = None,
) -> PipelineResult:
    from automedia.core.config_loader import load_config
    from automedia.core.llm_client import reset_agent_pending, reset_usage_tracking
    from automedia.core.logging import bind_correlation_id
    from automedia.core.project import Project

    start = time.monotonic()
    correlation_id = bind_correlation_id()
    reset_usage_tracking()
    reset_agent_pending()

    if decision_mode is not None and decision_mode != "build":
        warnings.warn(
            "decision_mode is deprecated and will be removed in a future version.",
            DeprecationWarning,
            stacklevel=2,
        )
        log.warning("decision_mode parameter is deprecated, ignoring value: %s", decision_mode)

    try:
        config = load_config(config_dir=config_dir)
        projects_dir = env_lookup("AUTOMEDIA_PROJECTS_DIR", "") or None
        if resume_project_id is not None:
            from automedia.core.project import find_project_dir

            resumed_dir = find_project_dir(resume_project_id, base_dir=projects_dir)
            if resumed_dir is None:
                raise ValueError(
                    f"cannot resume project {resume_project_id!r}: no project with "
                    f"that id exists under {projects_dir or os.getcwd()!r}; pass a "
                    "valid project id (12 hex chars) or omit resume_project_id"
                )
            project = Project.load(resumed_dir)
        else:
            project = Project.init(topic, brand, base_dir=projects_dir, tenant_id=tenant_id)
        # Only a fresh run may clear the delivered-decision file.  A resume exists
        # precisely because a human decided while the previous run was parked;
        # unlinking .hitl_state.json here would silently discard that decision and
        # the resumed H0 would park again forever.  Do NOT "tidy" this back into an
        # unconditional call — that is the resume-breaking regression this guard
        # (and test_resume_preserves_a_delivered_decision) exists to prevent.
        if resume_project_id is None and resume_from is None:
            clear_stale_hitl_state(project.project_dir)

        brand_profile, mode, workflow_obj, workflow_prompts = _resolve_brand_and_workflow(
            mode,
            brand,
            project,
            workflow,
        )

        log.info("pipeline.start", topic=topic, brand=brand, mode=mode, tenant_id=tenant_id)

        gate_names, gates = _select_gates(
            mode,
            brand_profile,
            resume_from,
            project.project_dir,
            progress,
            workflow_obj=workflow_obj,
            brand=brand,
            platforms=platforms,
            auto_resume=auto_resume,
        )

        gate_context = _build_pipeline_context(
            topic,
            brand,
            mode,
            project,
            config,
            tenant_id,
            brand_profile,
            director,
            force_provenance,
            default_lang,
            source_path,
            source_url,
            correlation_id,
            gate_names,
            skip_review,
            hitl_timeout_s,
            hitl_on_timeout,
            resume_from,
            workflow_prompts,
            platforms=platforms,
        )

        block_on_hitl = _resolve_block_on_hitl(
            config,
            block_on_hitl,
            wait_for_review,
            skip_review,
        )

        if wait_for_review:
            if progress is None:
                # The prompt resolves the pause through the very object the
                # engine waits on, so both must share one. Without this the flag
                # was silently ignored for any caller that passed no progress
                # (the CLI always passes one, which is why tests missed it).
                from automedia.pipelines.gate_types import PipelineProgress

                progress = PipelineProgress(project_id=project.project_id)
            # Best-effort and a no-op unless stdin is a terminal: the helper owns
            # that policy so the runner never has to reason about TTYs.
            start_interactive_review_prompt(progress, "H0", project.project_id)

        success, results, awaiting_review = _setup_and_run_engine(
            gates,
            hooks,
            director,
            project,
            gate_context,
            progress,
            block_on_hitl,
            config,
        )

        # Does THIS RUN owe a video, as opposed to merely attempting one?  The
        # media stage runs for ``auto`` as well as for every entry in
        # ``_VIDEO_PRODUCING_MODES``, but ``auto`` is also the default when the
        # caller names no mode, so the mode string alone cannot answer it.  Ask
        # instead whether ``auto`` here was derived from a multimedia target —
        # ``_derive_mode_from_platforms`` is the same function that derivation
        # used, so the two cannot drift.  A run targeting only text-first
        # platforms still owes nothing and must not be downgraded.
        owes_video = mode in _VIDEO_PRODUCING_MODES or (
            mode == "auto"
            and platforms is not None
            and len(platforms) > 0
            and _derive_mode_from_platforms(platforms) == "auto"
        )

        return _finalize_pipeline(
            success,
            results,
            mode,
            gate_context,
            project,
            config,
            brand,
            topic,
            start,
            workflow,
            awaiting_review=awaiting_review,
            owes_video=owes_video,
        )

    except Exception as exc:
        return _handle_pipeline_error(exc, start, topic, brand, workflow)


def _resolve_brand_and_workflow(
    mode: str,
    brand: str,
    project: Project,
    workflow: str | None,
) -> tuple[BrandProfile | None, str, Workflow | None, dict[str, str] | None]:
    from automedia.core.workflow import WorkflowLoader
    from automedia.manifests.brand_profile_schema import (
        BrandProfile,
        load_brand_profile,
        load_brand_profiles,
    )

    brand_profile: BrandProfile | None = None
    profiles = load_brand_profiles()
    if brand in profiles:
        brand_profile = profiles[brand]
    else:
        brand_profile_path = os.path.join(project.project_dir, "brand-profile.yaml")
        try:
            brand_profile = load_brand_profile(brand_profile_path)
        except (FileNotFoundError, ValueError):
            brand_profile = None

    if mode == "auto" and brand_profile is not None and brand_profile.platforms:
        derived = _derive_mode_from_platforms(brand_profile.platforms)
        if derived:
            mode = derived
            log.info(
                "pipeline.mode_derived",
                mode=mode,
                platforms=brand_profile.platforms,
            )

    workflow_obj: Workflow | None = None
    if workflow is not None:
        try:
            workflow_loader = WorkflowLoader()
            workflow_obj = workflow_loader.load(workflow)
            log.info(
                "pipeline.workflow.loaded",
                workflow=workflow,
                mode=workflow_obj.mode,
                platforms=workflow_obj.platforms,
            )
        except (FileNotFoundError, ValueError) as exc:
            log.warning(
                "pipeline.workflow.load_failed",
                workflow=workflow,
                error=str(exc),
                hint="Pipeline will continue without workflow overrides.",
            )

    workflow_prompts: dict[str, str] | None = None
    if workflow_obj is not None and brand_profile is not None:
        brand_dict = _merge_workflow_config(workflow_obj, asdict(brand_profile))
        # Keep workflow-level overrides that BrandProfile doesn't accept;
        # they are consumed directly from workflow_obj downstream.
        brand_dict.pop("workflow_gates", None)
        brand_dict.pop("workflow_prompts", None)
        try:
            brand_profile = BrandProfile(**brand_dict)
        except (TypeError, ValueError) as exc:
            log.warning(
                "pipeline.workflow.merge_failed",
                workflow=workflow,
                error=str(exc),
                hint="Workflow merge produced invalid brand profile. "
                "Falling back to original brand config.",
            )
        if workflow_obj.prompts is not None:
            workflow_prompts = dict(workflow_obj.prompts)
        mode = workflow_obj.mode
        log.info(
            "pipeline.workflow.mode_override",
            workflow=workflow,
            mode=mode,
        )

    return brand_profile, mode, workflow_obj, workflow_prompts


def _select_gates(
    mode: str,
    brand_profile: BrandProfile | None,
    resume_from: str | None,
    project_dir: str,
    progress: PipelineProgress | None,
    workflow_obj: Workflow | None = None,
    brand: str | None = None,
    platforms: list[str] | None = None,
    auto_resume: bool = False,
) -> tuple[list[str], list[BaseGate]]:
    import automedia.gates  # noqa: F401

    gate_names, override_fm = _compose_gate_list(mode, platform_config=None)

    if brand_profile is not None and brand_profile.platforms:
        active_platforms = list(brand_profile.platforms)
        if platforms is not None:
            active_platforms = [p for p in active_platforms if p in platforms]
        if active_platforms:
            brand_dict = asdict(brand_profile)
            combined_gate_config = _collect_platform_gate_modifiers(brand_dict, active_platforms)
            if combined_gate_config:
                gate_names, platform_ofm = _compose_gate_list(mode, {"gates": combined_gate_config})
                override_fm = platform_ofm
                log.info(
                    "pipeline.gate_modifiers_applied",
                    platform_count=len(active_platforms),
                    gate_count=len(gate_names),
                )

    # OverridesLoader YAML rules apply on top of brand profile modifiers
    if brand is not None:
        overrides_loader = OverridesLoader()
        overrides_modifiers = overrides_loader.load_gate_modifiers(brand)
        if overrides_modifiers is not None:
            gate_names, yaml_ofm = _compose_gate_list(mode, {"gates": overrides_modifiers})
            override_fm = yaml_ofm
            log.info(
                "pipeline.override_gates_applied",
                brand=brand,
                gate_count=len(gate_names),
            )

    # Workflow gate modifiers override platform-level modifiers
    if workflow_obj is not None and workflow_obj.gates is not None:
        gate_names, workflow_ofm = _compose_gate_list(mode, {"gates": workflow_obj.gates})
        override_fm = workflow_ofm
        log.info(
            "pipeline.workflow_gates_applied",
            workflow=getattr(workflow_obj, "name", "?"),
            gate_count=len(gate_names),
        )

    # Merge override_fm with all other sources (YAML rules, brand profile)
    override_fm = _collect_gate_failure_overrides(
        brand_profile=brand_profile,
        workflow_obj=workflow_obj,
        brand=brand,
        base_overrides=override_fm,
    )

    if auto_resume and resume_from is None:
        auto_point = _find_auto_resume_point(project_dir, mode, gate_names)
        if auto_point is not None:
            resume_from = auto_point
            log.info("pipeline.auto_resume", gate=auto_point)
        else:
            log.info("pipeline.auto_resume.none", hint="no prior passed gate; full run")

    if resume_from is not None:
        try:
            idx = gate_names.index(resume_from)
            gate_names = gate_names[idx:]
        except ValueError:
            raise ValueError(
                f"resume_from gate {resume_from!r} not found in mode {mode!r} gate list"
            ) from None

    if resume_from is not None:
        _verify_resume_integrity(project_dir, resume_from, _MODE_MAP.get(mode, []))

    gate_names = _filter_gates_by_tier(gate_names)
    gates = _build_gates_from_names(gate_names, override_failure_mode=override_fm)
    if progress is not None:
        progress.set_gate_names([g.gate_name for g in gates])
    log.info("pipeline.gates_constructed", gate_count=len(gates), gate_names=gate_names)

    return gate_names, gates


def clear_stale_hitl_state(project_dir: str) -> None:
    """Delete a leftover HITL decision so it cannot decide a later run.

    ``.hitl_state.json`` is written by ``automedia hitl approve`` and consumed
    (and deleted) by the waiting run.  If a run dies between those two steps the
    file survives, and the *next* run over the same project would read it and
    auto-approve its own review without a human ever deciding.  Clearing at run
    start makes the file single-use in practice as well as in the reader.

    Best-effort: a missing directory, a missing file, or a filesystem error must
    never stop a pipeline from starting.
    """
    if not project_dir:
        return
    state_file = Path(project_dir) / ".hitl_state.json"
    try:
        state_file.unlink(missing_ok=True)
    except OSError:
        log.warning("pipeline.hitl_state_clear_failed", path=str(state_file))


def _latest_draft(project_dir: str | Path) -> Path | None:
    """Return the newest ``01_content/drafts/*.md`` file, if any."""
    drafts = Path(project_dir) / DRAFTS
    if not drafts.is_dir():
        return None
    candidates = [path for path in drafts.glob("*.md") if path.is_file()]
    if not candidates:
        return None
    try:
        return max(candidates, key=lambda path: (path.stat().st_mtime_ns, path.name))
    except OSError:
        return None


def _build_pipeline_context(
    topic: str,
    brand: str,
    mode: str,
    project: Project,
    config: dict[str, Any],
    tenant_id: str,
    brand_profile: BrandProfile | None,
    director: bool,
    force_provenance: bool,
    default_lang: str | None,
    source_path: str,
    source_url: str,
    correlation_id: str,
    gate_names: list[str],
    skip_review: bool = False,
    hitl_timeout_s: float | None = None,
    hitl_on_timeout: str | None = None,
    resume_from: str | None = None,
    workflow_prompts: dict[str, str] | None = None,
    platforms: list[str] | None = None,
) -> GateContext:
    from automedia.engines import resolve_video_engine
    from automedia.engines.errors import (
        EngineExecutionError,
        EngineNotFoundError,
        EngineUnavailableError,
    )
    from automedia.gates._context import GateContext
    from automedia.hitl import HITLConfig
    from automedia.pipelines.language_config import resolve_language_config

    lang_config = resolve_language_config(
        brand_profile=brand_profile,
        default_lang=default_lang,
    )

    engine_gate_config: dict[str, Any] = {}
    if isinstance(config, dict):
        raw_gate_config = config.get("gate_engine")
        if isinstance(raw_gate_config, dict):
            engine_gate_config = raw_gate_config
    hitl_timeout_s = (
        hitl_timeout_s if hitl_timeout_s is not None else engine_gate_config.get("hitl_timeout_s")
    )

    try:
        hitl_cfg = HITLConfig(preset_name="director" if director else "automated")
        hitl_config: dict[str, Any] = {
            "enabled_nodes": [n for n in hitl_cfg.list_nodes() if n.get("autoset") == "human"],
            "default_executor": "agent",
        }
    except Exception:
        log.warning(
            "pipeline.hitl_config_failed", hint="HITL config unavailable, using empty fallback"
        )
        hitl_config = {
            "enabled_nodes": [],
            "default_executor": "agent",
        }
    # Only forward an explicitly resolved value. Leaving the key absent lets H0
    # apply the canonical default from ``automedia.hitl.constants`` — the same
    # constant the gate engine and ``wait_for_hitl`` fall back to — so the pause
    # budget has exactly one Python owner rather than being restated here.  The
    # YAML config default ``gate_engine.hitl_timeout_s`` mirrors that constant
    # (YAML cannot import Python); a drift test pins the two together.
    if hitl_timeout_s is not None:
        hitl_config["timeout_s"] = hitl_timeout_s
    resolved_on_timeout = (
        hitl_on_timeout
        if hitl_on_timeout is not None
        else engine_gate_config.get("hitl_on_timeout")
    )
    if resolved_on_timeout is not None:
        hitl_config["on_timeout"] = resolved_on_timeout

    gate_context = GateContext(
        topic=topic,
        brand=brand,
        project_id=project.project_id,
        project_dir=project.project_dir,
        config=config,
        tenant_id=tenant_id,
        lang_config=lang_config,
        mode=mode,
        force_provenance=force_provenance,
        brand_profile=asdict(brand_profile) if brand_profile is not None else None,
        correlation_id=correlation_id,
    )

    # An explicit ``platforms`` argument (``--platforms`` / UI selection) wins
    # over the brand profile's list, which is only a default (#494): the media
    # stage reads the spec from this context, so ignoring the argument here is
    # what shipped a 16:9 video for a douyin-targeted run.
    effective_platforms = (
        list(platforms)
        if platforms
        else (list(brand_profile.platforms) if brand_profile is not None else [])
    )
    gate_context["brand_platforms"] = effective_platforms

    gate_context["media_specs"] = {}
    if effective_platforms:
        from automedia.core.media_spec import resolve_media_specs

        gate_context["media_specs"] = resolve_media_specs(
            asdict(brand_profile) if brand_profile is not None else {},
            effective_platforms,
        )

    gate_context["hitl_config"] = hitl_config
    gate_context["hitl_preset"] = "director" if director else "automated"
    gate_context["skip_review"] = skip_review

    if workflow_prompts is not None:
        gate_context["workflow_prompts"] = workflow_prompts
        log.info("pipeline.workflow_prompts_applied", templates=sorted(workflow_prompts))

    hyperframes_available = _check_hyperframes(mode=mode)
    video_engine_available = False
    try:
        resolve_video_engine(config)
        video_engine_available = True
    except (EngineNotFoundError, EngineExecutionError, EngineUnavailableError):
        pass
    gate_context["hyperframes_available"] = hyperframes_available or video_engine_available
    if gate_context["hyperframes_available"]:
        log.info("pipeline.hyperframes.check", available=True)
    elif mode in ("auto", "video_only"):
        log.warning(
            "pipeline.hyperframes.missing_video_mode",
            mode=mode,
            hint="Install: npm install -g hyperframes. Video gates will be skipped.",
        )
    else:
        log.info(
            "pipeline.hyperframes.skip",
            mode=mode,
            reason="hyperframes not required for this mode",
        )

    if source_path or source_url:
        material = _resolve_source_material(source_path=source_path, source_url=source_url)
        if material is None:
            log.info(
                "pipeline.source_material.empty",
                hint="Both source_path and source_url are empty — skipping",
            )
        elif "error" in material:
            log.warning(
                "pipeline.source_material.failed",
                error=material["error"],
                hint="Falling back to LLM-only mode",
            )
            gate_context["source_content"] = ""
        else:
            gate_context["source_content"] = material["content"]
            gate_context["source_material"] = material
            log.info(
                "pipeline.source_material.loaded",
                type=material.get("type"),
                path=material.get("path"),
                content_len=len(material["content"]),
            )

    if not gate_context.get("content", "").strip():
        draft_path = _latest_draft(project.project_dir)
        draft_text = ""
        if draft_path is not None:
            try:
                draft_text = draft_path.read_text(encoding="utf-8").strip()
            except OSError as exc:
                log.warning(
                    "pipeline.resume.draft_unreadable",
                    path=str(draft_path),
                    error=str(exc),
                )
        if draft_text:
            gate_context["content"] = draft_text
            gate_context["draft"] = draft_text
            # #599: remember WHICH draft was rehydrated. Downstream narration
            # provenance must name this file, not re-glob for the newest one.
            gate_context["content_source_path"] = str(draft_path)
            log.info(
                "pipeline.resume.draft_rehydrated",
                path=str(draft_path),
                chars=len(draft_text),
            )
        else:
            text_producing_modes = {
                "auto",
                "text_only",
                "text_with_cover",
                "social-thread",
                "short-video",
                "image-carousel",
                "repurpose",
            }
            from automedia.core.llm_client import llm_provider_configured

            if mode in text_producing_modes and llm_provider_configured(config):
                # Fail-closed: write_draft raises on LLM error / empty content.
                # No placeholder fallback — a missing draft is a hard failure.
                from automedia.pipelines.draft_writer import write_draft

                write_draft(gate_context)
            else:
                # qa_only / video_only: no article draft is expected.
                # Text-producing modes also land here when no LLM provider is
                # configured (e.g. hermetic tests / unconfigured env).
                placeholder = f"[content skipped in {mode} mode]"
                gate_context["content"] = placeholder
                gate_context["draft"] = placeholder
                if resume_from is not None:
                    log.warning(
                        "pipeline.resume.draft_missing",
                        project_dir=project.project_dir,
                        mode=mode,
                        resume_from=resume_from,
                    )
                if mode in text_producing_modes:
                    log.info("pipeline.content_placeholder", mode=mode, reason="llm_unconfigured")
                else:
                    log.info("pipeline.content_placeholder", mode=mode, placeholder=placeholder)

    if mode == "social-thread":
        gate_context["content_format"] = "social_thread"
        log.info("pipeline.content_format", format="social_thread")
    if mode == "short-video":
        gate_context["content_format"] = "short_video"
        log.info("pipeline.content_format", format="short_video")

    return gate_context


_ENGINE_RETRY_DEFAULTS: dict[str, int | float] = {
    "max_retries": 3,
    "retry_delay": 1.0,
    "max_quality_retries": 3,
    "max_regenerations": 2,
    # Soft watchdog per gate execution (#733): 0 disables it.  Video renders
    # and H0 human-review waits are legitimate long phases, so the watchdog
    # is opt-in; unattended cron deployments are expected to enable it.
    "gate_timeout_s": 0.0,
}


def _engine_retry_settings(config: dict[str, Any] | None) -> dict[str, int | float]:
    """Read and validate the ``gate_engine`` retry knobs from *config*."""
    raw = config.get("gate_engine") if isinstance(config, dict) else None
    configured = raw if isinstance(raw, dict) else {}

    def _read(key: str, minimum: int | float, coerce: type[int] | type[float]) -> int | float:
        value = configured.get(key, _ENGINE_RETRY_DEFAULTS[key])
        try:
            parsed = coerce(value)
        except (TypeError, ValueError):
            log.warning("pipeline.gate_engine.invalid_setting", key=key, value=value)
            parsed = coerce(_ENGINE_RETRY_DEFAULTS[key])
        if parsed < minimum:
            log.warning("pipeline.gate_engine.out_of_range_setting", key=key, value=value)
            parsed = coerce(_ENGINE_RETRY_DEFAULTS[key])
        return parsed

    return {
        "max_retries": _read("max_retries", 1, int),
        "retry_delay": _read("retry_delay", 0.0, float),
        "max_quality_retries": _read("max_quality_retries", 0, int),
        "max_regenerations": _read("max_regenerations", 0, int),
        "gate_timeout_s": _read("gate_timeout_s", 0.0, float),
    }


def _setup_and_run_engine(
    gates: list[BaseGate],
    hooks: list[GateHook] | None,
    director: bool,
    project: Project,
    gate_context: GateContext | dict[str, Any],
    progress: PipelineProgress | None,
    wait_for_hitl: bool,
    engine_config: dict[str, Any] | None = None,
) -> tuple[bool, list[dict[str, Any]], bool]:
    from automedia.hooks.cost_tracker import CostTracker
    from automedia.hooks.pipeline_history import PipelineHistoryHook
    from automedia.pipelines.gate_engine import GateEngine, register_engine, unregister_engine

    all_hooks: list[GateHook] = list(hooks) if hooks else []
    all_hooks.append(CostTracker(project.project_dir))
    all_hooks.append(PipelineHistoryHook())

    retry = _engine_retry_settings(engine_config)
    engine = GateEngine(
        gates,
        hooks=all_hooks,
        max_retries=int(retry["max_retries"]),
        retry_delay=float(retry["retry_delay"]),
        max_quality_retries=int(retry["max_quality_retries"]),
        max_regenerations=int(retry["max_regenerations"]),
        pause_on_approval=director,
        # Fires once, right before the first V gate: V0–V7 inspect media
        # artifacts this pipeline must produce first (P0-1 wiring).
        media_stage=_produce_media_assets,
        wait_for_hitl=wait_for_hitl,
        gate_timeout_s=float(retry["gate_timeout_s"]),
    )
    register_engine(project.project_id, engine)

    try:
        success, results = engine.run(gate_context, progress=progress)
        # Read the park flag while the engine is still alive: this is what lets
        # _finalize_pipeline report "awaiting_review" instead of folding the run
        # into success/partial.  Must happen before unregister_engine() below.
        hitl_awaiting = engine.hitl_awaiting
    finally:
        unregister_engine(project.project_id)

    return success, results, hitl_awaiting


def _video_render_failure_note(gate_context: GateContext | dict[str, Any]) -> str:
    """Return the latest ``video_render_failed`` media-stage note, or ``""``."""
    notes = gate_context.get("_media_stage_notes") or []
    for note in reversed(notes if isinstance(notes, list) else []):
        if isinstance(note, dict) and note.get("event") == "video_render_failed":
            return str(note.get("error") or "video render failed")[:300]
    return "no video artifact was produced"


def _finalize_pipeline(
    success: bool,
    results: list[dict[str, Any]],
    mode: str,
    gate_context: GateContext | dict[str, Any],
    project: Project,
    config: dict[str, Any],
    brand: str,
    topic: str,
    start: float,
    workflow: str | None,
    awaiting_review: bool = False,
    owes_video: bool = False,
) -> PipelineResult:
    from automedia.core.llm_client import get_usage_summary
    from automedia.pipelines.gate_engine import PipelineResult

    # Media production already ran before the first V gate (the GateEngine
    # ``media_stage`` hook) — that is what lets V2/V5/V7 inspect real artifacts.
    # This call is the idempotent safety net for the two paths that never reach
    # that hook: modes with no V gate at all (image-carousel / text_with_cover)
    # and runs that stopped at an earlier gate.  ``_produce_media_assets``
    # returns immediately when it has already run.
    _produce_media_assets(gate_context)

    assets = _collect_assets(gate_context)
    _record_gate_md5s(project.project_dir, results)
    gates_log = _build_gates_log(results)
    _write_run_gate_report(project.project_dir, gates_log, results, gate_context)

    end = time.monotonic()
    # The parked state is checked FIRST and short-circuits the success/partial
    # trichotomy: a run that stopped at a review gate has not finished, so it
    # must never be reported as "partial" (nor downgraded by the video check
    # below, whose ``status == "success"`` guard this value no longer matches).
    status = "awaiting_review" if awaiting_review else ("success" if success else "partial")

    # A run that owes a video artifact must produce one.  When nothing was
    # produced (no video engine configured, no image/audio inputs, engine error)
    # its V gates report ``skipped`` (see ``gates/_result.missing_input_result``)
    # — a run whose whole video track was skipped is *incomplete*, not
    # successful.  Without this downgrade an unattended run exits 0 and looks
    # green while delivering no video.
    #
    # ``owes_video`` is computed by the caller, not re-derived from ``mode``
    # here: ``auto`` both ATTEMPTS a video (the media stage runs for it) and is
    # the default when no mode is named, so the mode string cannot say whether
    # this particular run owes one.  "Attempts a video" is therefore a superset
    # of "owes a video", and keying this on the mode set alone left every
    # ``auto`` run that genuinely owed a video reporting success.
    video_produced = bool(gate_context.get("video_path"))
    video_failure = _video_render_failure_note(gate_context)
    if status == "success" and owes_video and not video_produced:
        status = "partial"
        # Two distinct shapes hide behind "no video": the media stage produced
        # *something* (audio/subtitles) but not a video, versus it produced
        # *nothing at all* (no narratable content, media tooling unavailable,
        # or a media-stage failure — the notes in the gate report's
        # ``media_stage`` block say which).  The hint names the shape so an
        # operator can tell an engine-config problem from a content problem
        # without re-reading logs (issue #342).
        if not gate_context.get("required_files"):
            hint = (
                "the media stage produced no artifacts at all (no narratable "
                "content, media tooling unavailable, or a media-stage failure — "
                "see media_stage notes in the gate report); configure media "
                "tooling / provide source material, or use a text-only mode"
            )
        else:
            hint = (
                "no video artifact was produced, so this mode's V gates were "
                "skipped; with allow_degrade disabled a failed hyperframes "
                "render fails the video track instead of writing a slideshow "
                "(#414) — check the video_render_failed note in the gate "
                "report, fix the renderer, or set "
                "engines.video.hyperframes.allow_degrade to accept a marked "
                "slideshow"
            )
        log.warning(
            "pipeline.video_not_produced",
            mode=mode,
            hint=hint,
        )

    # Job-level honesty (#476): a run that owed a video and produced none
    # carries ``video_render_failed`` on the RESULT object — visible whether
    # it ended ``partial`` or parked at ``awaiting_review``.  Gate-report
    # notes alone let a parked run present as a clean "awaiting_review".
    if owes_video and not video_produced and video_failure:
        blocked_by = [f"video_render_failed: {video_failure}"]
        log.warning("pipeline.blocked_by_video_render", blocked_by=blocked_by)
    else:
        blocked_by = []

    log.info(
        "pipeline.complete",
        status=status,
        duration_s=end - start,
        project_id=project.project_id,
    )

    usage_summary = get_usage_summary()

    mode_gates = _MODE_MAP.get(mode, [])
    failed_gate = next(
        (e.gate_name for e in gates_log if e.status in ("failed", "error")),
        None,
    )
    # A gate that opted into ``continue_on_exhaustion`` (G0, #626) records its
    # failure but lets the remaining gates run.  Those gates DO appear in the
    # report, so they are not "affected" — only gates the failure genuinely
    # prevented from running stay in the affected set.
    executed_gates = {entry.gate_name for entry in gates_log}
    affected_downstream = [
        gate
        for gate in _compute_affected_downstream(mode_gates, failed_gate)
        if gate not in executed_gates
    ]

    return PipelineResult(
        status=cast(Literal["success", "failed", "partial", "awaiting_review"], status),
        project_id=project.project_id,
        project_dir=project.project_dir,
        topic=topic,
        brand=brand,
        assets=assets,
        gates_log=gates_log,
        start_time=start,
        end_time=end,
        total_duration_s=end - start,
        affected_downstream=affected_downstream,
        usage=usage_summary,
        workflow=workflow or "",
        blocked_by=blocked_by,
    )


def _handle_pipeline_error(
    exc: Exception,
    start: float,
    topic: str,
    brand: str,
    workflow: str | None,
) -> PipelineResult:
    from automedia.core.llm_client import get_usage_summary
    from automedia.pipelines.gate_engine import PipelineResult

    end = time.monotonic()
    usage_summary = get_usage_summary()
    log.error(
        "pipeline.failed",
        error=str(exc),
        duration_s=end - start,
        topic=topic,
        brand=brand,
    )
    return PipelineResult(
        status="failed",
        topic=topic,
        brand=brand,
        start_time=start,
        end_time=end,
        total_duration_s=end - start,
        error=str(exc),
        usage=usage_summary,
        workflow=workflow or "",
    )


# ---------------------------------------------------------------------------
# Internal helpers used by run_full_pipeline
# ---------------------------------------------------------------------------


def _resolve_source_material(
    source_path: str = "",
    source_url: str = "",
) -> dict[str, Any] | None:
    """Load source material from a file path and/or URL.

    Returns a dict with ``"content"``, ``"type"``, ``"path"`` keys on
    success, a dict with ``"error"`` on failure, or ``None`` when both
    parameters are empty.

    Supported file types: ``.md``, ``.txt``, ``.pdf`` (via OPPAdapter).
    If *source_path* is a directory, it is scanned for the first
    readable document (sorted alphabetically).
    """
    if not source_path and not source_url:
        return None

    contents: list[str] = []
    warnings_: list[str] = []
    result_type: str = ""
    result_path: str = ""

    # --- File path ---
    if source_path:
        path = Path(source_path)
        try:
            if path.is_dir():
                readable = sorted(
                    p
                    for p in path.iterdir()
                    if p.is_file() and p.suffix.lower() in (".md", ".txt", ".pdf")
                )
                if not readable:
                    return {"error": "Source directory contains no readable documents"}
                path = readable[0]

            if not path.exists():
                warnings_.append(f"Source path not found: {source_path}")
            else:
                ext = path.suffix.lower()
                if ext == ".md":
                    content = path.read_text(encoding="utf-8")
                    result_type = "md"
                elif ext == ".txt":
                    content = path.read_text(encoding="utf-8")
                    result_type = "txt"
                elif ext == ".pdf":
                    from automedia.omni.opp_adapter import OPPAdapter

                    adapter = OPPAdapter()
                    opp_result = adapter.extract(str(path))
                    content = opp_result.md_content
                    result_type = "pdf"
                else:
                    warnings_.append(f"Unsupported file type: {ext}")
                    content = None

                if content is not None:
                    contents.append(content)
                    result_path = str(path.resolve())
        except Exception as exc:
            warnings_.append(str(exc))

    # --- URL ---
    if source_url:
        try:
            import urllib.request
            from urllib.parse import urlparse

            scheme = urlparse(source_url).scheme.lower()
            if scheme not in ("http", "https"):
                raise ValueError(f"unsupported URL scheme: {scheme or '(none)'}")
            with urllib.request.urlopen(  # noqa: S310  # nosec B310 — scheme restricted to http(s) above
                source_url, timeout=30
            ) as resp:
                url_content = resp.read().decode("utf-8")
            contents.append(url_content)
            if not result_type:
                result_type = "url"
            if not result_path:
                result_path = source_url
        except Exception as exc:
            warnings_.append(f"Failed to fetch URL: {exc}")

    if not contents:
        return {"error": "; ".join(warnings_) if warnings_ else "No content could be loaded"}

    result: dict[str, Any] = {
        "content": "\n\n".join(contents),
        "type": result_type,
        "path": result_path,
    }
    if warnings_:
        result["warnings"] = warnings_
    return result


def _collect_gate_failure_overrides(
    brand_profile: BrandProfile | None = None,
    workflow_obj: Workflow | None = None,
    brand: str | None = None,
    base_overrides: dict[str, str] | None = None,
) -> dict[str, str]:
    """Merge gate failure-mode overrides from all available sources.

    Sources merged in order (last wins):
    1. *base_overrides* (from platform/workflow/override modifiers)
    2. Brand profile platform gate modifiers
    3. YAML override rules (via ``OverridesLoader``)
    4. Workflow ``gates.override_failure_mode``

    Parameters
    ----------
    brand_profile:
        Optional brand profile with per-platform gate config.
    workflow_obj:
        Optional workflow object with ``gates.override_failure_mode``.
    brand:
        Brand name for filtering YAML override rules.
    base_overrides:
        Existing overrides to use as starting point.

    Returns
    -------
    dict[str, str]
        Merged ``{gate_name: failure_mode}`` mapping.
    """
    result: dict[str, str] = dict(base_overrides) if base_overrides else {}

    # Source: Brand profile platform gate modifiers
    if brand_profile is not None and hasattr(brand_profile, "platforms"):
        platforms = brand_profile.platforms
        if platforms:
            brand_dict = asdict(brand_profile)
            combined = _collect_platform_gate_modifiers(brand_dict, list(platforms))
            if combined and "override_failure_mode" in combined:
                result.update(combined["override_failure_mode"])

    # Source: YAML override rules
    try:
        overrides_loader = OverridesLoader()
        modifiers = overrides_loader.load_gate_modifiers(brand)
        if modifiers and "override_failure_mode" in modifiers:
            result.update(modifiers["override_failure_mode"])
    except Exception as exc:
        log.debug(
            "pipeline.override_rules.load_failed",
            brand=brand,
            error=str(exc),
        )

    # Source: Workflow gate modifiers
    if (
        workflow_obj is not None
        and hasattr(workflow_obj, "gates")
        and workflow_obj.gates is not None
    ):
        ofm = workflow_obj.gates.get("override_failure_mode", {})
        if isinstance(ofm, dict):
            result.update(ofm)

    return result


def _build_gates_from_names(
    names: list[str],
    registry: GateRegistry | None = None,
    override_failure_mode: dict[str, str] | None = None,
) -> list[BaseGate]:
    """Instantiate gates by name from the registry.

    Parameters
    ----------
    names:
        Gate name strings to instantiate.
    registry:
        Gate registry instance.  Defaults to module-level ``_registry``.
    override_failure_mode:
        Optional mapping of gate_name -> override failure mode.
        Applied per-instance via ``object.__setattr__`` so the class-level
        ``_failure_mode`` ClassVar is preserved for future instantiations.
    """
    from automedia.gates.base import _registry

    kept_names = _filter_gates_by_tier(names)
    reg = registry if registry is not None else _registry
    gates = [reg.get(n)() for n in kept_names]

    if override_failure_mode:
        for gate in gates:
            new_fm = override_failure_mode.get(gate.gate_name)
            if new_fm is not None:
                object.__setattr__(gate, "_failure_mode", new_fm)

    return gates


def _build_gates_log(results: list[dict[str, Any]]) -> list[GateLogEntry]:
    """Convert raw gate result dicts into :class:`GateLogEntry` items.

    A gate that reports an explicit ``status`` keeps it verbatim — including
    ``"review"`` (partial coverage, #498).  This is
    what makes ``"skipped"`` visible all the way to ``PipelineResult``, the
    gate report and the CLI — before health-assessment P0-1 every skipped V
    gate was flattened to ``"passed"`` here, so an un-run video QA suite
    rendered as "pass" in the report.

    A parked HITL gate (``_hitl_awaiting``) has no pass/fail verdict yet, so it
    keeps its own status instead of being flattened to ``"passed"``: the report
    maps a status it does not recognise to its ``"review"`` verdict, which keeps
    the outstanding decision visible.
    """
    from automedia.pipelines.gate_engine import GateLogEntry

    entries: list[GateLogEntry] = []
    for r in results:
        passed = r.get("passed", True)
        reported = r.get("status")
        status: Literal["passed", "failed", "error", "skipped", "review"] = (
            "passed" if passed else "failed"
        )
        # "review" (#498): the gate ran and judged part of the artifact but
        # coverage was incomplete (e.g. V1 with unjudged scenes).  First-class
        # — flattening it to "passed" was exactly the false green #498 fixes.
        if reported in ("skipped", "passed", "failed", "error", "review"):
            status = reported
        elif r.get("_hitl_awaiting") is True:
            status = cast(
                Literal["passed", "failed", "error", "skipped", "review"], "awaiting_hitl"
            )
        entries.append(
            GateLogEntry(
                gate_name=r.get("gate", "unknown"),
                status=status,
                duration_s=r.get("duration_s", 0.0),
                error=r.get("error"),
                # The gate's own explanation of a skip, preserved verbatim
                # (issue #285).  A skip without a reason is a report that
                # cannot distinguish "no input" from "absent tooling".
                skip_reason=(r.get("reason") or r.get("detail")) if status == "skipped" else None,
                # Same for a partial-coverage review (#498): the judged=X/Y
                # counts are the whole point — a review without them is the
                # opacity the status exists to remove.
                reason=r.get("reason") if status == "review" else None,
            )
        )
    return entries


def _media_stage_report_block(
    gate_context: GateContext | dict[str, Any],
) -> dict[str, Any] | None:
    """Build the gate-report ``media_stage`` block from the run's context.

    中文说明：``None`` 表示"本运行没有可报告的媒体阶段事实"（媒体阶段没跑、
    也没产出、也没注记——例如纯文本模式）；只要阶段产出过产物或登记过注记，
    就如实带出。注记是"视频轨为什么空"的唯一可读来源（issue #342）。
    """
    raw_notes = gate_context.get("_media_stage_notes")
    notes: list[dict[str, Any]] = (
        [dict(n) for n in raw_notes if isinstance(n, dict)] if isinstance(raw_notes, list) else []
    )
    produced = [p for p in (gate_context.get("required_files") or []) if isinstance(p, str)]
    if not notes and not produced:
        return None
    block: dict[str, Any] = {"notes": notes, "produced_files": produced}
    # 结构化视频字段（#414/#576）：除了 notes 里的事件，报告顶层也给出
    # degraded/renderer/reason 与 engine_used/fallback_reason/fallback_chain，
    # 机器读者不必解析日志式注记。
    video_info: dict[str, Any] = {}
    degraded = gate_context.get("video_degraded")
    if degraded:
        video_info.update(
            {
                "degraded": True,
                "renderer": str(degraded),
                "reason": str(gate_context.get("video_degraded_reason") or ""),
            }
        )
    engine_used = gate_context.get("video_engine_used")
    if engine_used:
        video_info["engine_used"] = str(engine_used)
    fallback_reason = gate_context.get("video_fallback_reason")
    if fallback_reason:
        video_info["fallback_reason"] = str(fallback_reason)
    fallback_chain = gate_context.get("video_fallback_chain")
    if fallback_chain:
        video_info["fallback_chain"] = fallback_chain
    if video_info:
        block["video"] = video_info
    return block


def _write_run_gate_report(
    project_dir: str,
    gates_log: list[GateLogEntry],
    gate_results: list[dict[str, Any]],
    gate_context: GateContext | dict[str, Any] | None = None,
) -> None:
    """Write the per-run gate report under ``05_review/gate-report/``.

    Rendered LIVE (``gate_results`` passed) so rows carry per-check detail
    and H0 ``_hitl_approved`` semantics.  Write errors are logged and
    silently skipped — a report-write failure must never fail the pipeline.
    """
    from automedia.pipelines.gate_report import render_gate_report, write_gate_report

    media_stage = _media_stage_report_block(gate_context) if gate_context is not None else None
    try:
        rendered = render_gate_report(project_dir, gates_log, gate_results, media_stage=media_stage)
        write_gate_report(project_dir, cast(dict[str, Any], cast(object, rendered)))
    except Exception as exc:  # report is derived output, never critical
        log.warning(
            "pipeline.gate_report_write_failed",
            project_dir=project_dir,
            error=str(exc),
        )


def _collect_video_assets(
    gate_context: GateContext | dict[str, Any], project: Project | None = None
) -> dict[str, Any]:
    """Collect video assets from gate_context into HyperFramesVideoEngine format.

    ``project`` is accepted for backward compatibility only — every asset is
    read from *gate_context* (paths are absolute by the time they land there).
    """
    # Gather images from gate_context (covers, body)
    images = []
    # Check for cover images
    cover_image = gate_context.get("cover_image", "")
    if cover_image and os.path.isfile(cover_image):
        images.append(cover_image)
    # Check for carousel/body images
    carousel_images = gate_context.get("carousel_images", [])
    images.extend(carousel_images)
    # Check for fallback frame
    fallback_frame = gate_context.get("fallback_frame", "")
    if fallback_frame and os.path.isfile(fallback_frame):
        images.append(fallback_frame)

    audio_path = gate_context.get("audio_path", "")
    subtitles_path = gate_context.get("subtitles_path", "")
    content = gate_context.get("content", "")

    # Only return if we have at least images + audio (minimum for video)
    if not images or not audio_path:
        return {}

    assets: dict[str, Any] = {
        "images": images,
        "audio": audio_path,
        "subtitles": subtitles_path or "",
        "template_dir": "",  # empty string = use shipped default hyperframes templates
        "content": content,
    }
    # Target frame size from the active platform's media spec (#378).  The
    # engine used to default to 1920x1080 unconditionally, so a douyin run
    # shipped a landscape video.  When no platform declares a *video* spec the
    # size is left unset on purpose: the engine config (or its own default) is
    # the operator's override and must not be shadowed by a generic 1080p.
    from automedia.core.media_spec import DEFAULT_SPEC, get_video_media_spec

    spec = get_video_media_spec(gate_context)
    if spec is not DEFAULT_SPEC and spec.width > 0 and spec.height > 0:
        assets["width"] = spec.width
        assets["height"] = spec.height
        if spec.fps > 0:
            assets["fps"] = spec.fps
    # Narration-aligned scene timeline (#351): per-scene durations/text plus
    # per-scene media drive the multi-scene composition.
    timeline_scenes = gate_context.get("video_timeline_scenes") or []
    if timeline_scenes:
        assets["scenes"] = timeline_scenes
        assets["scene_media"] = list(gate_context.get("scene_media") or [])
    return assets


# ---------------------------------------------------------------------------
# Media production stage — health-assessment P0-1 wiring
# ---------------------------------------------------------------------------

#: Prefix of the placeholder ``_build_pipeline_context`` injects when the mode
#: has no content-producing gate.  A media stage must never narrate it.
_CONTENT_PLACEHOLDER_PREFIX = "[content skipped in"

#: External commands the audio track needs.  Availability is probed with a
#: **real smoke call** (``<cli> --help``) before use so a broken tool degrades
#: to "nothing produced" (the V gates then report ``skipped``) instead of
#: raising from inside a subprocess call.  A bare ``shutil.which`` is not
#: enough: a command that exists but crashes on import (issue #343's
#: PYTHONPATH-poisoned ``whisper``) would pass an existence check and blow up
#: the real transcription later.
_MEDIA_TTS_COMMAND = "edge-tts"
_MEDIA_ASR_COMMAND = "whisper"

#: ``(modality, legacy CLI command)`` pairs the media stage needs.  The engine
#: layer is the primary availability signal; the CLI name is only the fallback
#: probe for the legacy direct-subprocess path in ``AudioPipeline``.
_MEDIA_MODALITY_COMMANDS: tuple[tuple[str, str], ...] = (
    ("tts", _MEDIA_TTS_COMMAND),
    ("asr", _MEDIA_ASR_COMMAND),
)

#: Wall-clock ceiling for one CLI smoke probe.  ``--help`` on a cold
#: interpreter imports the tool's whole dependency tree (``whisper`` pulls
#: torch), so the ceiling is generous — but a probe that cannot finish within
#: it cannot be trusted to finish a 600 s transcription either.
_CLI_SMOKE_PROBE_TIMEOUT_S = 60.0


def _cli_smoke_probe(cli_command: str) -> bool:
    """CLI 冒烟探测：命令存在**且** ``<cli> --help`` 能跑通才算可用。

    中文说明：``shutil.which`` 只回答"文件在不在 PATH 上"，回答不了"能不能
    跑"——issue #343 的实机样本是 ``whisper`` CLI 存在，却从被污染的
    ``PYTHONPATH`` 里捡到了不兼容的 numpy，一执行就 ``ImportError``。探测与
    执行必须同环境：这里故意**继承**当前进程的环境变量（不清洗
    ``PYTHONPATH``），因为真正的转写调用也会带着同一份环境跑——探测说能跑，
    实跑就真能跑；探测崩了，实跑也会崩。

    Args:
        cli_command: 待探测的 CLI 命令名（如 ``"whisper"``）。

    Returns:
        ``True`` 仅当命令存在且 ``--help`` 以 0 退出；探测超时/不可执行
        也算不可用。绝不上抛异常。
    """
    if shutil.which(cli_command) is None:
        return False
    try:
        completed = subprocess.run(  # noqa: S603 — probes the trusted tool named in _MEDIA_MODALITY_COMMANDS
            [cli_command, "--help"],
            capture_output=True,
            text=True,
            timeout=_CLI_SMOKE_PROBE_TIMEOUT_S,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        log.warning(
            "pipeline.media_stage.cli_smoke_probe_failed",
            cli=cli_command,
            error=str(exc),
            hint="command exists but could not be executed — treating as unavailable",
        )
        return False
    if completed.returncode != 0:
        log.warning(
            "pipeline.media_stage.cli_smoke_probe_failed",
            cli=cli_command,
            returncode=completed.returncode,
            stderr=(completed.stderr or "")[-500:],
            hint="command exists but --help exits non-zero — treating as unavailable",
        )
        return False
    return True


def _media_modality_available(
    modality: str,
    config: dict[str, Any] | None,
    cli_command: str,
) -> bool:
    """媒体能力可用性：优先问引擎，引擎不可用时回退到 CLI 冒烟探测。

    中文说明：只做存在性检查会同时漏掉两个方向的错判——把"引擎已安装、只是
    没有同名 CLI"错判成不可用（例如 ``whisper`` CLI 缺失但 ``faster-whisper``
    引擎已装），也会把"CLI 存在但一跑就崩"错判成可用（issue #343）。因此先让
    ``resolve_engine`` 解析并实例化配置的引擎——它内部已执行
    ``check_available``；任何异常（引擎未注册、依赖缺失、配置错误）都不外抛，
    回退到 :func:`_cli_smoke_probe` 的真实冒烟探测，保证旧路径仍然可用。

    Args:
        modality: 引擎模态（``"tts"`` / ``"asr"``）。
        config: 流水线配置，用于定位该模态配置的默认引擎。
        cli_command: 该模态对应的旧版 CLI 命令名（回退探测用）。

    Returns:
        True 表示引擎或 CLI 至少一条路径**真能跑**；绝不上抛异常。
    """
    try:
        from automedia.engines import resolve_engine

        engine = resolve_engine(modality, config)
        available = engine.check_available()
        if isinstance(available, tuple) and available and available[0] is True:
            return True
    except Exception as exc:
        log.debug(
            "pipeline.media_stage.engine_probe_failed",
            modality=modality,
            error=str(exc),
        )
    return _cli_smoke_probe(cli_command)


def _strip_narration_markup(text: str) -> str:
    """Drop markdown structure so the narrator reads prose, not headings.

    中文说明：CW 产出的是 Markdown 稿（``## 抖音短视频脚本：…`` /
    ``### 黄金开头``）。整段交给 TTS，旁白会真的把标题念出来（"抖音短视频脚本
    冒号…黄金开头"），字幕也跟着出现结构词。标题是给人看的分节标记，不是口播
    内容，因此在进入旁白之前剔除；列表/引用标记只去掉符号、保留文字。

    实现已迁到 :func:`automedia.pipelines.narration.strip_narration_markup`，
    那里同时处理 ``[画面：…]`` 这类舞台提示（#390），字幕链路共用同一份规则。
    """
    from automedia.pipelines.narration import strip_narration_markup

    return strip_narration_markup(text)


def _narration_text(text: str) -> str:
    """旁白正文：带口播标签的稿件只取标签后的口播行，否则整段清洗（#836）。

    中文说明：分镜稿里 ``**口播**：`` 之外还有画面/音效/转场提示，稿尾的
    「口播文案（可复制）」附录又是整段的复读。整稿走
    ``strip_narration_markup`` 会把「竖屏 9:16」和附录一起念出来，SRT 因此
    前后重复（#836）。有口播标签时交给结构抽取（#654），自由格式才退回
    词表层清洗。
    """
    if not text:
        return ""
    from automedia.pipelines.audio_pipeline import (
        extract_spoken_lines,
        has_spoken_labels,
    )

    if has_spoken_labels(text):
        return "\n".join(extract_spoken_lines(text))
    return _strip_narration_markup(text)


def _media_narration_text(gate_context: GateContext | dict[str, Any]) -> str:
    """媒体旁白文本：CW 产出的内容 → 源材料 → 空字符串（表示"无从产出"）。

    中文说明：``video_only`` 的门预设里没有 CW 门，``content`` 只会是
    ``_build_pipeline_context`` 注入的 ``[content skipped in ...]`` 占位符——
    拿它合成语音毫无意义。此时改用 ``source_content``（用户经 ``--source``
    提供的源材料），这也是该模式首次拥有一条可走通的真实路径。

    Args:
        gate_context: 门之间共享的上下文。

    Returns:
        可用于 TTS 的正文；无内容时返回 ``""``（调用方据此不产出任何媒体）。
    """
    content = str(gate_context.get("content", "") or "").strip()
    if content and not content.startswith(_CONTENT_PLACEHOLDER_PREFIX):
        return _narration_text(content)
    return _narration_text(str(gate_context.get("source_content", "") or "").strip())


def _note_media_stage(
    gate_context: GateContext | dict[str, Any],
    event: str,
    **detail: Any,  # noqa: ANN401 — forensic detail fields vary per event
) -> None:
    """登记一条媒体阶段结果注记，供 gate-report 的 ``media_stage`` 段呈现。

    中文说明：媒体阶段"零产物"的每条原因（无正文 / 工具缺失 / TTS 失败 /
    转写失败）都写进 ``_media_stage_notes``，``_write_run_gate_report`` 会把它
    带进 gate-report。此前唯一信号是 ``log.info`` 加上 V 门整排 ``skipped``，
    而 ``video_only`` 的 V 门本就缺乏诚实生产者——两条信号叠加后，"视频轨
    空转"在报告里与"正常跳过"无法区分（issue #342）。

    Args:
        gate_context: 门之间共享的上下文（注记写入 ``_media_stage_notes``）。
        event: 事件名（如 ``"no_content"``），与日志事件词汇保持一致。
        **detail: 附带的取证字段（如 ``error`` / ``missing``）。
    """
    notes = gate_context.get("_media_stage_notes")
    if not isinstance(notes, list):
        notes = []
        gate_context["_media_stage_notes"] = notes
    notes.append({"event": event, **detail})


def _produce_carousel_images(gate_context: GateContext | dict[str, Any]) -> None:
    """生成 ``image-carousel`` 模式的正文图并写入上下文。

    中文说明：这是原 ``_finalize_pipeline`` 的逻辑，只是位置从"所有门之后"
    前移到媒体阶段（同一函数同时服务 V 门前与 finalize 兜底两条路径）。

    Args:
        gate_context: 门之间共享的上下文；成功时写入 ``carousel_images``。
    """
    try:
        from automedia.pipelines.image_pipeline import ImagePipeline

        pipeline = ImagePipeline(config=gate_context.get("config"))
        topic = str(gate_context.get("topic", ""))
        content = str(gate_context.get("content", "") or "")
        carousel_images = pipeline.generate_body_images(
            topic=content or topic,
            project_dir=str(gate_context.get("project_dir", "")),
            count=4,
            brand=str(gate_context.get("brand", "")),
        )
        gate_context["carousel_images"] = carousel_images
        log.info("pipeline.carousel_images_generated", count=len(carousel_images))
    except Exception as exc:
        log.warning(
            "pipeline.carousel_images_failed",
            error=str(exc),
            hint="Carousel image generation failed — continuing without images",
        )


def _produce_cover_image(gate_context: GateContext | dict[str, Any]) -> None:
    """生成 ``text_with_cover`` 模式的封面图并写入上下文。

    Args:
        gate_context: 门之间共享的上下文；成功时写入 ``cover_image``。
    """
    try:
        from automedia.pipelines.image_pipeline import ImagePipeline

        pipeline = ImagePipeline(config=gate_context.get("config"))
        cover_image = pipeline.generate_single_cover(
            topic=str(gate_context.get("topic", "")),
            brand=str(gate_context.get("brand", "")),
            project_dir=str(gate_context.get("project_dir", "")),
        )
        gate_context["cover_image"] = cover_image
        log.info("pipeline.cover_image_generated", path=cover_image)
    except Exception as exc:
        log.warning(
            "pipeline.cover_image_failed",
            error=str(exc),
            hint="Cover image generation failed — continuing without cover",
        )


def _expected_md5_records(paths: list[str]) -> dict[str, dict[str, str]]:
    """Record only the expected digest; V7 computes the actual one at check time."""
    from automedia.core.md5_tracker import compute_md5

    return {path: {"expected": compute_md5(path)} for path in paths}


def _expected_voice_from_brand(brand_profile: dict[str, Any] | None) -> str:
    """Brand-asset expected TTS voice (same fallback chain as language_config).

    ``languages.<lang>.tts_voice`` → ``languages.zh.tts_voice`` → the zh-CN
    default.  Read-only over the brand dict; never hard-codes a voice outside
    the shared default.
    """
    languages = (brand_profile or {}).get("languages")
    if isinstance(languages, dict) and languages:
        for lang in ("zh",):
            lang_data = languages.get(lang)
            if isinstance(lang_data, dict):
                voice = lang_data.get("tts_voice")
                if isinstance(voice, str) and voice.strip():
                    return voice.strip()
    from automedia.pipelines.language_config import _ZH_DEFAULTS

    return str(_ZH_DEFAULTS["tts_voice"])


def _narration_source_draft(
    gate_context: GateContext | dict[str, Any],
) -> tuple[str, str] | None:
    """Return ``(absolute_path, project_relative_posix_path)`` of the narrated draft.

    The narration text is ``gate_context["content"]``; its on-disk origin is
    the draft CW registered in ``output_files`` (type ``article``) or, on a
    resumed run, the file rehydrated into ``content_source_path``.  We never
    glob for the newest draft here (issue #599): a later rewrite can add a newer
    file that the narrator never read, so guessing by mtime silently compares
    the subtitle with the wrong text.
    """
    project_dir = str(gate_context.get("project_dir", "") or "")
    candidates: list[str] = []
    output_files = gate_context.get("output_files") or []
    if isinstance(output_files, list):
        for entry in reversed(output_files):
            if isinstance(entry, dict) and entry.get("type") == "article":
                path = entry.get("path")
                if path:
                    candidates.append(str(path))
                    break
    remembered = gate_context.get("content_source_path")
    if isinstance(remembered, str) and remembered.strip():
        candidates.append(remembered)

    for raw in candidates:
        path = Path(raw)
        if not path.is_absolute():
            if not project_dir:
                continue
            path = Path(project_dir) / path
        if not path.is_file():
            continue
        if project_dir:
            try:
                relative = os.path.relpath(path, project_dir)
            except ValueError:  # different drive on Windows
                relative = str(path)
        else:
            relative = str(path)
        return str(path), relative.replace(os.sep, "/")
    return None


def _write_narration_provenance(
    gate_context: GateContext | dict[str, Any],
    *,
    audio_dir: str,
    narration_text: str,
    tts_meta: dict[str, str] | None = None,
) -> None:
    """Record which draft the narration read (issue #599), best-effort.

    ``04_audio/narration.provenance.json`` lets a validation scenario pin the
    exact draft that was spoken instead of globbing for the newest one (which
    may belong to a later rewrite).  A write failure is logged and never fails
    the pipeline: the subtitle is still a valid artifact, only its provenance
    is unknown.

    ``tts_meta`` (#630) adds which TTS engine produced the audio and how:
    ``engine`` / ``output_format`` / ``voice`` — non-empty values only.
    Credentials are never recorded: the caller passes no key/region and this
    writer copies none.
    """
    try:
        source = _narration_source_draft(gate_context)
        if source is None:
            log.warning(
                "pipeline.narration_provenance.skipped",
                reason="no draft path registered for the narration",
            )
            return
        absolute_path, relative_path = source
        payload = {
            "source_draft": relative_path,
            "source_sha256": hashlib.sha256(Path(absolute_path).read_bytes()).hexdigest(),
            "narration_chars": len(narration_text),
            "generated_at": datetime.now(UTC).isoformat(),
        }
        for key in ("engine", "output_format", "voice"):
            value = str((tts_meta or {}).get(key, "") or "").strip()
            if value:
                payload[key] = value
        target = os.path.join(audio_dir, "narration.provenance.json")
        os.makedirs(audio_dir, exist_ok=True)
        with open(target, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
        log.info(
            "pipeline.narration_provenance.written",
            path=target,
            source_draft=relative_path,
            narration_chars=len(narration_text),
        )
    except (OSError, TypeError, ValueError) as exc:
        log.warning("pipeline.narration_provenance.write_failed", error=str(exc))


def _produce_video_track(gate_context: GateContext | dict[str, Any]) -> None:
    """音频轨 → 图片 → 视频 → 产物清单，供 V 门真实校验。

    中文说明：写入是**分段原子**的，段的划分以"上下文键的消费者"为准——
    音频段（``audio_path``，消费者 V7 清单与视频段）在 TTS 落盘的瞬间登记；
    转写段（``transcription`` / ``whisper_text`` / ``subtitles_path`` /
    ``srt_text``，消费者 V2/V5）只在转写与 SRT 都完整时整体写入。转写失败
    **只降级 V2/V5**（如实报 ``skipped``），不回扔已产出的音频、不阻断视频段
    ——``_collect_video_assets`` 的最小输入是"图片 + 音频"，字幕是可选的
    （issue #343）。理由：``missing_input_result`` 的语义是"全部必需键都没
    产出才跳过"，只写一半会让门拿着残缺输入去失败；转写段完整才写，正是
    为了让 V2/V5 跳过而不是失败（V2 的跳过判据是 ``transcription`` 本身，
    见 ``gates/pre_send_whisper.py``）。

    刻意**不写**的键（仓库内无可信生产者，写了就是假数据）：``segments`` 与
    ``voice_id``（V4，TTS 引擎不回传 ``voice_params``）、``avg_brightness`` 等
    （V6，``opacity`` 无法从已合成帧反推）。这些门会如实报 ``skipped``（能力债
    集合 V4/V6，与 ``nightly_gap.py`` 的 ``VIDEO_GATES_CAPABILITY_DEBT`` 一致
    ——V1 不在其中：#387 起有真实生产者，#414 起口径统一；V0 亦不在其中：#470
    起由 ``lint_executor.run_lint`` 在 SRT 落盘后真实生产 ``lint_result``；V3
    自 #471 起由 ``keyword_extractor`` 在 topic 与源材料齐备时真实生产三件套，
    无源材料的 run 如实 skip）。``entries``（V1）自 #387 起由
    ``_produce_vision_entries`` 真实生产：按场景切点抽帧 + 面板短路裁决，
    无视觉模型的场次如实记 ``unjudged``。

    Args:
        gate_context: 门之间共享的上下文；就地写回产物路径与 V7 的产物清单。
    """
    text = _media_narration_text(gate_context)
    # V5 的字幕基准（#392）：TTS 实际念的旁白原文。``text`` 已由
    # ``_media_narration_text`` 选定（CW 正文或源材料）；缺失时 V5 如实
    # 退化为 ASR 基准。
    gate_context["narration_text"] = text
    project_dir = str(gate_context.get("project_dir", "") or "")
    if not text or not project_dir:
        _note_media_stage(gate_context, "no_content", mode=str(gate_context.get("mode", "")))
        log.info(
            "pipeline.media_stage.no_content",
            mode=str(gate_context.get("mode", "")),
            hint="No content or source material to narrate — V gates will report skipped",
        )
        return

    missing = [
        cli_command
        for modality, cli_command in _MEDIA_MODALITY_COMMANDS
        if not _media_modality_available(modality, gate_context.get("config"), cli_command)
    ]
    if len(missing) == len(_MEDIA_MODALITY_COMMANDS):
        _note_media_stage(gate_context, "tools_missing", missing=missing)
        log.info(
            "pipeline.media_stage.tools_missing",
            missing=missing,
            hint="Install edge-tts and whisper; V gates will report skipped",
        )
        return

    from automedia.pipelines.audio_pipeline import AudioPipeline

    audio = AudioPipeline(config=gate_context.get("config"))
    audio_dir = os.path.join(project_dir, AUDIO)

    # —— 场景时间轴（#351）：旁白按句号分段 → 逐段 TTS → ffprobe 定切点。
    # 增强=false 时走旧路径（整段 TTS、场景均分）。降级如实注记。
    hf_cfg = (((gate_context.get("config") or {}).get("engines") or {}).get("video") or {}).get(
        "hyperframes"
    ) or {}
    enhanced = bool(hf_cfg.get("enhanced", True))

    timeline: dict[str, Any] = {}
    if enhanced:
        from automedia.pipelines.video_timeline import build_scene_timeline

        timeline = build_scene_timeline(text, audio_pipeline=audio, audio_dir=audio_dir)
        timeline_mode = str(timeline.get("timeline_mode", "unavailable"))
        if timeline_mode == "unavailable":
            _note_media_stage(gate_context, "tts_failed", error=str(timeline.get("reason", "")))
            log.warning(
                "pipeline.media_stage.tts_failed",
                error=str(timeline.get("reason", "")),
                hint="No narration could be produced — V gates will report skipped",
            )
            return
        if timeline_mode != "narration_aligned":
            log.warning(
                "pipeline.timeline_degraded",
                mode=timeline_mode,
                reason=str(timeline.get("reason", "")),
                hint="Cut points are approximate; video still renders multi-scene",
            )
        else:
            log.info(
                "pipeline.timeline_built",
                scenes=len(timeline.get("scenes", [])),
                total_duration=timeline.get("total_duration"),
            )
        audio_path = str(timeline.get("narration_path") or "")
        gate_context["video_timeline_mode"] = timeline_mode
        gate_context["video_timeline_scenes"] = [
            {k: sc[k] for k in ("id", "index", "start", "duration", "text")}
            for sc in timeline.get("scenes", [])
        ]
    else:
        try:
            audio_path = audio.generate_tts(
                text, output_path=os.path.join(audio_dir, "narration.mp3")
            )
        except Exception as exc:
            _note_media_stage(gate_context, "tts_failed", error=str(exc))
            log.warning(
                "pipeline.media_stage.tts_failed",
                error=str(exc),
                hint=(
                    "TTS failed — no audio to register and no video to build; "
                    "V gates will report skipped"
                ),
            )
            return

    # 音频段：TTS 落盘即登记——下游转写失败不再连坐音频（issue #343）。
    gate_context["audio_path"] = audio_path

    # V4 的诚实生产者（#472）：TTS 实际使用的 voice 参数 + 品牌资产期望值。
    # edge-tts 引擎不回传参数，适配层按"调用参数即实际参数"登记（见
    # AudioPipeline.last_voice_params 的风险注记）；期望值与品牌资产同源：
    # brand 档案 languages.<lang>.tts_voice → zh 默认（与
    # language_config.resolve_language_config 同一条回退链，不许硬编码）。
    # speed/pitch 全链路未配置 → speaking_rate=0.0，V4 语速判据如实 skip。
    # 无 TTS 产物时什么都不写——V4 保持诚实 skip，绝不默认 pass。
    voice_params = dict(getattr(audio, "last_voice_params", None) or {})
    if voice_params.get("voice_id"):
        gate_context["voice_id"] = str(voice_params["voice_id"])
        gate_context["speaking_rate"] = float(voice_params.get("rate") or 0.0)
        _v4_scenes = list(gate_context.get("video_timeline_scenes") or [])
        gate_context["segments"] = [
            {"id": sc.get("id"), "voice_params": dict(voice_params)} for sc in _v4_scenes
        ]
        gate_context["expected_voice_id"] = _expected_voice_from_brand(
            gate_context.get("brand_profile")
        )

    # 转写段：失败只降级 V2/V5（如实跳过），不外抛、不丢音频、不阻断视频。
    # 字幕段（#376）：SRT 文本必须来自**脚本原文**，Whisper 只做校验。
    # 此前直接把 tiny Whisper 的转写当 SRT，中文错字 + 繁体（"新浩新浩 导映
    # 短视频脚本…"）会原样烧进成片。时间轴优先用逐场实测切点，其次按字符数
    # 在音频总时长上等比分配。
    from automedia.pipelines.video_timeline import probe_audio_duration

    script_srt = os.path.join(audio_dir, "narration.srt")
    srt_path = ""
    try:
        scene_timeline = list(gate_context.get("video_timeline_scenes") or [])
        if scene_timeline:
            srt_path = audio.generate_srt_from_scenes(scene_timeline, script_srt)
        else:
            measured = probe_audio_duration(audio_path) or 0.0
            srt_path = audio.generate_srt_from_script(text, measured, script_srt)
    except Exception as exc:
        _note_media_stage(gate_context, "srt_from_script_failed", error=str(exc)[:200])
        log.warning("pipeline.media_stage.srt_from_script_failed", error=str(exc))

    # 转写段：只作校验信号（V2/V5）。失败不连坐音频与字幕（issue #343）。
    transcription: dict[str, Any] = {}
    try:
        transcription = audio.transcribe_audio(audio_path)
    except Exception as exc:
        _note_media_stage(gate_context, "transcription_failed", error=str(exc))
        log.warning(
            "pipeline.media_stage.transcription_failed",
            error=str(exc),
            hint="audio kept — V2/V5 will report skipped",
        )

    # 兜底：脚本不可用（无正文 / 无时长）时才退回转写文本，并如实记账。
    if not srt_path and transcription:
        try:
            srt_path = audio.generate_srt(transcription, script_srt)
            _note_media_stage(gate_context, "srt_from_transcript", reason="script text unavailable")
            log.warning(
                "pipeline.media_stage.srt_from_transcript",
                hint="script text unavailable — subtitles fall back to the ASR transcript",
            )
        except Exception as exc:
            _note_media_stage(gate_context, "srt_write_failed", error=str(exc)[:200])
            log.warning("pipeline.media_stage.srt_write_failed", error=str(exc))

    # #599: pin the draft the narration actually read next to the audio. The
    # subtitle scenario compares against this precise file rather than the
    # newest ``01_content/drafts/*_draft.md`` (which a later rewrite can change).
    # #630: also record which TTS engine/output format/voice produced the
    # audio — never the credentials.
    _write_narration_provenance(
        gate_context,
        audio_dir=audio_dir,
        narration_text=text,
        tts_meta={
            "engine": str(getattr(audio, "last_engine_name", "") or ""),
            "output_format": str(getattr(audio, "last_output_format", "") or ""),
            "voice": str(voice_params.get("voice_id") or ""),
        },
    )

    transcript_text = str(transcription.get("text", "") or "").strip()
    srt_text = ""
    if srt_path and os.path.isfile(srt_path):
        with open(srt_path, encoding="utf-8") as fh:
            srt_text = fh.read().strip()
        # #495: the issue requires the SRT under ``04_subtitle/`` as well, while
        # ``04_audio/narration.srt`` stays the authoritative artifact pinned by
        # scenarios/production/produce-subtitle.yaml. A failed mirror must not
        # cost us the audio-side SRT — record it instead of raising.
        try:
            subtitle_dir = os.path.join(project_dir, SUBTITLE)
            os.makedirs(subtitle_dir, exist_ok=True)
            subtitle_copy = os.path.join(subtitle_dir, os.path.basename(srt_path))
            shutil.copyfile(srt_path, subtitle_copy)
            log.info(
                "pipeline.subtitle_copied",
                source=srt_path,
                destination=subtitle_copy,
                authoritative=srt_path,
            )
        except OSError as exc:
            _note_media_stage(gate_context, "subtitle_copy_failed", error=str(exc)[:200])
            log.warning("pipeline.media_stage.subtitle_copy_failed", error=str(exc))

    complete_audio = bool(transcript_text) and bool(srt_text)
    if complete_audio:
        # 转写段（原子）：V2（transcription + audio_path）与 V5（whisper_text
        # + srt_text）的全部输入一次性写齐。
        gate_context["transcription"] = transcript_text
        gate_context["whisper_text"] = transcript_text
        gate_context["subtitles_path"] = srt_path
        gate_context["srt_text"] = srt_text
        log.info(
            "pipeline.media_stage.audio_track_produced",
            audio_path=audio_path,
            srt_path=srt_path,
        )
    else:
        _note_media_stage(
            gate_context,
            "incomplete_audio_track",
            transcription_len=len(transcript_text),
            srt_len=len(srt_text),
        )
        log.warning(
            "pipeline.media_stage.incomplete_audio_track",
            transcription_len=len(transcript_text),
            srt_len=len(srt_text),
            hint="audio registered — V2/V5 will report skipped; video continues without subtitles",
        )

    # V0 的诚实生产者（#470）：SRT/脚本客观 lint。SRT 两种来源——转写段
    # 原子写入的 ``srt_text``，或转写失败时盘上的脚本派生 narration.srt
    # （lint 只需要 SRT 本身，不需要 whisper 转写；V2/V5 的 skip 语义不受
    # 影响）。无 SRT 可 lint 时保持不写，V0 如实 skip——不造假。
    from automedia.pipelines.lint_executor import run_lint

    lint_srt = str(gate_context.get("srt_text") or "")
    if not lint_srt and srt_path and os.path.isfile(srt_path):
        try:
            with open(srt_path, encoding="utf-8") as fh:
                lint_srt = fh.read()
        except OSError:
            lint_srt = ""
    if lint_srt.strip():
        lint_result = run_lint({**gate_context, "srt_text": lint_srt})
        if lint_result is not None:
            gate_context["lint_result"] = lint_result

    # V3 的诚实生产者（#471）：离线关键词提取。V3 的三条判据（覆盖率/对齐/
    # 幻觉）只有在内容确有"源"可对时才有意义——本流水线的源 = topic +
    # source_content（--source 提供）。没有源材料时**不写** V3 输入，V3 如实
    # skip 并写明缺什么（与 #470 的 lint 同一口径）；绝不为让门跑起来而硬造
    # 源文本。
    from automedia.pipelines.keyword_extractor import (
        extract_content_keywords,
        extract_source_keywords,
    )

    _v3_topic = str(gate_context.get("topic") or "")
    _v3_source = str(gate_context.get("source_content") or "").strip()
    if _v3_topic and _v3_source:
        gate_context["source_texts"] = [_v3_topic, _v3_source]
        gate_context["source_keywords"] = extract_source_keywords(f"{_v3_topic}\n{_v3_source}")
        gate_context["content_keywords"] = extract_content_keywords(text)

    # 图片：视频引擎的最小输入之一（引擎不可用时该方法自身返回 ""）。
    from automedia.pipelines.image_pipeline import BODY_IMAGE_SIZE, ImagePipeline

    image_pipeline = ImagePipeline(config=gate_context.get("config"))
    frame = image_pipeline.generate_fallback_frame(str(gate_context.get("topic", "")), project_dir)
    if frame:
        gate_context["fallback_frame"] = frame

    # 每场素材（#351 / #377）：优先复用正文图（轮播）；不足的场**逐场**出图，
    # 出图失败才降级为本地文字面板。此前是把同一张 fallback 帧复制 N 份，
    # 等于全片只有一张与选题无关的图（#377）。
    timeline_scenes: list[dict[str, Any]] = list(gate_context.get("video_timeline_scenes") or [])
    scene_media: list[str] = []
    if timeline_scenes:
        from automedia.core.media_spec import get_video_media_spec

        scene_spec = get_video_media_spec(gate_context)
        scene_w = scene_spec.width or BODY_IMAGE_SIZE[0]
        scene_h = scene_spec.height or BODY_IMAGE_SIZE[1]
        scene_dir = os.path.join(project_dir, IMAGES, "scenes")
        os.makedirs(scene_dir, exist_ok=True)
        # 只复用正文图（轮播），封面**不参与**场景素材播种（#677）：封面是
        # 标题卡（大字压在虚化背景上），放进第一场并不能说明开场旁白，V1 会
        # 如实判 unrelated 并把流水线降级为 partial。封面本身仍照常生成，
        # 发布阶段继续用它。
        existing_media = [
            p
            for p in list(gate_context.get("carousel_images", []) or [])
            if p and os.path.isfile(p)
        ]
        topic = str(gate_context.get("topic", "") or "")
        brand = str(gate_context.get("brand", "") or "")
        panels = 0
        generated = 0
        reused = 0
        scene_media_kinds: list[str] = []
        for i, scene in enumerate(timeline_scenes):
            src = existing_media[i] if i < len(existing_media) else ""
            kind = "reused" if src else ""
            if src:
                reused += 1
            if not src:
                scene_text = str(scene.get("text", "") or "")
                dest = os.path.join(scene_dir, f"scene-{i + 1:02d}.png")
                try:
                    src = image_pipeline.generate_scene_image(
                        scene_text,
                        scene_w,
                        scene_h,
                        dest,
                        topic=topic,
                        brand=brand,
                        index=i,
                    )
                    kind = "generated"
                    generated += 1
                except Exception as exc:
                    _note_media_stage(
                        gate_context,
                        "scene_image_failed",
                        scene=i + 1,
                        error=str(exc)[:200],
                    )
                    log.warning(
                        "pipeline.scene_image_failed",
                        scene=i + 1,
                        error=str(exc)[:200],
                    )
                    src = image_pipeline.render_text_panel(
                        scene_text,
                        scene_w,
                        scene_h,
                        dest,
                        heading=topic,
                        index=i + 1,
                    )
                    kind = "panel"
                    if src:
                        panels += 1
                    else:
                        # No CJK font on this host: the panel cannot be drawn
                        # honestly, so the scene loses its image — record it
                        # instead of shipping a blank frame silently.
                        _note_media_stage(
                            gate_context,
                            "text_panel_unavailable",
                            scene=i + 1,
                            reason="no CJK font found for the deterministic panel",
                        )
            if src:
                # 来源记账（#387）：V1 的面板短路判定依赖它——"panel" 表示画面
                # 与文案同源（构造保证相关），生成图/复用图需要视觉模型才能判。
                scene_media_kinds.append(kind)
                scene_media.append(src)
        if scene_media:
            gate_context["scene_media"] = scene_media
            gate_context["scene_media_kinds"] = scene_media_kinds
            # 素材来源记账（#377）：文字面板的画面一定与文案同源；生成图则
            # 无法在不调视觉模型的情况下自证与选题相关——把来源写进
            # gate-report，读报告的人就知道这一片画面是"生成"还是"面板"。
            _note_media_stage(
                gate_context,
                "scene_media",
                count=len(scene_media),
                generated=generated,
                panels=panels,
                reused=reused,
            )
            log.info(
                "pipeline.scene_media_ready",
                count=len(scene_media),
                generated=generated,
                panels=panels,
                reused=reused,
            )

    produced: list[str] = [audio_path]
    if complete_audio:
        produced.append(srt_path)

    # 视频段：需要图片 + 音频（``_collect_video_assets`` 的判据），且引擎可用。
    assets = _collect_video_assets(gate_context)
    if not assets:
        # 显式报告（#351）：连最小输入（图片+音频）都不满足时，说明视频引擎
        # 实际未被启用——如实登记，而不是让 V 门静默 skip。
        _note_media_stage(
            gate_context,
            "video_engine_unavailable",
            reason="no video assets collected (images + audio required)",
        )
    if assets:
        from automedia.engines.errors import EngineExecutionError, EngineNotFoundError
        from automedia.engines.video_chain import render_video_with_fallback

        try:
            render_result = render_video_with_fallback(
                assets,
                os.path.join(project_dir, VIDEO, "output.mp4"),
                gate_context.get("config"),
            )
            video_path = render_result.output_path
            gate_context["video_path"] = video_path
            produced.append(video_path)
            log.info("pipeline.video_produced", path=video_path)
            # 回退留痕（#576）：换过引擎就必须写明最终产出者与前一引擎的
            # 失败原因，不允许静默降级成"看起来成功的 mp4"。
            if render_result.used_fallback:
                gate_context["video_engine_used"] = render_result.engine_used
                gate_context["video_fallback_reason"] = render_result.fallback_reason
                gate_context["video_fallback_chain"] = render_result.fallback_chain
                _note_media_stage(
                    gate_context,
                    "video_engine_fallback",
                    engine_used=render_result.engine_used,
                    fallback_reason=render_result.fallback_reason[:300],
                    fallback_chain=render_result.fallback_chain,
                )
                log.warning(
                    "pipeline.video_engine_fallback",
                    engine_used=render_result.engine_used,
                    fallback_reason=render_result.fallback_reason[:300],
                    fallback_chain=render_result.fallback_chain,
                )
            # 逐场视觉 entries（#387）：从成片抽帧 + 面板短路裁决；失败只降级
            # （V1 保持 skip 并记账），不外抛、不丢已产出的视频。
            _produce_vision_entries(gate_context)
            # Degraded render must be visible, not just logged (#383): a
            # slideshow is a still frame plus audio, and calling it "video
            # produced" let a demo ship an mp4 nobody had really rendered.
            meta: dict[str, object] = {}
            if render_result.degraded:
                reason = render_result.degraded_reason
                gate_context["video_degraded"] = "slideshow"
                gate_context["video_degraded_reason"] = reason
                _note_media_stage(
                    gate_context,
                    "video_render_degraded",
                    renderer="slideshow",
                    reason=reason,
                )
                meta.update(
                    {
                        "degraded": True,
                        "renderer": "slideshow",
                        "reason": reason,
                    }
                )
                log.warning(
                    "pipeline.video_degraded",
                    renderer="slideshow",
                    reason=reason,
                    path=video_path,
                )
            # 产物元数据（#414/#576）：降级成片或发生过引擎回退时，在成片
            # 旁落一份标记，让这个 mp4 无法冒充"一次真渲染"。
            if render_result.used_fallback:
                meta.update(
                    {
                        "engine_used": render_result.engine_used,
                        "fallback_reason": render_result.fallback_reason,
                        "fallback_chain": render_result.fallback_chain,
                    }
                )
            if meta:
                try:
                    meta["output"] = os.path.basename(video_path)
                    meta_path = os.path.join(project_dir, VIDEO, "render-meta.json")
                    with open(meta_path, "w", encoding="utf-8") as fh:
                        json.dump(meta, fh, ensure_ascii=False, indent=2)
                    produced.append(meta_path)
                except OSError as meta_exc:
                    log.warning("pipeline.video_degraded_meta_failed", error=str(meta_exc))
        except (EngineExecutionError, EngineNotFoundError) as exc:
            # 显式报告（#351）：引擎不可用/渲染失败必须进 gate-report，
            # 禁止静默退化成整排 skipped 的 V 门。
            _note_media_stage(gate_context, "video_render_failed", error=str(exc)[:300])
            log.warning("pipeline.video_production_failed", error=str(exc))
        except Exception as exc:
            _note_media_stage(gate_context, "video_render_failed", error=str(exc)[:300])
            log.warning("pipeline.video_production_unexpected_error", error=str(exc))

    # 产物段：V7 的输入——登记清单、尺寸和生成时的 expected md5；
    # actual 由 V7 校验时从磁盘重新计算，不能用同一次计算自证。
    required_files = [path for path in produced if path and os.path.isfile(path)]
    gate_context["required_files"] = required_files
    gate_context["file_sizes"] = {path: os.path.getsize(path) for path in required_files}
    gate_context["md5_records"] = _expected_md5_records(required_files)
    log.info("pipeline.media_stage.artifacts_recorded", count=len(required_files))


def _produce_vision_entries(gate_context: GateContext | dict[str, Any]) -> None:
    """逐场视觉 entries（#387）：抽帧 + 裁决，写进 gate_context 供 V1 真判。

    中文说明：只在成片与场景时间轴齐备时尝试。任何失败都只降级——登记
    ``vision_entries_failed`` 注记、不写 ``entries``（V1 保持如实 skip），
    不外抛、不影响已产出的视频。
    """
    video_path = str(gate_context.get("video_path", "") or "")
    scenes = list(gate_context.get("video_timeline_scenes") or [])
    if not video_path or not scenes:
        return
    try:
        from automedia.pipelines.vision_entries import build_vision_entries

        entries, stats = build_vision_entries(
            video_path,
            scenes,
            list(gate_context.get("scene_media") or []),
            list(gate_context.get("scene_media_kinds") or []),
            os.path.join(str(gate_context.get("project_dir", "") or ""), VIDEO, "frames"),
        )
        gate_context["entries"] = entries
        _note_media_stage(gate_context, "vision_entries", **stats)
        log.info("pipeline.vision_entries_ready", scenes=len(entries), **stats)
    except Exception as exc:
        _note_media_stage(gate_context, "vision_entries_failed", error=str(exc)[:200])
        log.warning("pipeline.vision_entries_failed", error=str(exc))


def _produce_media_assets(gate_context: GateContext | dict[str, Any]) -> None:
    """产出 V 门要校验的媒体产物（幂等）。

    中文说明：V0–V7 校验的是**媒体产物**（音频、转写、SRT、视频）。此前这些
    产物只在所有门跑完之后才由 ``_finalize_pipeline`` 产出，V 门因此永远看不到
    它们——这是健康度报告 P0-1 的根因之一。本函数经 ``GateEngine`` 的
    ``media_stage`` 回调挂在"第一个 V 门之前"执行，并在 ``_finalize_pipeline``
    里再幂等兜底一次（覆盖"无 V 门的模式"与"门提前 stop 返回"两条路径）。

    幂等由 ``_media_stage_done`` 保证（``finally`` 里置位，即使中途失败也不会
    重复尝试）。

    Args:
        gate_context: 门之间共享的上下文（读 ``mode`` 等内容，写回产物）。
    """
    if gate_context.get("_media_stage_done"):
        return
    try:
        mode = str(gate_context.get("mode", "") or "")
        if mode == "image-carousel":
            _produce_carousel_images(gate_context)
        elif mode == "text_with_cover":
            _produce_cover_image(gate_context)
        elif mode == "short-video":
            # #495: short-video owes a cover too. The cover no longer seeds
            # scene media (#677) — it is still required by the publish stage.
            _produce_cover_image(gate_context)
        if mode == "auto" or mode in _VIDEO_PRODUCING_MODES:
            _produce_video_track(gate_context)
    except Exception as exc:
        _note_media_stage(gate_context, "media_stage_failed", error=str(exc))
        log.warning("pipeline.media_stage_failed", error=str(exc))
    finally:
        gate_context["_media_stage_done"] = True
