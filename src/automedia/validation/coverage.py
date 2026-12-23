"""Coverage audit for the agent-tester validation layer (guide §5.1, plan W3-T7/C4).

Two halves, one output:

* The STATIC half (declarative, deterministic) computes the declared/used/
  covered/missing/phantom/boundary-only sets over the committed scenario
  library as before — regex/parse over committed source and scenario files,
  never a runtime probe (guide §5.1 determinism requirement).
* The EVIDENCE half (gap T-01) defines coverage as **declared surface ∩
  surfaces actually reached by a ``passed`` step in the newest persisted
  suite run**.  It emits ``covered`` / ``unproven`` / ``missing`` per surface
  and refuses to count a mock-confidence run, an ``unconfigured`` scenario,
  an ``error_boundary`` probe, or a meta scenario as proof.  A surface can be
  excluded from ``unproven`` and ``missing`` only while a versioned
  ``boundary_only`` allowlist (owner + reason + expiry) covers it; it stays
  visible under ``allowlisted`` and returns to ``missing`` once the entry
  expires.  The CLI
  ``automedia validate coverage`` consumes this half and exits 1 while any
  non-allowlisted surface — including S3/L0 (all gates/modes) — is
  ``unproven``.

The static half is preserved verbatim for the matrix and MCP audit surfaces;
the evidence half is additive and only reads a run record when ``runs_root``
is supplied.

* ``declared`` — the surface as shipped.  MCP tools come from a regex over
  ``src/automedia/mcp/server.py`` (``mcp.tool(...)(fn)`` — the only
  registration form; there are NO ``Tool(name=...)`` declarations in the
  file; 59 registrations at lines 377-922 today).  CLI commands come from
  ``src/automedia/cli/app.py`` ``register_sub_app``/``register_fn``
  registrations (17 pre-existing; the W4 ``validate`` command is counted
  automatically because the audit reads the live file).  Gates and modes
  (issue #78) come from a RECURSIVE STATIC SCAN, never the runtime registry:
  modes are the ``_MODE_MAP`` keys in ``src/automedia/pipelines/runner.py``,
  and gates are the union of that map's ``_<MODE>_GATE_NAMES`` lists with
  every ``_gate_name`` class attribute found under
  ``src/automedia/gates/**/*.py`` (recursive — ``distribution/`` D1-D7 and
  ``sub_pipelines/`` P1-P4 included).  The scan is import-free and yields the
  stable 25 gates / 9 modes even when a mode preset no longer references a
  gate (e.g. G4/G5/L1-L4 stay registered but out of every preset).
* ``scenario_used`` — every tool-kind ``tool:`` name and every cli-kind
  ``command:`` subcommand declared by the loaded scenarios (including
  recovery and cleanup steps: they are declared adapter calls too).  A
  cli-kind command counts only when its first token is ``automedia`` and it
  names a subcommand (the next non-flag token, so ``automedia --json doctor``
  → ``doctor``); non-automedia commands (``python3``, ``rm``, ``ls``,
  ``find``, ``mkdir``, ...) are setup, not surface, and are ignored.  For
  the pipeline surfaces, the scenarios' declarative ``proves_gates``/
  ``proves_modes`` headers name what they prove (a gate or mode is "used"
  when any non-boundary scenario proves it; boundary-only proves are the
  third class below).
* derived sets — ``covered`` = declared ∩ used, ``missing`` = declared −
  covered − unreachable, ``phantom`` = used − declared.  ``unreachable``
  (issue #99) = declared − preset-reachable (the union of ``_MODE_MAP``) −
  command-path-reachable (``COMMAND_PATH_REACHABLE_GATES``); it is ∅ since
  #609 wired G4/G5 onto the wechat publish path, reported via
  ``unreachable_gates`` and never a permanent missing failure.

Two policy classes shape the output (both pinned in the plan):

* BOUNDARY-ONLY (third class, review fix C1).  Scenarios with scenario-level
  ``error_boundary: true`` probe the dispatcher, not the surface (guide
  §5.1: "never silently counted as coverage"), so their tool/command targets
  are classified ``boundary_only_*``: listed loudly, excluded from
  ``covered_*`` AND from ``missing_*``.  A target is boundary-ONLY only while
  no non-boundary scenario also reaches it: a positive-path scenario (T-05)
  retires the classification and the allowlist entry.  ``missing = ∅`` in the
  committed output means "∅ excluding boundary-only (listed)" — the output
  carries a ``director_waiver_note``.  Step-level ``error_boundary`` (inside a
  non-boundary scenario) does NOT reclassify: the audit reads the scenario
  level only.
* PHANTOM POLICY (documented decision): phantom detection is PURE — used
  minus declared, no allowlist.  The committed meta scenarios
  (``list-validation-scenarios.yaml`` → tool ``list_validation_scenarios``;
  ``cli/validate-list-meta.yaml`` → command ``validate``) reference the W4
  validation surface before it ships, so they appear as expected-phantom
  until W4-T1/W4-T2 land; ``phantom_note`` states this.  When W4 registers
  the tools, the same run flips them to covered and phantom → ∅ — the meta
  scenarios ARE the registration mechanism (guide §3.1).  A
  ``KNOWN_FUTURE_SURFACE`` allowlist was deliberately NOT adopted: it would
  silently absorb permanent drift if W4 never landed, and phantom is a smell
  that must stay visible.

Static wrinkle: ``server.py`` imports ``analyze_content`` under the alias
``effects_analyze_content`` (line 46) and registers the imported name;
FastMCP keys ``fn.__name__``, so the callable surface is ``analyze_content``.
The declared set therefore resolves import aliases statically (the analogue
of ``fn.__name__``) and honors explicit ``name=`` kwargs when present.
Historically the four deprecated tool aliases (pool_add_topic, batch_run,
engine_health, mcp_help) relied on that ``name=`` support; they were retired
in #424 and the deprecated bucket now exists for future deprecations only.

The scenarios are loaded through ``automedia.validation.loader``, so a
scenario file that fails to load fails the audit loudly (schema conformance
is a precondition of coverage).  Run it directly::

    python -m automedia.validation.coverage   # prints deterministic JSON

The committed output lives at ``scenarios/baseline/coverage-audit.json``
(the tracked home for versioned audit artifacts, alongside the W2-T4
pre-flight baseline).
"""

