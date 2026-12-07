"""Shared L1 publish-log wiring for every publish path.

Resolves a publish target set, builds one ``publish_log`` entry per target from
real project data, validates each entry with :class:`L1PublishLogSchema`, and
writes the entries to ``06_publish/publish_log.json`` — all BEFORE any
``PublishEngine.publish_all`` call.  Keeping this in one place means the MCP
``publish_content`` flow, ``distribute_to_platforms``, and the cron runner
cannot drift apart.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from structlog import get_logger

from automedia.core.layout import DRAFTS, IMAGES, PUBLISH, SUBTITLE, VIDEO
from automedia.gates.publish_log_schema import (
    PUBLISH_PLATFORM_SET,
    PUBLISH_PLATFORMS,
    L1PublishLogSchema,
)

log = get_logger(__name__)

PUBLISH_LOG_RELPATH = (PUBLISH, "publish_log.json")

_MEDIA_DIRS = (IMAGES, VIDEO, SUBTITLE)


class PublishLogGateError(RuntimeError):
    """Raised when L1 blocks a publish (empty target set or schema failure)."""


def resolve_target_platforms(declared: Iterable[str] | None) -> list[str]:
    """Intersect *declared* with the 19-platform constant.

    ``declared is None`` means "no declaration" and falls back to the full
    constant (the plan's brand-empty rule).  An explicit — possibly empty —
    iterable is intersected as-is, so callers that resolved their own targets
    (e.g. ``AdapterRegistry.list()``) do not silently gain the full set.
    """
    if declared is None:
        return list(PUBLISH_PLATFORMS)
    return [name for name in declared if name in PUBLISH_PLATFORM_SET]


def brand_declared_platforms(brand_name: str) -> list[str] | None:
    """Return *brand_name*'s declared platforms, or ``None`` when undeclared."""
    if not brand_name:
        return None
    from automedia.manifests.brand_profile_schema import load_brand_profiles

    profile = load_brand_profiles().get(brand_name)
    if profile is None or not profile.platforms:
        return None
    return list(profile.platforms)


def build_publish_log_entries(
    artifact_dir: str,
    topic: str,
    platforms: Sequence[str],
) -> list[dict[str, Any]]:
    """Build one entry per platform from the project's topic + draft + media."""
    root = Path(artifact_dir)
    content = _read_primary_draft(root)
    media_paths = _collect_media_paths(root)
    created_at = datetime.now(UTC).isoformat()
    return [
        {
            "topic": topic,
            "content": content,
            "media_paths": list(media_paths),
            "platform": platform,
            "created_at": created_at,
        }
        for platform in platforms
    ]


def prepare_publish_log(
    artifact_dir: str,
    topic: str,
    declared_platforms: Iterable[str] | None,
    details: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Resolve targets, build + validate entries, write ``06_publish/publish_log.json``.

    Validation source (issue #764): when ``06_publish/publish_log.json`` already
    exists it is read back and treated as **external input** — every entry in
    the on-disk log is validated, so L1 checks something the gate did not itself
    construct.  When the file is absent, the freshly built entries are validated
    as before (a construction-time self-check).

    Raises :class:`PublishLogGateError` when the target-set intersection is
    empty (nothing publishable) or when any entry fails L1 while the gate's
    declared ``failure_mode`` is ``"stop"``.  Returns the written entries so
    callers can record the exact target set they gated on.

    Parameters
    ----------
    details:
        Optional out-dict.  When supplied it is populated with ``source``
        (``"file"`` or ``"self-constructed"``), ``passed``, ``entry_count``,
        and a ``failures`` list naming each offending entry index and field
        error.  Callers that only care about the entries can omit it.
    """
    targets = resolve_target_platforms(declared_platforms)
    if not targets:
        raise PublishLogGateError(
            "no publishable target: declared platforms do not intersect the publish-platform set"
        )

    entries = build_publish_log_entries(artifact_dir, topic, targets)

    gate = L1PublishLogSchema()
    out: dict[str, Any] = details if details is not None else {}

    log_path = Path(artifact_dir).joinpath(*PUBLISH_LOG_RELPATH)
    if log_path.exists():
        try:
            external = _read_publish_log_file(log_path)
        except PublishLogGateError as exc:
            out.update(
                source="file",
                passed=False,
                entry_count=0,
                failures=[{"index": None, "errors": [str(exc)]}],
                error=str(exc),
            )
            raise
        _validate_entries(external, gate, out, source="file")
    else:
        log.info(
            "publish_log.file_missing.self_check",
            artifact_dir=str(artifact_dir),
            note="未找到落盘日志，本次为构造期自检（#764）",
        )
        _validate_entries(entries, gate, out, source="self-constructed")

    _write_publish_log(artifact_dir, entries)
    return entries


def _read_publish_log_file(log_path: Path) -> list[Any]:
    """Read the on-disk publish log as a list of raw entries.

    Accepts a top-level JSON list or ``{"entries": [...]}``.  Anything else —
    invalid JSON, a bare object without ``entries``, or ``entries`` that is not
    a list — raises :class:`PublishLogGateError`.  A malformed log is never
    silently treated as empty.
    """
    try:
        raw = log_path.read_text(encoding="utf-8")
    except OSError as exc:
        raise PublishLogGateError(f"cannot read publish_log.json: {exc}") from exc

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise PublishLogGateError(f"publish_log.json is not valid JSON: {exc}") from exc

    if isinstance(data, list):
        return data
    if isinstance(data, dict) and isinstance(data.get("entries"), list):
        return data["entries"]
    raise PublishLogGateError(
        "publish_log.json must be a JSON list or an object with an 'entries' list"
    )


def _validate_entries(
    raw_entries: Sequence[Any],
    gate: L1PublishLogSchema,
    details: dict[str, Any],
    *,
    source: str,
) -> None:
    """Validate each *raw_entries* item, recording failures into *details*.

    Raises :class:`PublishLogGateError` (stop mode) naming the entry index and
    the failing field checks.
    """
    failures: list[dict[str, Any]] = []
    for index, entry in enumerate(raw_entries):
        if not isinstance(entry, dict):
            failures.append(
                {"index": index, "errors": ["entry is not a JSON object"]},
            )
            continue
        result = gate.execute({"publish_log": entry})
        if result.get("passed", False):
            continue
        errors = [
            f"{check.get('name', '?')}: {check.get('detail', '')}"
            for check in result.get("checks", [])
            if not check.get("passed", False)
        ]
        failures.append(
            {
                "index": index,
                "platform": entry.get("platform"),
                "errors": errors,
            }
        )

    details["source"] = source
    details["entry_count"] = len(raw_entries)
    details["failures"] = failures
    details["passed"] = not failures

    if failures and gate.failure_mode == "stop":
        raise PublishLogGateError(_format_failure_message(source, failures))


def _format_failure_message(source: str, failures: Sequence[dict[str, Any]]) -> str:
    """Render a stop-mode failure naming each bad entry and its field errors."""
    parts: list[str] = []
    for failure in failures:
        index = failure.get("index")
        platform = failure.get("platform")
        label = f"entry[{index}]"
        if platform is not None:
            label += f" platform={platform!r}"
        parts.append(f"{label}: {'; '.join(failure.get('errors', []))}")
    return f"L1 publish_log validation failed (source={source}): " + " | ".join(parts)


def _read_primary_draft(root: Path) -> str:
    drafts_dir = root / DRAFTS
    if not drafts_dir.is_dir():
        return ""
    md_files = sorted(drafts_dir.glob("*.md"))
    if not md_files:
        return ""
    return md_files[0].read_text(encoding="utf-8")


def _collect_media_paths(root: Path) -> list[str]:
    paths: list[str] = []
    for subdir in _MEDIA_DIRS:
        base = root / subdir
        if not base.is_dir():
            continue
        paths.extend(str(p) for p in sorted(base.rglob("*")) if p.is_file())
    return paths


def _write_publish_log(artifact_dir: str, entries: Sequence[dict[str, Any]]) -> Path:
    target = Path(artifact_dir).joinpath(*PUBLISH_LOG_RELPATH)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")
    return target