from __future__ import annotations

import ast
import json
import re
import shlex
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any, cast

import yaml

from automedia.validation.gate_inputs import (
    audit_input_reachability,
    input_reachability_note,
)
from automedia.validation.loader import LoadError, default_scenarios_dir, load_scenarios
from automedia.validation.persist import latest_run
from automedia.validation.schema import USER_LEVELS, Scenario, Step

_MCP_TOOL_RE = re.compile(r"mcp\.tool\((.*?)\)\((\w+)\)", re.DOTALL)
_NAME_KW_RE = re.compile(r'name\s*=\s*["\'](\w+)["\']')
_FROM_IMPORT_RE = re.compile(
    r"^\s*from\s+[\w.]+\s+import\s+(?:\(([^)]*)\)|([^\n#]+))", re.MULTILINE
)
_CLI_REG_RE = re.compile(r'register_(?:sub_app|fn)\(\s*["\']([^"\']+)["\']')
_GATE_NAME_ASSIGN_RE = re.compile(r'^\s*_gate_name\s*=\s*"([^"]+)"', re.MULTILINE)

ALLOWLIST_FILENAME = "boundary_only_allowlist.yml"
"""Versioned boundary-only allowlist read by the evidence half (gap T-01).

Deliberately ``.yml``, not ``.yaml``: the scenario loader globs ``*.yaml``
recursively across the scenarios directory, so a ``.yaml`` allowlist would be
rejected as a malformed scenario.
"""

SURFACES: tuple[str, ...] = ("mcp", "cli", "gates", "modes")
"""The four declared surfaces the evidence half reports on."""

COMMAND_PATH_REACHABLE_GATES: frozenset[str] = frozenset(
    {
        # D1-D7 are standalone distribution gates dispatched by
        # ``automedia distribute`` (cli/commands/distribute.py:530; the
        # platform→gate mapping is distribute.py:37-45).
        "D1",
        "D2",
        "D3",
        "D4",
        "D5",
        "D6",
        "D7",
        # L1 (publish log schema) is executed inside ``prepare_publish_log``
        # (gates/publish_log_wiring.py:101), reached by the publish flow:
        # cron/runner.py:139-142, mcp/tools/publishing.py:111, and
        # adapters/distribution.py:183.
        "L1",
        # L2 (archive validation) runs in ``run_l2_archive_gate``
        # (cli/commands/archive.py:47-53), invoked by ``automedia archive``
        # (archive.py:113) and MCP ``archive_project`` (mcp/tools/projects.py:175).
        "L2",
        # L3 (platform integrity) runs in ``run_l3_distribution_gate``
        # (cli/commands/distribute.py:160-168), invoked by ``automedia
        # distribute`` (distribute.py:530).
        "L3",
        # L4 (translation quality) runs on the localize path
        # (cli/commands/omni.py:213; advisory MCP localize at
        # mcp/tools/omni.py:258).
        "L4",
        # G4 (wechat checklist) and G5 (HTML hard) run in
        # ``prepare_wechat_publish_gates`` (gates/publish_gate_wiring.py),
        # invoked by the wechat publish path AFTER prepare_publish_log and
        # BEFORE any platform API call — the MCP ``publish_content`` tool
        # (mcp/tools/publishing.py), ``distribute_to_platforms``
        # (adapters/distribution.py), and both cron publish helpers
        # (cron/runner.py) (issue #609 wiring).
        "G4",
        "G5",
    }
)
"""Gates a shipped standalone command executes, outside every pipeline preset.

WHY this constant exists (do not delete as redundant): ``declared_gates`` is a
recursive static scan, so a registered gate that no preset AND no command can
reach would otherwise be a permanent ``missing`` hard failure (the issue #101
false-alarm disease).  Reachability lets the audit report the residual truth —
reachable gates no scenario proves — instead of either over-reporting coverage
or failing forever on a registered gate no code path executes.  Preset
reachability is read live from ``_MODE_MAP``; this constant is the
command-path half only.  Each entry cites the file:line of its execution
surface; extend it when a new standalone surface ships."""


#: The module that DECLARES every mode's ordered gate list.  It moved out of
#: ``runner.py`` into ``gate_plan.py`` (issue #282); the static scan follows the
#: declaration so it never drifts from where the plan actually lives.
_MODE_PLAN_REL = "src/automedia/pipelines/gate_plan.py"


def _preset_reachable_gates(runner_path: str | Path | None) -> set[str]:
    """Union of every mode preset's gate list (preset reachability).

    Read from the live ``_MODE_MAP`` in ``runner.py`` — never hardcoded — so a
    preset change propagates without editing this module.  The complement
    ``declared_gates - preset_reachable - COMMAND_PATH_REACHABLE_GATES`` is
    the registered-but-unreachable set (empty since #609 wired G4/G5).
    """
    runner_src = _read_declared_source(runner_path, _MODE_PLAN_REL)
    reachable: set[str] = set()
    for gate_names in _parse_mode_map(runner_src).values():
        reachable.update(gate_names)
    return reachable


def coverage_audit(
    scenarios_dir: str | Path | None = None,
    *,
    server_path: str | Path | None = None,
    app_path: str | Path | None = None,
    runner_path: str | Path | None = None,
    gates_path: str | Path | None = None,
    runs_root: str | Path | None = None,
    allowlist_path: str | Path | None = None,
    today: date | None = None,
) -> dict[str, Any]:
    """Coverage audit over the scenario library (guide §5.1, gap T-01).

    ``scenarios_dir`` defaults to the loader's default (env override
    ``AUTOMEDIA_VALIDATION_SCENARIOS_DIR`` else repo-root ``scenarios/``);
    ``server_path``/``app_path`` default to the repo's ``mcp/server.py`` and
    ``cli/app.py``; ``runner_path``/``gates_path`` default to the repo's
    ``pipelines/runner.py`` and the ``gates/`` root (the gate and mode
    declared surfaces, issue #78).

    ``runs_root`` enables the evidence half: when supplied, the newest
    persisted suite run under it is read and ``covered``/``unproven``/
    ``missing`` are computed from its ``passed`` steps (``covered`` requires a
    real-confidence proof; mock/unconfigured/boundary/meta proofs never count).
    ``allowlist_path`` overrides the versioned boundary-only allowlist
    (default ``<scenarios_dir>/boundary_only_allowlist.yml``); ``today`` pins
    the expiry check for deterministic tests.

    Returns the full audit dict: the static sets (declared/used/covered/
    missing/phantom/boundary-only per surface, notes, summary) PLUS the
    evidence buckets (``covered``/``unproven``/``missing``, ``allowlisted``,
    ``evidence_run``, ``evidence_confidence``, counts).
    """
    root = default_scenarios_dir() if scenarios_dir is None else Path(scenarios_dir)
    server_src = _read_declared_source(server_path, "src/automedia/mcp/server.py")
    app_src = _read_declared_source(app_path, "src/automedia/cli/app.py")
    declared_gates, declared_modes = _declared_pipeline_surfaces(runner_path, gates_path)

    declared_mcp, deprecated_mcp = _declared_mcp(server_src)
    declared_cli = _declared_cli(app_src)
    scenarios = load_scenarios(root)
    file_map = _scenario_file_map(root)

    used_mcp: set[str] = set()
    used_cli: set[str] = set()
    used_gates: set[str] = set()
    used_modes: set[str] = set()
    boundary_mcp: set[str] = set()
    boundary_cli: set[str] = set()
    boundary_gates: set[str] = set()
    boundary_modes: set[str] = set()
    non_boundary_mcp: set[str] = set()
    non_boundary_cli: set[str] = set()
    non_boundary_gates: set[str] = set()
    non_boundary_modes: set[str] = set()
    boundary_files: list[str] = []
    for scenario in scenarios:
        tools, clis = _scenario_targets(scenario)
        used_mcp |= tools
        used_cli |= clis
        used_gates |= set(scenario.proves_gates)
        used_modes |= set(scenario.proves_modes)
        if scenario.error_boundary:
            boundary_mcp |= tools
            boundary_cli |= clis
            boundary_gates |= set(scenario.proves_gates)
            boundary_modes |= set(scenario.proves_modes)
            boundary_files.append(file_map.get(scenario.name, scenario.name))
        else:
            non_boundary_mcp |= tools
            non_boundary_cli |= clis
            non_boundary_gates |= set(scenario.proves_gates)
            non_boundary_modes |= set(scenario.proves_modes)

    # A tool is boundary-ONLY when no non-boundary scenario also targets it
    # (T-05: a positive-path scenario retires the classification and the
    # allowlist entry; a lone error probe stays boundary-only).
    boundary_mcp -= non_boundary_mcp
    boundary_cli -= non_boundary_cli
    boundary_gates -= non_boundary_gates
    boundary_modes -= non_boundary_modes

    declared_mcp_set = set(declared_mcp)
    deprecated_mcp_set = set(deprecated_mcp)
    declared_cli_set = set(declared_cli)
    declared_gates_set = set(declared_gates)
    declared_modes_set = set(declared_modes)
    covered_mcp = sorted(declared_mcp_set & used_mcp - boundary_mcp)
    covered_cli = sorted(declared_cli_set & used_cli - boundary_cli)
    covered_gates = sorted(declared_gates_set & used_gates - boundary_gates)
    covered_modes = sorted(declared_modes_set & used_modes - boundary_modes)
    # Issue #99: classify declared gates by what can actually execute them.
    # Preset reachability is read live from _MODE_MAP; the command-path half is
    # the cited constant.  The complement is the registered-but-unreachable set
    # (∅ since #609 wired G4/G5) — excluded from ``missing`` so an
    # unexecutable gate is reported via ``unreachable_gates``, not a permanent
    # hard failure.
    unreachable_gates_set = (
        declared_gates_set - _preset_reachable_gates(runner_path) - COMMAND_PATH_REACHABLE_GATES
    )
    unreachable_gates = sorted(unreachable_gates_set)
    # Issue #285 — the FIFTH dimension.  Reachability above asks "can anything
    # EXECUTE this gate"; input reachability asks the narrower, more damning
    # question: "does anything PRODUCE what this gate inspects?"  A gate whose
    # required keys have no producer will always report skipped, so a headline
    # gate count that includes it overstates what the run actually checked.
    # Reported as its own dimension, never folded into missing/covered.
    _src_root = _repo_root() / "src" / "automedia"
    reachability = audit_input_reachability(
        Path(gates_path) if gates_path is not None else _src_root / "gates",
        _src_root,
        declared_gates_set,
    )

    missing_mcp = sorted(declared_mcp_set - set(covered_mcp) - boundary_mcp)
    missing_cli = sorted(declared_cli_set - set(covered_cli) - boundary_cli)
    missing_gates = sorted(
        declared_gates_set - set(covered_gates) - boundary_gates - unreachable_gates_set
    )
    missing_modes = sorted(declared_modes_set - set(covered_modes) - boundary_modes)
    phantom_mcp = sorted(used_mcp - declared_mcp_set - deprecated_mcp_set)
    phantom_cli = sorted(used_cli - declared_cli_set)
    phantom_gates = sorted(used_gates - declared_gates_set)
    phantom_modes = sorted(used_modes - declared_modes_set)
    deprecated_covered_mcp = sorted(deprecated_mcp_set & used_mcp)

    result: dict[str, Any] = {
        "declared_mcp": declared_mcp,
        "deprecated_mcp": deprecated_mcp,
        "deprecated_mcp_covered": deprecated_covered_mcp,
        "declared_cli": declared_cli,
        "declared_gates": declared_gates,
        "declared_modes": declared_modes,
        "used_mcp": sorted(used_mcp),
        "used_cli": sorted(used_cli),
        "used_gates": sorted(used_gates),
        "used_modes": sorted(used_modes),
        "covered_mcp": covered_mcp,
        "covered_cli": covered_cli,
        "covered_gates": covered_gates,
        "covered_modes": covered_modes,
        "missing_mcp": missing_mcp,
        "missing_cli": missing_cli,
        "missing_gates": missing_gates,
        "missing_modes": missing_modes,
        "phantom_mcp": phantom_mcp,
        "phantom_cli": phantom_cli,
        "phantom_gates": phantom_gates,
        "phantom_modes": phantom_modes,
        "unreachable_gates": unreachable_gates,
        "unreachable_note": _unreachable_note(unreachable_gates),
        "input_reachable_gates": list(reachability.reachable_gates),
        "input_unreachable_gates": list(reachability.unreachable_gates),
        "input_unknown_gates": list(reachability.unknown_gates),
        "input_missing_keys": {
            gate: list(keys) for gate, keys in sorted(reachability.missing_keys.items())
        },
        "input_reachability_note": input_reachability_note(reachability),
        "boundary_only_mcp": sorted(boundary_mcp),
        "boundary_only_cli": sorted(boundary_cli),
        "boundary_only_gates": sorted(boundary_gates),
        "boundary_only_modes": sorted(boundary_modes),
        "error_boundary_scenarios": sorted(boundary_files),
        "director_waiver_note": _director_waiver_note(sorted(boundary_mcp)),
        "phantom_note": _phantom_note(phantom_mcp, phantom_cli),
        "summary": {
            "mcp_declared": len(declared_mcp),
            "mcp_used": len(used_mcp & declared_mcp_set),
            "mcp_covered": len(covered_mcp),
            "mcp_missing": len(missing_mcp),
            "mcp_phantom": len(phantom_mcp),
            "mcp_boundary_only": len(boundary_mcp),
            "mcp_deprecated": len(deprecated_mcp),
            "mcp_deprecated_covered": len(deprecated_covered_mcp),
            "cli_declared": len(declared_cli),
            "cli_used": len(used_cli),
            "cli_covered": len(covered_cli),
            "cli_missing": len(missing_cli),
            "cli_phantom": len(phantom_cli),
            "cli_boundary_only": len(boundary_cli),
            "gates_declared": len(declared_gates),
            "gates_used": len(used_gates),
            "gates_covered": len(covered_gates),
            "gates_missing": len(missing_gates),
            "gates_phantom": len(phantom_gates),
            "gates_unreachable": len(unreachable_gates),
            "gates_input_reachable": len(reachability.reachable_gates),
            "gates_input_unreachable": len(reachability.unreachable_gates),
            "gates_input_unknown": len(reachability.unknown_gates),
            "gates_boundary_only": len(boundary_gates),
            "modes_declared": len(declared_modes),
            "modes_used": len(used_modes),
            "modes_covered": len(covered_modes),
            "modes_missing": len(missing_modes),
            "modes_phantom": len(phantom_modes),
            "modes_boundary_only": len(boundary_modes),
        },
    }
    result.update(
        _evidence_coverage(
            scenarios=scenarios,
            file_map=file_map,
            declared={
                "mcp": declared_mcp_set,
                "cli": declared_cli_set,
                "gates": declared_gates_set,
                "modes": declared_modes_set,
            },
            used={
                "mcp": used_mcp,
                "cli": used_cli,
                "gates": used_gates,
                "modes": used_modes,
            },
            unreachable_gates=unreachable_gates_set,
            runs_root=None if runs_root is None else Path(runs_root),
            allowlist_path=allowlist_path,
            default_allowlist=root / ALLOWLIST_FILENAME,
            today=date.today() if today is None else today,
        )
    )
    result["by_level"] = _by_user_level(scenarios)
    meta = [s for s in scenarios if _is_meta(s, file_map.get(s.name, ""))]
    surface = [s for s in scenarios if not _is_meta(s, file_map.get(s.name, ""))]
    result["meta_scenarios"] = sorted(s.name for s in meta)
    result["surface_scenarios"] = sorted(s.name for s in surface)
    result["meta_scenario_count"] = len(meta)
    result["surface_scenario_count"] = len(surface)
    result["surface_by_level"] = _by_user_level(surface)
    # Freshness metadata (gap Tr-03): the audit is recomputed by CI and
    # drift-checked against the committed copy; `generated_at` is the
    # inherently run-specific field the drift check excludes.
    result["generated_at"] = datetime.now(UTC).isoformat()
    result["scenario_count"] = len(scenarios)
    return result


def _by_user_level(scenarios: list[Scenario]) -> dict[str, Any]:
    """Data-driven stage×user matrix from the scenarios' declared levels (T-10).

    The stage dimension is the scenario's committed ``category`` grouping (the
    library's own declarative row key); the user dimension is the closed
    ``USER_LEVELS`` enum.  Cells are scenario counts, so the matrix is derived
    entirely from the loaded library — never from auditor judgment.  Every
    level column is always present (a zero column is honest), and the cell
    total equals the library size.
    """
    distribution: dict[str, int] = dict.fromkeys(USER_LEVELS, 0)
    matrix: dict[str, dict[str, int]] = {}
    for scenario in scenarios:
        level = scenario.user_level if scenario.user_level in USER_LEVELS else "L0"
        distribution[level] += 1
        row = matrix.setdefault(scenario.category, dict.fromkeys(USER_LEVELS, 0))
        row[level] += 1
    return {
        "levels": list(USER_LEVELS),
        "distribution": distribution,
        "matrix": {row: matrix[row] for row in sorted(matrix)},
        "total": len(scenarios),
    }


def _read_declared_source(explicit: str | Path | None, rel: str) -> str:
    """Read a declared-surface source file: explicit path or repo default."""
    path = Path(explicit) if explicit is not None else _repo_root() / rel
    return path.read_text(encoding="utf-8")


def _record_confidence(record: dict[str, Any]) -> str:
    """A run/scenario record's confidence: ``mock`` or ``real`` (absent = real)."""
    value = record.get("confidence")
    return value if value in ("real", "mock") else "real"


def _is_meta(scenario: Scenario | None, rel_path: str) -> bool:
    """True when the scenario is harness/meta, never product-surface evidence.

    Meta detection is category-first (``category: meta``) with a file-path
    fallback (``meta/`` dir, ``*-meta`` stems, the validation self-listing),
    because the committed meta scenarios do not all carry ``category: meta``.
    """
    if scenario is not None and scenario.meta:
        return True
    if scenario is not None and scenario.category == "meta":
        return True
    rel = rel_path.replace("\\", "/")
    if rel.startswith("meta/"):
        return True
    return Path(rel).stem.endswith("-meta") or rel == "list-validation-scenarios.yaml"


def _load_run_record(path: Path) -> dict[str, Any] | None:
    """Read a persisted suite record, best-effort (None on absent/corrupt)."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


def _collect_reached(
    record: dict[str, Any],
    library: dict[str, Scenario],
    file_map: dict[str, str],
    reached: dict[str, set[str]],
) -> None:
    """Accumulate the surfaces a real-confidence, passed proof reached.

    mcp/cli surfaces count a ``passed`` step's target; gates/modes count a
    ``passed`` scenario's declarative ``proves_gates``/``proves_modes``.
    Mock-confidence records, boundary probes, unconfigured scenarios, and meta
    scenarios are never proof.
    """
    records = record.get("scenarios")
    if not isinstance(records, list):
        return
    for rec in records:
        if not isinstance(rec, dict) or _record_confidence(rec) == "mock":
            continue
        if rec.get("trusted") is False:
            # gap R-06: an env-gate-skipped run bypassed its prerequisite, so
            # it proves plumbing only and never counts as a Proved surface.
            continue
        name = str(rec.get("scenario") or "")
        scenario = library.get(name)
        if rec.get("error_boundary") is True or (scenario is not None and scenario.error_boundary):
            continue
        if _is_meta(scenario, file_map.get(name, "")):
            continue
        steps = rec.get("steps")
        if isinstance(steps, list):
            for step in steps:
                if not isinstance(step, dict) or step.get("passed") is not True:
                    continue
                surface = step.get("surface")
                target = step.get("target")
                if not isinstance(target, str):
                    continue
                if surface == "tool":
                    reached["mcp"].add(target)
                elif surface == "cli":
                    sub = _cli_subcommand(target)
                    if sub is not None:
                        reached["cli"].add(sub)
        if rec.get("status") == "passed" and scenario is not None:
            reached["gates"] |= set(scenario.proves_gates)
            reached["modes"] |= set(scenario.proves_modes)


def _load_allowlist(path: Path, today: date) -> tuple[dict[str, set[str]], dict[str, Any]]:
    """Load the versioned boundary-only allowlist (gap T-01).

    Every entry must name a known surface, a ``name``, an ``owner``, and a
    ``reason``; an optional ISO ``expires`` date drops the entry once past
    (per-release review, max one release).  A malformed file is a loud
    :class:`LoadError` — the audit never silently waives coverage.
    """
    allow: dict[str, set[str]] = {surface: set() for surface in SURFACES}
    meta: dict[str, Any] = {
        "path": _display_path(path),
        "version": None,
        "reviewed": None,
        "release": None,
        "active": [],
        "expired": [],
    }
    if not path.is_file():
        return allow, meta
    try:
        doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise LoadError(f"{path}: boundary-only allowlist is unreadable: {exc}") from exc
    if not isinstance(doc, dict):
        raise LoadError(f"{path}: boundary-only allowlist must be a mapping")
    if "version" not in doc:
        raise LoadError(f"{path}: boundary-only allowlist requires a 'version' field")
    meta["version"] = doc.get("version")
    meta["reviewed"] = doc.get("reviewed")
    meta["release"] = doc.get("release")
    entries = doc.get("entries", [])
    if not isinstance(entries, list):
        raise LoadError(f"{path}: 'entries' must be a list")
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            raise LoadError(f"{path}: entries[{index}] must be a mapping")
        surface = entry.get("surface")
        name = entry.get("name")
        owner = entry.get("owner")
        reason = entry.get("reason")
        if surface not in SURFACES:
            raise LoadError(f"{path}: entries[{index}].surface {surface!r} not in {list(SURFACES)}")
        for field, value in (("name", name), ("owner", owner), ("reason", reason)):
            if not isinstance(value, str) or not value.strip():
                raise LoadError(f"{path}: entries[{index}].{field} is required")
        row = {
            "surface": surface,
            "name": name,
            "owner": owner,
            "reason": reason,
            "expires": entry.get("expires"),
        }
        expires = entry.get("expires")
        active = True
        if expires is not None:
            try:
                active = date.fromisoformat(str(expires)) >= today
            except ValueError as err:
                raise LoadError(
                    f"{path}: entries[{index}].expires must be ISO YYYY-MM-DD: {err}"
                ) from err
        meta["active" if active else "expired"].append(row)
        if active:
            allow[surface].add(cast(str, name))
    return allow, meta


def _evidence_coverage(
    *,
    scenarios: list[Scenario],
    file_map: dict[str, str],
    declared: dict[str, set[str]],
    used: dict[str, set[str]],
    unreachable_gates: set[str],
    runs_root: Path | None,
    allowlist_path: str | Path | None,
    default_allowlist: Path,
    today: date,
) -> dict[str, Any]:
    """Compute the evidence-backed ``covered``/``unproven``/``missing`` buckets.

    Coverage = declared surface ∩ surfaces reached by a ``passed`` step in the
    newest persisted suite run (gap T-01).  ``unproven`` = referenced but not
    proven (and not allowlisted); ``missing`` = declared but referenced by no
    scenario (Absent), excluding allowlisted surfaces.  An active allowlist
    entry waives both buckets but never hides the surface: it stays listed in
    ``allowlisted`` with its owner/reason/expires, and an expired entry puts it
    back into ``missing``.  Only real-confidence proofs count.

    ``missing_count`` totals every absent non-allowlisted surface and is the
    honest full picture (allowlisted absences are counted separately in
    ``allowlisted``).  ``missing_hard_count`` is the subset that indicates a BROKEN
    INVARIANT rather than a tracked backlog item, and is what the build gate
    fails on: a *preset*-reachable gate with no scenario is a hole in pipeline
    coverage and counts, while a *command-path*-reachable gate with no scenario
    (L1-L4, which run via ``automedia archive``/``distribute``/``omni`` and the
    publish flow but have no scenario yet) is fully visible in ``missing`` and
    ``missing_count`` without failing every build.  Gates that nothing can
    execute are excluded from both (issue #99 — see ``unreachable_gates``).
    """
    library = {scenario.name: scenario for scenario in scenarios}
    reached: dict[str, set[str]] = {surface: set() for surface in SURFACES}
    evidence_run: str | None = None
    confidence: str | None = None
    if runs_root is not None:
        evidence_run = latest_run(runs_root)
        if evidence_run is not None:
            record = _load_run_record(runs_root / evidence_run / "scenarios.json")
            if record is not None:
                confidence = _record_confidence(record)
                _collect_reached(record, library, file_map, reached)
    allow_path = Path(allowlist_path) if allowlist_path is not None else default_allowlist
    allow, allowlist_meta = _load_allowlist(allow_path, today)
    covered: dict[str, list[str]] = {}
    unproven: dict[str, list[str]] = {}
    missing: dict[str, list[str]] = {}
    allowlisted: dict[str, list[str]] = {}
    missing_hard_count = 0
    for surface in SURFACES:
        decl = declared[surface]
        proven = decl & reached[surface]
        waived = decl & allow[surface]
        # N3: an active allowlist entry waives the surface from ``missing`` as
        # well as from ``unproven``.  It stays visible in ``allowlisted``
        # (owner/reason/expires) and returns to ``missing`` once it expires.
        absent = (decl - used[surface]) - waived
        if surface == "gates":
            # Issue #99: a gate nothing can execute is never "absent" evidence —
            # it is reported separately as unreachable, not a permanent failure.
            absent -= unreachable_gates
            # A command-path-reachable gate with no scenario is a tracked
            # backlog item, not a broken invariant, so it stays fully visible
            # in ``missing``/``missing_count`` without failing the build.
            missing_hard_count += len(absent - COMMAND_PATH_REACHABLE_GATES)
        else:
            missing_hard_count += len(absent)
        unproven[surface] = sorted((used[surface] & decl) - proven - waived)
        covered[surface] = sorted(proven)
        missing[surface] = sorted(absent)
        allowlisted[surface] = sorted(waived)
    return {
        "covered": covered,
        "unproven": unproven,
        "missing": missing,
        "allowlisted": allowlisted,
        "evidence_run": evidence_run,
        "evidence_confidence": confidence,
        "covered_count": sum(len(names) for names in covered.values()),
        "unproven_count": sum(len(names) for names in unproven.values()),
        "missing_count": sum(len(names) for names in missing.values()),
        "missing_hard_count": missing_hard_count,
        "allowlist": allowlist_meta,
    }


def _repo_root() -> Path:
    """Repo root from this module's location (same trick as the loader)."""
    return Path(__file__).resolve().parents[3]


def _display_path(path: Path) -> str:
    """A repo-relative path when inside the repo, else the given path.

    The committed coverage audit is drift-checked byte-for-byte in CI
    (gap Tr-03), so the allowlist path must not embed the checkout location.
    """
    try:
        # ``as_posix`` keeps the committed artifact identical whichever platform
        # generated it: a Windows checkout used to write ``scenarios\\x.yaml``,
        # which the Linux drift check then read as permanent drift (#365).
        return path.resolve().relative_to(_repo_root()).as_posix()
    except ValueError:
        return path.as_posix()


def _import_aliases(src: str) -> dict[str, str]:
    """Map ``as`` import aliases to their real names (``from X import y as z``
    and parenthesized variants) — the static analogue of ``fn.__name__``."""
    aliases: dict[str, str] = {}
    for match in _FROM_IMPORT_RE.finditer(src):
        body = match.group(1) or match.group(2) or ""
        for item in body.split(","):
            parts = [part.strip() for part in item.split(" as ")]
            if len(parts) == 2 and parts[0] and parts[1]:
                aliases[parts[1]] = parts[0]
    return aliases


def _declared_mcp(src: str) -> tuple[list[str], list[str]]:
    """Extract registered tool names from a server module source.

    Returns ``(live, deprecated)``.  Matches every ``mcp.tool(...)(fn)``
    registration (no ``Tool(name=...)`` declarations exist in server.py); the
    callable name is the ``name=`` kwarg when present, else ``fn`` resolved
    through import aliases.  A registration whose arguments carry the
    ``DEPRECATED`` marker is a backward-compat alias (gap T-12): it is reported
    separately and excluded from the live coverage denominator.
    """
    aliases = _import_aliases(src)
    live: list[str] = []
    deprecated: list[str] = []
    for match in _MCP_TOOL_RE.finditer(src):
        args = match.group(1) or ""
        kw = _NAME_KW_RE.search(args)
        fn = match.group(2) or ""
        name = kw.group(1) if kw else aliases.get(fn, fn)
        (deprecated if "DEPRECATED" in args.upper() else live).append(name)
    return sorted(set(live)), sorted(set(deprecated))


def _declared_cli(src: str) -> list[str]:
    """Extract command names from app.py ``register_sub_app``/``register_fn``
    registrations (the string-literal first argument)."""
    return sorted(set(_CLI_REG_RE.findall(src)))


def _parse_mode_map(runner_src: str) -> dict[str, list[str]]:
    """Extract the mode → gate-name plan from the declaration module.

    Recognizes both the historical ``_MODE_MAP`` name and the current
    ``MODE_GATE_NAMES`` (issue #282 moved the declaration into
    ``pipelines/gate_plan.py``), so the scan keeps working across the move.

    The module is read as text and parsed with :mod:`ast` — never imported —
    so the audit stays a static pass (guide §5.1) with no pipeline side
    effects; the constants are the single source of truth, so the declared
    surfaces cannot drift from the real mode definitions.  Gate-name list
    constants (``_<MODE>_GATE_NAMES: list[str] = [...]``) are resolved by
    name from the same module body.
    """
    tree = ast.parse(runner_src)
    gate_lists: dict[str, list[str]] = {}
    mode_map: dict[str, list[str]] = {}
    for node in tree.body:
        target = None
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target = node.targets[0]
        elif isinstance(node, ast.AnnAssign):
            target = node.target
        if not isinstance(target, ast.Name):
            continue
        value = getattr(node, "value", None)
        if target.id.endswith("_GATE_NAMES") and isinstance(value, ast.List):
            gate_lists[target.id] = [
                element.value
                for element in value.elts
                if isinstance(element, ast.Constant) and isinstance(element.value, str)
            ]
        elif target.id in ("_MODE_MAP", "MODE_GATE_NAMES") and isinstance(value, ast.Dict):
            for key, val in zip(value.keys, value.values, strict=False):
                if (
                    isinstance(key, ast.Constant)
                    and isinstance(key.value, str)
                    and isinstance(val, ast.Name)
                ):
                    mode_map[key.value] = gate_lists.get(val.id, [])
    return mode_map


def _declared_pipeline_surfaces(
    runner_path: str | Path | None,
    gates_path: str | Path | None,
) -> tuple[list[str], list[str]]:
    """Declared gate and mode names from a recursive static source scan.

    Modes are the ``_MODE_MAP`` keys; gates are the union of that map's
    per-mode lists with every ``_gate_name`` class attribute under the
    ``gates/`` root (``rglob("*.py")``).  The recursive scan covers the
    standalone D-gates (``distribution/`` D1-D7) and the repurpose
    sub-pipelines (``sub_pipelines/`` P1-P4) that a mode list may not
    reference, plus the registered-but-unpreset gates (G4/G5/L1-L4) once a
    preset drops them — so the declared set stays 25 gates / 9 modes and
    drifts automatically with the source constants (issue #78 A2).  The
    registry is deliberately NOT imported: it is a process-global singleton
    that collection-time test-gate registration would pollute.
    """
    runner_src = _read_declared_source(runner_path, _MODE_PLAN_REL)
    mode_map = _parse_mode_map(runner_src)
    gates = set().union(*mode_map.values()) if mode_map else set()
    gates_root = _repo_root() / "src/automedia/gates" if gates_path is None else Path(gates_path)
    if gates_root.is_dir():
        for path in sorted(gates_root.rglob("*.py")):
            gates.update(_GATE_NAME_ASSIGN_RE.findall(path.read_text(encoding="utf-8")))
    return sorted(gates), sorted(mode_map)


def _scenario_targets(scenario: Scenario) -> tuple[set[str], set[str]]:
    """Tool and CLI targets named by a scenario's steps, recursing into
    recovery steps; cleanup steps included (declared adapter calls too)."""
    tools: set[str] = set()
    clis: set[str] = set()

    def walk(step: Step) -> None:
        if step.kind == "tool" and step.tool:
            tools.add(step.tool)
        elif step.kind == "cli" and step.command:
            sub = _cli_subcommand(step.command)
            if sub is not None:
                clis.add(sub)
        for recovery in step.recovery_steps:
            walk(recovery)

    for step in [*scenario.steps, *scenario.cleanup_steps]:
        walk(step)
    return tools, clis


def _cli_subcommand(command: str) -> str | None:
    """Subcommand named by a cli-kind command, or None when it is not an
    ``automedia <sub>`` invocation (setup commands like ``python3``/``rm``/
    ``find`` are ignored).  Flags before the subcommand (``automedia --json
    doctor``) are skipped."""
    tokens = shlex.split(command)
    if not tokens or tokens[0] != "automedia":
        return None
    for token in tokens[1:]:
        if not token.startswith("-"):
            return token
    return None


def _scenario_file_map(root: Path) -> dict[str, str]:
    """Map scenario name → path relative to the scenarios root, so
    ``error_boundary_scenarios`` names files (deterministic across hosts)."""
    mapping: dict[str, str] = {}
    if not root.is_dir():
        return mapping
    for path in sorted(root.rglob("*.yaml")):
        doc = yaml.safe_load(path.read_text(encoding="utf-8"))
        name = doc.get("name") if isinstance(doc, dict) else None
        if isinstance(name, str):
            mapping[name] = path.relative_to(root).as_posix()
    return mapping


def _director_waiver_note(boundary_mcp: list[str]) -> str:
    """Loud note for the boundary-only third class (review fix C1)."""
    names = ", ".join(boundary_mcp) if boundary_mcp else "(none)"
    return (
        "Boundary-only allowlist (third coverage class, review fix C1): "
        f"scenario-level error_boundary: true scenarios probe the dispatcher, "
        f"not the surface, so their targets ({names}) are listed loudly here "
        "and EXCLUDED from covered_* AND from missing_*. missing = ∅ means "
        "'∅ excluding boundary-only (listed)'. Director waiver required for "
        "this classification (guide §5.1: error-boundary probes are never "
        "silently counted as coverage)."
    )


def _unreachable_note(unreachable_gates: list[str]) -> str:
    """Loud note for the registered-but-unreachable class (issue #99)."""
    names = ", ".join(unreachable_gates) if unreachable_gates else "(none)"
    return (
        "Unreachable gates (registered, in NO preset and on NO command path): "
        f"{names}. Preset reachability is the union of _MODE_MAP; command-path "
        "reachability is COMMAND_PATH_REACHABLE_GATES. These are excluded from "
        "missing_* and from the evidence-half missing/missing_count so an "
        "unexecutable gate is reported here instead of failing the audit "
        "forever (the issue #101 false-alarm class)."
    )


def _phantom_note(phantom_mcp: list[str], phantom_cli: list[str]) -> str:
    """Note documenting the pure-phantom policy and expected W4 phantom."""
    return (
        "Phantom = used minus declared, computed purely (no KNOWN_FUTURE_"
        "SURFACE allowlist — phantom must stay visible or real drift is "
        "silently absorbed). Expected-phantom today: the committed meta "
        "scenarios reference the W4 validation surface before it ships "
        f"(MCP: {', '.join(phantom_mcp) or '(none)'}; CLI: "
        f"{', '.join(phantom_cli) or '(none)'}). When W4-T1/W4-T2 register "
        "those surfaces, the same audit flips them to covered and phantom → ∅."
    )


def main() -> None:
    """Print the audit as deterministic JSON (``python -m
    automedia.validation.coverage``)."""
    print(json.dumps(coverage_audit(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
