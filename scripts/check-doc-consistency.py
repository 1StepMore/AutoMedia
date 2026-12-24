#!/usr/bin/env python3
"""Doc-consistency introspection check for AutoMedia.

Enforcement heart of the doc-sync plan: introspects the *real* MCP tool
count and CLI command count from the code itself (never hardcoded), then
fails (exit != 0) whenever any scanned doc file or code docstring carries
a numeric claim (``N tools`` / ``N commands`` / ``N command modules``)
that disagrees with the derived counts.

Scanned by default: README.md, AGENTS.md, docs/index.md,
docs/dev/doc-inventory.md and the mcp module docstrings in
``src/automedia/mcp/__init__.py`` and ``src/automedia/mcp/server.py``.

W5-T3 RECONCILIATION DECISION (plan agent-tester-validation W5-T3, pinned):
the W3-T8 doc↔reality audit (``automedia.validation.doc_reality``) runs
HERE — the existing doc-consistency step is EXTENDED, not replaced, and no
second doc step is added to CI.  Rationale: the two checks overlap on the
MCP/CLI docs-vs-code theme but each covers claim types the other cannot —
this script verifies NUMERIC claims (``59 tools``), the audit verifies
TABLE membership + gate/adapter counts — so merging them keeps one doc gate
that is a strict superset.

AUDIT SEVERITY POLICY (W5-T3, pinned, empirical): the step fails on
findings with severity high or medium; ``low`` findings are informational
and never fail the gate.  Rationale: W5-T2 zeroed every high/medium
finding, but the audit carries ONE permanent low note — the refuted
``effects_analyze_content`` allegation (recommendation "None — docs match
code", do-NOT-touch per W5-T2).  Exit-on-any-finding would keep the doc
gate red forever; the high/medium pin stays a hard gate (all real drift —
omitted tools, wrong gate/adapter counts — is high/medium) while the
informational note is shown, not blocking.

KNOWN LIMITATION (enforcement gap): ``docs/user/cli-reference.md``,
``docs/user/mcp-setup.md`` and ``docs/user/api-reference.md`` are NOT
scanned by default — they are reconciled manually in the doc-sync workflow
(Wave A4) and future drift there is un-enforced by this gate. Pass
``--check-user-docs`` to include them explicitly.

WIRED-IN CHECKS (doc-hardening-pass2 Step 3): the pure ``scan_*`` functions
below are wired into ``main()`` and gate the build:
* ``scan_links`` (AGENTS.md only): root-relative ``docs/`` link targets must
  exist under the repo root.  A broken link is gate-failing.
* ``scan_identifiers`` (AGENTS.md, README.md, docs/index.md): backticked
  identifier candidates that survive the bounded-scope exclusion set are
  resolved against the ``automedia`` package (module import first, then
  attribute walk).  A resolver-rejected survivor is gate-failing — it is a
  stale symbol reference.  The exclusion set lives INSIDE
  ``scan_identifiers`` (before the resolver) so non-Python tokens
  (``deepseek``/``expect``/``failure_mode``, MCP tool names, CLI commands,
  env vars, YAML keys, workflow modes, scenario vocabulary, pytest markers,
  private names, SCREAMING_CASE constants, and module-level definitions that
  exist in the codebase) never reach the resolver and never gate-fail.
  Everything in the exclusion set is code-derived — never hand-maintained.
* ``scan_marker`` (docs/dev/doc-inventory.md): the first line must be byte-equal
  to the AUTO-GENERATED marker of ``scripts/doc_inventory.py``; a missing or
  wrong marker is gate-failing.
* ``scan_size_claims`` (README.md, AGENTS.md, docs/index.md): every
  ``N+ LOC`` / ``N+ Python files`` / ``N+ test functions`` claim is a lower
  bound the GIT-TRACKED tree must still satisfy.  ``compute_repo_stats()``
  derives those numbers so the docs can never drift again (issue #280 — the
  counts were stale for months precisely because nothing derived them).

SIZE_OK: this module deliberately exceeds the 250-line guideline — plan
W5-T3 pins the WHOLE doc gate in one step (extend the existing check, never
add a second doc step to CI), so every scan type (numeric claims, links,
identifiers, marker, doc↔reality audit) lives here; same precedent as
``automedia/validation/doc_reality.py``.
"""

from __future__ import annotations

import argparse
import asyncio
import functools
import importlib
import inspect
import keyword
import re
import shutil
import subprocess
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

import click

from automedia.cli.app import app as _cli_app
from automedia.mcp.server import create_server
from automedia.validation.doc_reality import _documented_names, doc_reality_audit

REPO_ROOT = Path(__file__).resolve().parent.parent

# Files scanned by default. See module docstring for the KNOWN LIMITATION
# (user docs are reconciled manually and intentionally NOT in this list).
# docs/dev/doc-inventory.md is scanned so its numeric table claims AND its
# AUTO-GENERATED marker are checked by default (marker check below).
_DEFAULT_DOC_FILES: tuple[str, ...] = (
    "README.md",
    "AGENTS.md",
    "docs/index.md",
    "docs/dev/doc-inventory.md",
    # Agent-client rules file, auto-loaded by Claude Code every session. It
    # carried stale counts (50 tools / 12 commands / G0-G5) for months
    # because no scan covered it (issue #420, inventory S-30) — numeric
    # claims there are now gated like every other scanned doc.
    ".claude/rules.md",
    "src/automedia/mcp/__init__.py",
    "src/automedia/mcp/server.py",
)

_USER_DOC_FILES: tuple[str, ...] = (
    "docs/user/cli-reference.md",
    "docs/user/mcp-setup.md",
    "docs/user/api-reference.md",
)

# Size claims (``68,000+ LOC``, ``640+ Python files``, ...).  Each is a LOWER
# BOUND the tree must still satisfy: a claim of "600+ files" is honest at 604
# and false at 590.  The qualifier in the same sentence decides which stat a
# number belongs to, so ``68,000+ LOC (core)`` and ``177,000+ LOC (total)`` are
# judged against different measurements.  Issue #280: README/AGENTS/docs-index
# carried stale counts for months because nothing derived them from the tree.
_SIZE_CLAIM_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("core_loc", re.compile(r"([\d,]+)\+\s*LOC\s*\(core\)")),
    (
        "core_loc",
        re.compile(r"([\d,]+)\+\s*LOC\s+across\s+[\d,]+\+\s*Python files\s*\(`src/automedia/`"),
    ),
    ("total_loc", re.compile(r"([\d,]+)\+\s*LOC\s*\(total\)")),
    ("total_loc", re.compile(r"([\d,]+)\+\s*LOC\s+across\s+[\d,]+\+\s*Python files\s*\(repo")),
    ("core_files", re.compile(r"([\d,]+)\+\s*Python files\s*\(`src/automedia/`")),
    ("total_files", re.compile(r"([\d,]+)\+\s*Python files\b(?!\s*\(`src/automedia/`)")),
    ("test_functions", re.compile(r"([\d,]+)\+\s*test functions")),
    ("test_files", re.compile(r"across\s+([\d,]+)\+\s*files")),
    ("tracked_files", re.compile(r"([\d,]+)\+\s*git-tracked files")),
)

# Numeric claims we look for. Each entry maps the claim kind to the derived
# count it must equal (tools -> MCP tool count, commands -> CLI command count).
# ``(?:\s+modules?)?`` captures the "13 command modules" style of claim.
_CLAIM_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("tools", re.compile(r"(\d+)\s+tools?\b", re.IGNORECASE)),
    ("commands", re.compile(r"(\d+)\s+commands?(?:\s+modules?)?\b", re.IGNORECASE)),
    ("scenarios", re.compile(r"(\d+)\s+scenarios?\b", re.IGNORECASE)),
)

# Markdown link destinations that are root-relative docs paths, e.g.
# ``](docs/user/cli-reference.md#foo)``. Only the root-relative ``docs/``
# form is matched; an anchor (anything after ``#``) or the closing paren
# terminates the match, so the captured target is the bare destination path.
_LINK_TARGET_RE: re.Pattern[str] = re.compile(r"\]\(docs/[^)#]+\)")

# Backticked identifier candidates in markdown. Allows the mixed-case
# ``GateEngine`` / ``PipelineResult`` style used by the public API surface
# as well as ``run_full_pipeline``. The ``{2,}`` length floor mirrors the
# ``[a-z_][a-z0-9_]{2,}`` contract in the doc-hardening-pass2 plan.
_IDENTIFIER_RE: re.Pattern[str] = re.compile(r"[A-Za-z_][A-Za-z0-9_]{2,}")

# Single-line backticked spans only — triple-backtick code fences enclose
# whole file trees and must never yield candidates.
_BACKTICKED_RE: re.Pattern[str] = re.compile(r"`([^`\n]+)`")

# Env var names (``AUTOMEDIA_*``) appearing in docs / .env.example.
_ENV_VAR_RE: re.Pattern[str] = re.compile(r"\bAUTOMEDIA_[A-Z0-9_]+\b")

# Committed allowlist for residual false positives. One name per line; ``#``
# starts a comment. A name here suppresses a finding WITHOUT consulting the
# resolver (exclusion-set filter runs first, allowlist included). The goal
# is ZERO entries for the current corpus — the code-derived exclusion set
# must cover every non-Python token.
_ALLOWLIST_FILE = REPO_ROOT / "scripts" / "doc-identifier-allowlist.txt"

# The exact first line required on generated inventory files.  Must be
# byte-identical to the MARKER constant in tests/test_doc_consistency.py
# (which mirrors scripts/doc_inventory.py's emitted first line).
_INVENTORY_MARKER = (
    "<!-- AUTO-GENERATED: docs/dev/doc-inventory.md — do not edit manually. "
    "Regenerate: python scripts/doc_inventory.py -->"
)


def _count_mcp_tools() -> int:
    """Derive the real MCP tool count from the running server.

    Uses the public tool-listing API ``ToolManager.list_tools()`` rather
    than grepping source. Note: list_tools is an async method in some mcp
    versions and synchronous in others (sync in mcp 1.28.1) — the result is
    wrapped in ``asyncio.run()`` only when it actually returns a coroutine.
    Only if that public API does not exist do we fall back to the private
    ``_tool_manager._tools`` attribute.
    """
    server = create_server()
    manager = server._tool_manager
    if hasattr(manager, "list_tools"):
        listed = manager.list_tools()
        if inspect.iscoroutine(listed):
            # Async in newer mcp versions: run through the event loop.
            listed = asyncio.run(listed)
        return len(listed)
    # Fallback (documented): older mcp versions only expose the private dict.
    return len(manager._tools)


def _count_cli_commands() -> int:
    """Derive the real CLI command count.

    The typer app uses ``LazyTyperGroup`` (src/automedia/cli/app.py:22) with
    ``register_sub_app``/``register_fn`` lazy registration; ``app.commands``
    holds only ALREADY-RESOLVED commands (0 before the first lookup), so a
    naive ``len(app.commands)`` returns 0. We must count via the
    ``LazyTyperGroup.list_commands(ctx)`` override (app.py:116-120), which
    merges resolved + lazy commands. ``@app.callback()`` main() is a callback,
    NOT a command, so it is not counted.
    """
    from typing import cast

    from typer.main import get_command as typer_get_command

    # typer.main.get_command is annotated with typer's own Command stub;
    # the runtime object is our LazyTyperGroup (a click.Group subclass), so
    # cast to click.Group to get the typed list_commands() override.
    group = cast(click.Group, typer_get_command(_cli_app))
    ctx = click.Context(group)
    return len(group.list_commands(ctx))


def _count_scenarios() -> int:
    """Derive the committed scenario-library size from the loader.

    ``load_scenarios()`` resolves the default scenarios directory (env override
    ``AUTOMEDIA_VALIDATION_SCENARIOS_DIR`` else repo ``scenarios/``) and returns
    every schema-valid scenario, so the doc gate's ``N scenarios`` claims track
    the library source, never a hand-maintained number.
    """
    from automedia.validation.loader import load_scenarios

    return len(load_scenarios())


def _tool_param_signatures() -> dict[str, list[str]]:
    """Derived truth for ``scan_tool_params``: real name + ordered params per tool.

    ``**kwargs`` is rendered ``**options`` to match the documented spelling.
    """
    server = create_server()
    manager = server._tool_manager
    tools = getattr(manager, "_tools", {})
    if not tools:
        return {}
    if inspect.iscoroutine(tools):
        tools = asyncio.run(tools)
    signatures: dict[str, list[str]] = {}
    for name, tool in tools.items():
        fn = getattr(tool, "fn", None)
        if fn is None:
            continue
        try:
            signature = inspect.signature(fn)
        except (TypeError, ValueError):
            continue
        params = list(signature.parameters)
        if params and signature.parameters[params[-1]].kind is inspect.Parameter.VAR_KEYWORD:
            params = [*params[:-1], f"**{params[-1]}"]
        signatures[name] = params
    return signatures


def _package_subpackages() -> set[str]:
    """Derived truth for ``scan_module_tree``: real dirs directly under src/automedia/."""
    src = REPO_ROOT / "src" / "automedia"
    if not src.is_dir():
        return set()
    return {
        path.name
        for path in src.iterdir()
        if path.is_dir() and not path.name.startswith(("__", "."))
    }


def _cli_subcommands() -> dict[str, set[str]]:
    """Derived truth for ``scan_cli_enumerations``: group -> real sub-commands.

    Duck-types on ``list_commands`` instead of ``isinstance(click.Group)``:
    typer vendors its own click fork, so a real sub-app is a
    ``typer._click.core.Group`` and fails an external ``click.Group`` check.
    """
    from typing import Any, cast

    from typer.main import get_command as typer_get_command

    group = cast(Any, typer_get_command(_cli_app))
    ctx = click.Context(group)
    result: dict[str, set[str]] = {}
    for name in group.list_commands(ctx):
        command = group.get_command(ctx, name)
        if command is None or not hasattr(command, "list_commands"):
            result[name] = set()
            continue
        result[name] = set(command.list_commands(click.Context(command)))
    return result


def _skill_names(directory: str) -> set[str]:
    """Derived truth for ``scan_skill_list``: TRACKED ``*.md`` stems, minus README.

    中文说明：必须以 **git 追踪**的文件为准（与树尺寸统计同一原则）——
    维护者本机可能存在刻意 gitignore 的 local-only 技能文件（如
    ``issue-triage`` / ``pr-review-merge``），磁盘 glob 会把它们算进真值，
    令 CI（干净检出）与本机对同一份 AGENTS.md 得出相反的结论，门因此
    不可复现。无 git 或目录未追踪时回退到磁盘 glob，保持旧行为。
    """
    path = REPO_ROOT / directory
    if not path.is_dir():
        return set()
    import subprocess

    try:
        result = subprocess.run(  # noqa: S603 — read-only git query inside the gate
            ["git", "ls-files", "--", directory],  # noqa: S607 — same trusted query
            capture_output=True,
            text=True,
            timeout=30,
            check=True,
        )
    except (OSError, subprocess.SubprocessError):
        return {p.stem for p in path.glob("*.md") if p.stem.lower() != "readme"}
    tracked = result.stdout.splitlines()
    return {
        PurePosixPath(line).stem
        for line in tracked
        if line.startswith(f"{directory}/")
        and line.endswith(".md")
        and PurePosixPath(line).stem.lower() != "readme"
    }


# --------------------------------------------------------------------------- #
# Tree-size stats (issue #280)
# --------------------------------------------------------------------------- #

# Measured over GIT-TRACKED files only.  A clean clone (and therefore CI) has
# exactly these; an on-disk walk would count gitignored build output and
# untracked scratch dirs, so the same commit would report different numbers on
# different machines and the gate would be unreproducible.
_CoreStats = dict[str, int]


def _tracked_python_files() -> list[str] | None:
    """Repo-relative paths of every git-tracked ``*.py`` file, or None without git."""
    import shutil
    import subprocess

    git = shutil.which("git")
    if git is None:
        return None
    try:
        proc = subprocess.run(  # noqa: S603 — fixed argv, no shell, no user input
            [git, "-C", str(REPO_ROOT), "ls-files", "-z", "--", "*.py"],
            capture_output=True,
        )
    except OSError:
        return None
    if proc.returncode != 0:
        return None
    names = proc.stdout.decode("utf-8", errors="surrogateescape").split("\0")
    return [name for name in names if name]


def _tracked_file_count() -> int | None:
    """Number of git-tracked files, or None without git."""
    import shutil
    import subprocess

    git = shutil.which("git")
    if git is None:
        return None
    try:
        proc = subprocess.run(  # noqa: S603 — fixed argv, no shell, no user input
            [git, "-C", str(REPO_ROOT), "ls-files", "-z"],
            capture_output=True,
        )
    except OSError:
        return None
    if proc.returncode != 0:
        return None
    names = proc.stdout.decode("utf-8", "surrogateescape").split("\0")
    return len([name for name in names if name])


def _line_count(paths: list[str]) -> int:
    total = 0
    for rel in paths:
        try:
            text = (REPO_ROOT / rel).read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        total += len(text.splitlines())
    return total


def compute_repo_stats() -> dict[str, int]:
    """Derive every size statistic the docs may claim, from the tracked tree.

    Returns ``core_loc``, ``core_files``, ``total_loc``, ``total_files``,
    ``test_functions``, ``test_files`` and ``tracked_files``.  Without git the
    Python-file stats fall back to an on-disk walk so the gate still runs on an
    exported tarball (the numbers may then be larger, which only makes the
    ``N+`` lower-bound assertions easier to satisfy — never a false red).
    """
    tracked = _tracked_python_files()
    if tracked is None:
        tracked = sorted(
            rel.as_posix()
            for rel in REPO_ROOT.rglob("*.py")
            if ".venv" not in rel.parts and ".git" not in rel.parts
        )
    core = [rel for rel in tracked if rel.startswith("src/automedia/")]
    tests = [rel for rel in tracked if rel.startswith("tests/") and "/test_" in f"/{rel}"]
    test_count = 0
    test_file_count = 0
    for rel in tests:
        if not rel.rsplit("/", 1)[-1].startswith("test_"):
            continue
        try:
            text = (REPO_ROOT / rel).read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        test_file_count += 1
        test_count += len(re.findall(r"^\s*(?:async\s+)?def\s+test_", text, re.MULTILINE))
    tracked_files = _tracked_file_count()
    return {
        "core_loc": _line_count(core),
        "core_files": len(core),
        "total_loc": _line_count(tracked),
        "total_files": len(tracked),
        "test_functions": test_count,
        "test_files": test_file_count,
        "tracked_files": tracked_files if tracked_files is not None else 0,
    }


def scan_size_claims(text: str, stats: dict[str, int]) -> list[Finding]:
    """Report every ``N+ <size unit>`` claim the tree can no longer satisfy.

    A claim is a LOWER BOUND: ``600+ Python files`` is true while the tree has
    604 and false the moment it drops to 590.  ``Finding.file`` stays ``""``
    (pure function); the caller fills in the real path.
    """
    findings: list[Finding] = []
    for kind, pattern in _SIZE_CLAIM_PATTERNS:
        actual = stats.get(kind, 0)
        for lineno, line in enumerate(text.splitlines(), start=1):
            for match in pattern.finditer(line):
                claimed = int(match.group(1).replace(",", ""))
                if claimed > actual:
                    findings.append(
                        Finding(
                            file="",
                            line=lineno,
                            found=match.group(0),
                            expected=f"at most {actual:,} ({kind}); the tree has "
                            f"{actual:,}, so the claim overstates it",
                        )
                    )
    return findings


@dataclass(frozen=True)
class Finding:
    """One stale numeric claim in a scanned file."""

    file: str
    line: int
    found: str
    expected: str


def _scan_file(
    path: Path,
    tool_count: int,
    command_count: int,
    scenario_count: int = 0,
) -> list[Finding]:
    """Scan one file for numeric tool/command/scenario claims disagreeing with derived counts."""
    findings: list[Finding] = []
    expected_counts = {
        "tools": tool_count,
        "commands": command_count,
        "scenarios": scenario_count,
    }
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        for kind, pattern in _CLAIM_PATTERNS:
            expected = expected_counts[kind]
            for match in pattern.finditer(line):
                claimed = int(match.group(1))
                if claimed != expected:
                    findings.append(
                        Finding(
                            file=path.name,
                            line=lineno,
                            found=match.group(0),
                            expected=f"{expected} {kind}",
                        )
                    )
    return findings


def scan_links(text: str, base: Path) -> list[Finding]:
    """Scan markdown for root-relative ``docs/`` link targets missing under ``base``.

    Pure function: ``text`` is the file content, ``base`` is the directory
    against which root-relative destinations resolve (the repo root). Only
    links whose destination starts with ``docs/`` are considered — absolute
    URLs, anchors (``#...``), and non-``docs`` relative links are ignored.
    ``Finding.found`` is the clean target string (e.g. ``docs/x.md``).
    """
    findings: list[Finding] = []
    if not base.is_dir():
        return findings
    for lineno, line in enumerate(text.splitlines(), start=1):
        for match in _LINK_TARGET_RE.finditer(line):
            target = match.group(0)[2:-1]  # strip leading "](" and trailing ")"
            if not (base / target).exists():
                findings.append(
                    Finding(
                        file="",  # file name is unknown here (pure); caller fills it in
                        line=lineno,
                        found=target,  # clean target string, e.g. docs/nonexistent-file.md
                        expected=f"existing target under {base}",
                    )
                )
    return findings


def scan_identifiers(text: str, resolver: Callable[[str], bool]) -> list[Finding]:
    """Scan ``text`` for backticked identifiers the resolver rejects.

    Pure function: ``resolver(name) -> bool`` returns True when the symbol
    resolves (exists). The caller decides severity; this function only
    reports candidates that survive the exclusion filter AND are rejected
    by the resolver.

    The exclusion-set filter is applied INSIDE this function, BEFORE the
    resolver is consulted (contract pinned in tests/test_doc_consistency.py
    docstrings). Non-Python tokens — MCP tool names, CLI command names, env
    var names, ``AUTOMEDIA_*``, YAML keys from ``manifests/defaults.yaml``,
    workflow modes, validation scenario vocabulary, pytest markers, private
    names, SCREAMING_CASE constants, Python keywords, committed allowlist
    entries — never reach the resolver and never produce a finding. Only a
    candidate that survives the filter AND is rejected by the resolver
    yields one Finding per occurrence, ``line`` = 1-based source line.

    ``Finding.file`` stays ``""`` (pure function); the caller fills in the
    real path.
    """
    excluded = _build_exclusion_set()
    findings: list[Finding] = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        for match in _BACKTICKED_RE.finditer(line):
            candidate = match.group(1)
            if not _IDENTIFIER_RE.fullmatch(candidate):
                continue
            if candidate in excluded:
                continue
            if resolver(candidate):
                continue
            findings.append(
                Finding(
                    file="",
                    line=lineno,
                    found=candidate,
                    expected="a symbol resolvable against the automedia package "
                    "or an entry in scripts/doc-identifier-allowlist.txt",
                )
            )
    return findings


def scan_marker(text: str, marker: str) -> list[Finding]:
    """Scan ``text`` for an expected first-line marker (byte equality).

    Pure function: ``marker`` must equal the exact first line of ``text``.
    A mismatch — including a missing marker — yields exactly one Finding at
    ``line == 1``. ``Finding.file`` stays ``""``; the caller fills it in.
    """
    first_line = text.splitlines()[0] if text else ""
    if first_line == marker:
        return []
    return [
        Finding(
            file="",
            line=1,
            found=first_line,
            expected=f"first line == {marker!r}",
        )
    ]


# --------------------------------------------------------------------------- #
# Structural-claim checks (doc-update-audit-20261029 §5 blind spots):
# parameter tables, directory trees, CLI enumerations, skill lists.
# --------------------------------------------------------------------------- #

# ``| `tool_name` | param, param | description |`` — the MCP tools table shape
# (lives in docs/dev/agent-reference.md since ops(A1) moved it out of AGENTS.md).
_TOOL_ROW_RE: re.Pattern[str] = re.compile(r"^\|\s*`([A-Za-z_][A-Za-z0-9_]*)`\s*\|\s*([^|]*)\|")

# ``## `automedia <name>` `` — one section per CLI command in cli-reference.md.
_CLI_SECTION_RE: re.Pattern[str] = re.compile(r"^##\s+`automedia\s+([a-z][a-z0-9-]*)`\s*$")


def scan_tool_params(
    text: str,
    signatures: dict[str, list[str]],
    *,
    section_heading: str = "## 9.",
) -> list[Finding]:
    """Compare the MCP tools parameter table against real tool signatures.

    Pure function: ``signatures`` maps tool name -> its real parameter names in
    declaration order (``**kwargs`` rendered as ``**options``). The table is
    the most-read table in the repo and was silently wrong for 22 of 68 tools
    because the numeric gate only checks tool *membership*, never *parameters*.

    A row is a Finding when a real parameter is absent from the doc cell, or the
    doc cell names a parameter the tool does not accept. Order is not enforced —
    a reordered-but-complete cell is still correct documentation.
    """
    findings: list[Finding] = []
    lines = text.splitlines()
    start = next((i for i, line in enumerate(lines) if line.startswith(section_heading)), None)
    if start is None:
        return findings
    for offset, line in enumerate(lines[start + 1 :], start=start + 2):
        if line.startswith("## "):
            break
        match = _TOOL_ROW_RE.match(line)
        if match is None:
            continue
        name = match.group(1)
        actual = signatures.get(name)
        if actual is None:
            continue  # membership is the doc↔reality audit's job, not this one
        cell = match.group(2).strip()
        declared = (
            []
            if cell in ("—", "-", "", "—")
            else [part.strip().lstrip("*") for part in cell.split(",") if part.strip()]
        )
        missing = [p for p in actual if p.lstrip("*") not in declared]
        phantom = [p for p in declared if p not in {a.lstrip("*") for a in actual}]
        if missing or phantom:
            findings.append(
                Finding(
                    file="",
                    line=offset,
                    found=f"{name}: {cell or '—'}",
                    expected=(
                        "parameters match the real signature "
                        f"({', '.join(actual) if actual else '—'})"
                        + (f"; missing {missing}" if missing else "")
                        + (f"; not accepted {phantom}" if phantom else "")
                    ),
                )
            )
    return findings


def scan_module_tree(text: str, actual: set[str]) -> list[Finding]:
    """Compare a fenced ``src/automedia/`` tree against the real subpackages.

    Pure function: ``actual`` is the set of real directory names under
    ``src/automedia/``. Both directions are Findings — a phantom module sends
    an agent to a path that does not exist, and an omitted module hides a real
    subsystem (the audit's H3/H4: 5 modules missing, 1 phantom).

    Only the block nested directly under the ``automedia/`` line is compared;
    repo-root siblings (``docs/``, ``deploy/``, …) and parent levels are
    outside the contract. Depth comes from the 4-char tree indent, so a parent
    line is never mistaken for a child.
    """
    findings: list[Finding] = []
    lines = text.splitlines()
    anchor: int | None = None
    anchor_depth: int | None = None
    for index, line in enumerate(lines):
        stripped = line.split("#", 1)[0]
        if not stripped.rstrip().endswith("automedia/"):
            continue
        branch = re.search(r"[├└]──", stripped)
        anchor = index
        anchor_depth = len(stripped[: branch.start()]) // 4 + 1 if branch else None
        break
    if anchor is None:
        return findings

    rows: list[tuple[int, str]] = []
    for offset in range(anchor + 1, len(lines)):
        line = lines[offset]
        if line.startswith("```"):
            break
        stripped = line.split("#", 1)[0]
        branch = re.search(r"[├└]──", stripped)
        if branch is None:
            if stripped.strip():
                break
            continue
        rows.append((len(stripped[: branch.start()]) // 4, stripped[branch.end() :]))
    if not rows:
        return findings

    depth = anchor_depth if anchor_depth is not None else min(d for d, _ in rows)
    declared: dict[str, int] = {}
    for offset, (row_depth, body) in enumerate(rows, start=anchor + 2):
        if row_depth != depth:
            continue
        for token in re.findall(r"([a-z_][a-z0-9_]*)/", body):
            declared.setdefault(token, offset)
    if not declared:
        return findings
    for name, lineno in sorted(declared.items()):
        if name not in actual:
            findings.append(
                Finding(
                    file="",
                    line=lineno,
                    found=f"{name}/",
                    expected=f"a real subpackage of src/automedia/ ({len(actual)} exist)",
                )
            )
    findings.extend(
        Finding(
            file="",
            line=0,
            found=f"{name}/",
            expected="listed in the directory tree (it exists under src/automedia/)",
        )
        for name in sorted(actual - set(declared))
    )
    return findings


def scan_cli_sections(text: str, commands: set[str]) -> list[Finding]:
    """Compare ``## `automedia <cmd>` `` sections against real CLI commands.

    Pure function: ``commands`` is the derived top-level command set. A command
    with no section is undocumented (the audit's H8: `automedia mcp` had none);
    a section for a command that does not exist is a phantom. Sub-command
    enumerations inside a section are NOT checked here — those live in prose and
    are covered by scan_cli_enumerations.
    """
    findings: list[Finding] = []
    sections: dict[str, int] = {}
    for lineno, line in enumerate(text.splitlines(), start=1):
        match = _CLI_SECTION_RE.match(line)
        if match is not None:
            sections.setdefault(match.group(1), lineno)
    if not sections:
        return findings
    for name, lineno in sorted(sections.items()):
        if name not in commands:
            findings.append(
                Finding(
                    file="",
                    line=lineno,
                    found=f"automedia {name}",
                    expected=f"a real CLI command ({len(commands)} registered)",
                )
            )
    findings.extend(
        Finding(
            file="",
            line=0,
            found=f"automedia {name}",
            expected="its own `## `automedia <cmd>`` section in cli-reference.md",
        )
        for name in sorted(commands - set(sections))
    )
    return findings


def scan_cli_enumerations(
    text: str,
    subcommands: dict[str, set[str]],
    *,
    heading: str,
) -> list[Finding]:
    """Check that enumerated sub-command names in a table row really exist.

    Pure function: ``subcommands`` maps a group command -> its real sub-command
    names. Rows of the form ``| `automedia <group>` | ... (a, b, c) ... |`` are
    parsed, and any parenthesised identifier that is not a real sub-command is a
    Finding (the audit's H2: `account refresh` was documented but never existed).
    """
    findings: list[Finding] = []
    lines = text.splitlines()
    start = next((i for i, line in enumerate(lines) if line.startswith(heading)), None)
    if start is None:
        return findings
    row_re = re.compile(r"^\|\s*`automedia\s+([a-z][a-z0-9-]*)`\s*\|(.*)\|\s*$")
    for offset, line in enumerate(lines[start + 1 :], start=start + 2):
        if line.startswith("## "):
            break
        match = row_re.match(line)
        if match is None:
            continue
        group, rest = match.group(1), match.group(2)
        real = subcommands.get(group)
        if not real:
            continue
        for parenthesised in re.findall(r"\(([^)]*)\)", rest):
            for token in re.split(r"[,/]", parenthesised):
                token = token.strip().strip("`")
                if re.fullmatch(r"[a-z][a-z0-9-]*", token) and token not in real:
                    findings.append(
                        Finding(
                            file="",
                            line=offset,
                            found=f"automedia {group} {token}",
                            expected=f"a real sub-command (have: {', '.join(sorted(real))})",
                        )
                    )
    return findings


def scan_skill_list(text: str, actual: set[str], *, label: str) -> list[Finding]:
    """Compare a skill list against real skill files.

    Pure function: ``actual`` is the skill-name set derived from the directory
    (file stem, minus README). Both a stale name and an omitted skill are
    Findings (the audit's M1: two skills existed but were listed nowhere).

    Two shapes are accepted because both are used: names backticked inline on
    the ``- **label**:`` line itself (AGENTS.md), and names as a following
    ``- `name`: ...`` bullet list (agent-reference.md).
    """
    findings: list[Finding] = []
    lines = text.splitlines()
    start = next((i for i, line in enumerate(lines) if line.startswith(f"- **{label}")), None)
    if start is None:
        return findings
    declared: dict[str, int] = {}
    for match in re.finditer(r"`([a-z][a-z0-9-]*)`", lines[start]):
        declared.setdefault(match.group(1), start + 1)
    for offset, line in enumerate(lines[start + 1 :], start=start + 2):
        if line.startswith("- **") or line.startswith("## "):
            break
        match = re.match(r"^\s*-\s*`([a-z][a-z0-9-]*)`", line)
        if match is not None:
            declared.setdefault(match.group(1), offset)
    if not declared:
        return findings
    for name, lineno in sorted(declared.items()):
        if name not in actual:
            findings.append(
                Finding(
                    file="",
                    line=lineno,
                    found=name,
                    expected=f"a real {label} skill ({len(actual)} exist)",
                )
            )
    findings.extend(
        Finding(
            file="",
            line=0,
            found=name,
            expected=f"listed under **{label}** (the skill exists)",
        )
        for name in sorted(actual - set(declared))
    )
    return findings


def _read_allowlist() -> set[str]:
    """Read the committed allowlist file (one name per line, ``#`` comments).

    Missing or unreadable file = empty set (the exclusion set must be
    complete on its own; the allowlist is only for residual false positives).
    """
    try:
        lines = _ALLOWLIST_FILE.read_text(encoding="utf-8").splitlines()
    except OSError:
        return set()
    return {line.strip() for line in lines if line.strip() and not line.lstrip().startswith("#")}


def _add_yaml_keys(excluded: set[str]) -> None:
    """Add every key from ``manifests/defaults.yaml`` to ``excluded``.

    Config keys are vocabulary, not Python symbols.  YAML is an optional
    dependency of the script's runtime (the audit already imports it
    transitively), so a missing import degrades to no-op rather than crash.
    """
    try:
        import yaml  # type: ignore[import-untyped]
    except ImportError:
        return
    path = REPO_ROOT / "src" / "automedia" / "manifests" / "defaults.yaml"
    if not path.is_file():
        return
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}

    def _walk(mapping: dict) -> None:
        for key, value in mapping.items():
            excluded.add(key)
            if isinstance(value, dict):
                _walk(value)

    if isinstance(data, dict):
        _walk(data)


def _add_validation_vocabulary(excluded: set[str]) -> None:
    """Add the agent-tester validation scenario vocabulary to ``excluded``.

    AGENTS.md §11 documents the validation framework's schema keywords
    (scenario/step/expect fields) and run-record statuses.  These are
    declarative metadata keys, not Python symbols — they must never reach
    the resolver.  Derived from the schema dataclasses + status constants so
    the set tracks the code, not the docs.
    """
    try:
        from automedia.validation import diff as _diff
        from automedia.validation import schema as _schema
    except ImportError:
        return
    for model in (_schema.Scenario, _schema.Step, _schema.Expect):
        excluded.update(field for field in model.__dataclass_fields__)
    excluded.update(getattr(_diff, "STATUSES", ()))
    excluded.update(getattr(_schema, "STEP_KINDS", ()))  # tool/cli/file — step kinds


@functools.lru_cache(maxsize=1)
def _build_exclusion_set() -> frozenset[str]:
    """The bounded-scope exclusion set for ``scan_identifiers``.

    Everything here is code-derived — never hand-maintained drift. Sources:

    * MCP tool names + CLI command names from ``doc_reality_audit()``
      (declared-tools / declared-commands — the audit's authoritative lists).
    * Workflow / pipeline mode names from ``automedia.pipelines.runner``.
    * YAML keys from ``automedia/manifests/defaults.yaml`` (top-level and
      nested keys are configuration vocabulary, not Python symbols).
    * Env var names: ``AUTOMEDIA_*`` occurrences in the scanned docs, the
      ``.env.example`` file, and the bare ``AUTOMEDIA_`` prefix itself.
    * Validation scenario vocabulary from ``automedia.validation.schema``
      (Scenario/Step/Expect dataclass fields) and ``...diff.STATUSES``
      (passed/failed/unconfigured/recovered/partial-pass) — AGENTS.md §11
      documents these keywords, they are not Python symbols.
    * pytest markers (registered in tests/conftest.py) + ``pytest`` itself.
    * Python keywords (``None``, ``in``, …) — never resolvable as symbols.
    * Private names (``_leading`` / ``__dunder__``) — documented as
      implementation detail, intentionally not part of the public surface.
    * SCREAMING_CASE names (``LICENSE``, ``AUTOMEDIA_*``) — constants or
      file names, not Python symbols.
    * The pinned non-Python tokens ``deepseek``, ``expect``, ``failure_mode``
      (canonical provider / scenario keyword / gate attribute — contract
      pinned in tests/test_doc_consistency.py).
    * Committed allowlist entries.
    """
    audit = doc_reality_audit()
    excluded: set[str] = set(audit["mcp_tools"]["declared"])
    excluded.update(audit["cli_commands"]["declared"])

    from automedia.pipelines.runner import VALID_MODES

    excluded.update(VALID_MODES)

    # MCP surface vocabulary: the three meta tools advertised by the default
    # ``workflow`` surface and the accepted ``AUTOMEDIA_MCP_SURFACE`` values.
    # Code-derived from ``automedia.mcp.surface`` so the docs can name them
    # without tripping the resolver.
    from automedia.mcp.surface import META_TOOL_NAMES, SURFACE_MODE_VALUES

    excluded.update(META_TOOL_NAMES)
    excluded.update(SURFACE_MODE_VALUES)

    _add_yaml_keys(excluded)

    env_names: set[str] = set()
    for rel in (
        *_DEFAULT_DOC_FILES,
        "docs/user/cli-reference.md",
        "docs/user/mcp-setup.md",
        "docs/user/api-reference.md",
    ):
        path = REPO_ROOT / rel
        if path.is_file():
            env_names.update(_ENV_VAR_RE.findall(path.read_text(encoding="utf-8")))
    env_file = REPO_ROOT / ".env.example"
    if env_file.is_file():
        env_names.update(_ENV_VAR_RE.findall(env_file.read_text(encoding="utf-8")))
    excluded.update(env_names)
    excluded.add("AUTOMEDIA_")  # the bare prefix is vocabulary, not a symbol

    excluded.update(keyword.kwlist)

    _add_validation_vocabulary(excluded)

    excluded.update(("pytest", "e2e", "redline", "slow", "smoke", "cruel", "tmp_path"))

    # The plan's canonical non-Python tokens, pinned by
    # tests/test_doc_consistency.py: scenario keyword / gate attribute /
    # provider name.  Not in defaults.yaml (grep confirmed), so explicit.
    excluded.update(("deepseek", "expect", "failure_mode"))

    # Everything else can be re-derived cheaply and is covered by the
    # resolver; private/dunder and SCREAMING_CASE names are always excluded.
    for name in _BACKTICKED_RE.findall(
        " ".join(
            p.read_text(encoding="utf-8")
            for p in (
                REPO_ROOT / "AGENTS.md",
                REPO_ROOT / "README.md",
                REPO_ROOT / "docs" / "index.md",
            )
            if p.is_file()
        )
    ):
        if _IDENTIFIER_RE.fullmatch(name) and (name.startswith("_") or name == name.upper()):
            excluded.add(name)

    excluded.update(_read_allowlist())
    return frozenset(excluded)


@functools.lru_cache(maxsize=1)
def _package_symbols() -> frozenset[str]:
    """Every module-level symbol defined in the ``automedia`` package.

    AST-based: walks ``src/automedia/**/*.py`` and collects function/class
    definitions plus assignments at module level.  A backticked identifier
    that names one of these symbols is a REAL reference (the class/function
    exists), even when it is not re-exported at the package top level
    (``BaseGate``, ``app``, …).  Cached; resolution errors are swallowed
    only here, at the boundary, never converted into findings.
    """
    import ast

    symbols: set[str] = set()
    src = REPO_ROOT / "src" / "automedia"
    if not src.is_dir():
        return frozenset()
    for path in src.rglob("*.py"):
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except (OSError, SyntaxError, UnicodeDecodeError):
            continue
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                symbols.add(node.name)
            elif isinstance(node, (ast.Assign, ast.AnnAssign)):
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                for target in targets:
                    if isinstance(target, ast.Name):
                        symbols.add(target.id)
    return frozenset(symbols)


def _resolver(name: str) -> bool:
    """Resolve ``name`` against the ``automedia`` package.

    Tries ``automedia.<name>`` as a module import, then an attribute walk on
    the ``automedia`` package, then the AST symbol table of the whole
    ``src/automedia/`` tree.  A candidate that fails all three is a resolver
    False — a genuine stale reference.  Import errors are never swallowed
    into findings.
    """
    try:
        importlib.import_module(f"automedia.{name}")
        return True
    except ImportError:
        pass
    try:
        import automedia

        if hasattr(automedia, name):
            return True
    except Exception:  # noqa: S110 — resolver boundary; never a finding
        pass
    return name in _package_symbols()


def _print_findings(findings: list[Finding], file_label: str) -> None:
    """Print findings as ``file:line: ...``; return nothing (mutates only stdout)."""
    for finding in findings:
        print(f"{file_label}:{finding.line}: '{finding.found}' expected {finding.expected}")


def _run_doc_reality_audit() -> tuple[list[str], list[str]]:
    """Run the W3-T8 doc↔reality audit; lines split blocking vs informational.

    Blocking = findings with severity high/medium (every real drift class);
    informational = low findings (the permanent refuted-allegation note).
    See the module docstring for the pinned severity policy.
    """
    audit = doc_reality_audit()
    findings = audit.get("findings") or []
    blocking: list[str] = []
    informational: list[str] = []
    for finding in findings:
        line = (
            f"  [{finding['severity']}] {finding['doc']}: '{finding['claim']}' "
            f"— reality: {finding['reality']} (fix: {finding['recommendation']})"
        )
        (blocking if finding["severity"] != "low" else informational).append(line)
    return blocking, informational


# ---------------------------------------------------------------------------
# Agent governance layer (ops A13; guideline 02 §6.2 C1/C3/C4/C5/C7 + A10).
# Deterministic, non-LLM checks over the files the governance SOP landed.
# C6 (generated doc-inventory drift) stays the separate doc_inventory.py
# --check CI step. All functions here are pure (text -> findings) so the
# existing test style in tests/test_doc_consistency.py applies.
# ---------------------------------------------------------------------------

_ROLE_FILES = ("coder.md", "maintainer.md", "tester.md", "user.md")
_ROLE_DIR = Path(".agents") / "roles"
# Five handoff-contract elements (guideline 02 §3: Done / return format /
# tool sources / task boundary / stop-and-escalate). Each heading must carry
# non-empty content — a heading-only section must not pass (C4 anti-gap).
_ROLE_ELEMENTS = (
    "## Done",
    "## 返回格式",
    "## 工具与来源指引",
    "## 任务边界与禁止触碰",
    "## Stop & Escalate",
)
_ROLE_MAX_LINES = 30
_AGENTS_MAX_LINES = 200
_SCOPE_MAX_LINES = 15  # directory-level AGENTS.md (A10: describe places only)

# Markdown files this SOP landed or touches (C1 path references + C5 placeholder
# residue). ci.yml is deliberately NOT in the C5 set: GitHub Actions `${{ }}`
# expressions are workflow syntax, not SOP placeholder residue.
_GOVERNANCE_MD_FILES = (
    "AGENTS.md",
    ".agents/roles/coder.md",
    ".agents/roles/maintainer.md",
    ".agents/roles/tester.md",
    ".agents/roles/user.md",
    ".agents/expectations/INDEX.md",
    ".agents/expectations/checkpoints.md",
    ".specify/memory/constitution.md",
    "docs/dev/DEBT.md",
    "docs/dev/agent-reference.md",
)

# Path-like backtick token: repo-relative path characters only, must contain
# a slash, must not carry template suffixes like ``@<version>``.
_PATH_TOKEN_RE = re.compile(r"^[A-Za-z0-9_./-]+$")


def scan_role_contract(text: str, filename: str) -> list[Finding]:
    """C4: each role contract has all five elements with non-empty content.

    Pure function. A heading-only section (title present, body empty) fails —
    that is the "有标题无内容" gap class the guideline calls out explicitly.
    Also enforces the ≤30-line contract budget.
    """
    findings: list[Finding] = []
    lines = text.splitlines()
    if len(lines) > _ROLE_MAX_LINES:
        findings.append(Finding(filename, 0, f"{len(lines)} lines", f"<= {_ROLE_MAX_LINES} lines"))
    total = len(lines)
    for element in _ROLE_ELEMENTS:
        start = next((i for i, ln in enumerate(lines) if ln.startswith(element)), None)
        if start is None:
            findings.append(Finding(filename, 0, "missing", f"{element} section"))
            continue
        body_start = start + 1
        body_end = next(
            (i for i in range(body_start, total) if lines[i].startswith("## ")),
            total,
        )
        body = "\n".join(lines[body_start:body_end]).strip()
        if not body:
            findings.append(
                Finding(
                    filename,
                    start + 1,
                    f"{element} heading without content",
                    "non-empty content under the heading",
                )
            )
    return findings


def scan_placeholders(text: str, filename: str) -> list[Finding]:
    """C5: no ``{{placeholder}}`` residue in backfilled governance files.

    Pure function. The SOP backfills every ``{{...}}`` before landing; a
    leftover pair means an unbackfilled artifact reached the repo. The empty
    literal ``{{}}`` is exempt — the docs use it to describe this very rule.
    """
    findings: list[Finding] = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        for match in re.finditer(r"\{\{([^}]*)\}\}", line):
            if match.group(1).strip():
                snippet = line.strip()[:60]
                findings.append(Finding(filename, lineno, snippet, "no {{placeholder}} residue"))
    return findings


def scan_path_references(
    text: str, filename: str, base: Path, tracked: frozenset[str]
) -> list[Finding]:
    """C1 (governance extension): backtick path-like references must resolve.

    Pure function over a file's text. ``tracked`` is the repo's git-tracked
    path set (``git ls-files``) — membership there is PLATFORM-DETERMINISTIC;
    a filesystem ``exists()`` check once let an untracked local ``.automedia/``
    dir turn a Windows run green while CI (no such dir) failed. Tokens:

    - path charset, contains a slash, no spaces, no ``@``/template suffixes;
    - skipped: fenced code blocks (``` toggles) — usage examples, not refs;
    - skipped: absolute (``/...``) and dot-relative (``./...``) — runtime paths;
    - skipped: single-segment tokens (``config/``, ``.automedia/``) — runtime
      or illustrative bare-dir names, not repo file references.

    ``automedia/...`` module-rooted tokens match under ``src/``; directory
    tokens (trailing slash) match when any tracked path starts with them.
    """
    findings: list[Finding] = []
    in_fence = False
    for lineno, line in enumerate(text.splitlines(), start=1):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for token in re.findall(r"`([^`]+)`", line):
            token = token.strip()
            if not token or "/" not in token or "@" in token or " " in token:
                continue
            if token.startswith(("/", "./")):
                continue
            if not _PATH_TOKEN_RE.match(token):
                continue
            segments = token.rstrip("/").split("/")
            if len(segments) < 2:
                continue  # bare-dir mention (``config/``, ``.automedia/``), not a ref
            candidates = (token, f"src/{token}", f"src/automedia/{token}")
            if token.endswith("/"):
                resolved = any(
                    any(path.startswith(candidate) for path in tracked) for candidate in candidates
                )
            else:
                resolved = any(candidate in tracked for candidate in candidates)
            if not resolved:
                findings.append(
                    Finding(filename, lineno, token, "referenced path must exist (tracked)")
                )
    return findings


def scan_scope_file(text: str, filename: str) -> list[Finding]:
    """A10/C: a directory-level AGENTS.md is a ≤15-line scope file."""
    findings: list[Finding] = []
    count = len(text.splitlines())
    if count > _SCOPE_MAX_LINES:
        findings.append(
            Finding(filename, 0, f"{count} lines", f"<= {_SCOPE_MAX_LINES} lines (scope file)")
        )
    if "## 返回格式" in text or (".agents/roles/" in text and "先读" in text):
        # role-file markers leaking into a scope file (describe places, never roles)
        findings.append(
            Finding(
                filename,
                0,
                "role-contract marker in scope file",
                "scope files describe places, never roles",
            )
        )
    return findings


def scan_expectations_index(text: str, index_rel: str, scenario_count: int) -> list[Finding]:
    """C7 (Owner D3 adaptation): INDEX stays consistent with scenarios/.

    Pure function. The INDEX is pointer-only; this checks (a) the scenario
    count claim matches the derived library size (stale-claim guard, same
    family as test_baseline_count.py), and (b) the declared pointer targets
    exist.
    """
    findings: list[Finding] = []
    if f"{scenario_count} 场景" not in text:
        findings.append(
            Finding(
                index_rel,
                0,
                f"missing '{scenario_count} 场景' claim",
                "INDEX scenario-count claim must match the derived library size",
            )
        )
    declared = re.findall(r"`([A-Za-z0-9_./-]+/?)`", text)
    for token in declared:
        if "/" not in token:
            continue
        candidate = REPO_ROOT / token
        if not candidate.exists():
            findings.append(Finding(index_rel, 0, token, "INDEX pointer target must exist"))
    if "checkpoints.md" not in text:
        findings.append(
            Finding(
                index_rel,
                0,
                "missing checkpoints.md reference",
                "INDEX must reference checkpoints.md",
            )
        )
    return findings


def run_agent_governance_checks(scenario_count: int) -> list[Finding]:
    """Wire the governance scans over the real repo tree; returns findings."""
    findings: list[Finding] = []
    git_exe = shutil.which("git")
    tracked: frozenset[str] = frozenset()
    if git_exe is not None:
        proc = subprocess.run(  # noqa: S603 — fixed argv, no shell, no user input
            [git_exe, "-C", str(REPO_ROOT), "ls-files"],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        if proc.returncode == 0:
            tracked = frozenset(proc.stdout.splitlines())

    # C3: root AGENTS.md line budget (test_doc_authority pins the same bound).
    agents_path = REPO_ROOT / "AGENTS.md"
    if agents_path.is_file():
        agents_lines = len(agents_path.read_text(encoding="utf-8").splitlines())
        if agents_lines > _AGENTS_MAX_LINES:
            findings.append(
                Finding(
                    "AGENTS.md",
                    0,
                    f"{agents_lines} lines",
                    f"<= {_AGENTS_MAX_LINES} lines",
                )
            )
    else:
        findings.append(Finding("AGENTS.md", 0, "missing", "root AGENTS.md must exist"))

    # C4: the four role contracts.
    for role in _ROLE_FILES:
        rel = str(_ROLE_DIR / role)
        path = REPO_ROOT / rel
        if not path.is_file():
            findings.append(Finding(rel, 0, "missing", f"role contract {rel} must exist"))
            continue
        findings.extend(scan_role_contract(path.read_text(encoding="utf-8"), rel))

    # C5 + C1 over the governance markdown set.
    for rel in _GOVERNANCE_MD_FILES:
        path = REPO_ROOT / rel
        if not path.is_file():
            findings.append(Finding(rel, 0, "missing", f"governance file {rel} must exist"))
            continue
        text = path.read_text(encoding="utf-8")
        findings.extend(scan_placeholders(text, rel))  # C5
        findings.extend(scan_path_references(text, rel, REPO_ROOT, tracked))  # C1

    # C7: expectations INDEX vs the derived scenario library (Owner D3).
    index_rel = ".agents/expectations/INDEX.md"
    index_path = REPO_ROOT / index_rel
    if index_path.is_file():
        findings.extend(
            scan_expectations_index(
                index_path.read_text(encoding="utf-8"), index_rel, scenario_count
            )
        )
    else:
        findings.append(Finding(index_rel, 0, "missing", f"{index_rel} must exist (D3)"))

    # A10: directory-level AGENTS.md scope files (tracked only; never the root).
    # Derive from the same platform-deterministic ``tracked`` set as C1, never a
    # filesystem walk: an ``rglob("AGENTS.md")`` once picked up an ignored local
    # ``.venv/`` third-party file and failed the gate locally while CI (no
    # ``.venv``) stayed green on the same commit.
    if not tracked:
        print("A10 skipped: no git tracking info")
    else:
        for rel in sorted(tracked):
            if rel == "AGENTS.md" or not rel.endswith("/AGENTS.md"):
                continue
            path = REPO_ROOT / rel
            if not path.is_file():
                continue
            findings.extend(scan_scope_file(path.read_text(encoding="utf-8"), rel))

    return findings


def main(argv: Sequence[str] | None = None) -> int:
    """Run the consistency check; return 0 when all checks pass, 1 otherwise."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check-user-docs",
        action="store_true",
        help=(
            "Also scan docs/user/cli-reference.md, docs/user/mcp-setup.md and "
            "docs/user/api-reference.md (NOT scanned by default — known limitation)."
        ),
    )
    args = parser.parse_args(list(argv) if argv is not None else None)

    tool_count = _count_mcp_tools()
    command_count = _count_cli_commands()
    scenario_count = _count_scenarios()
    stats = compute_repo_stats()
    print(
        f"Derived counts: {tool_count} MCP tools, {command_count} CLI commands, "
        f"{scenario_count} scenarios"
    )
    print(
        f"Derived sizes: {stats['core_loc']:,} core LOC / {stats['core_files']} files, "
        f"{stats['total_loc']:,} total LOC / {stats['total_files']} files, "
        f"{stats['test_functions']:,} test functions / {stats['test_files']} files, "
        f"{stats['tracked_files']:,} tracked files"
    )

    files = list(_DEFAULT_DOC_FILES)
    if args.check_user_docs:
        files.extend(_USER_DOC_FILES)

    all_findings: list[Finding] = []
    for rel in files:
        path = REPO_ROOT / rel
        if not path.exists():
            print(f"WARNING: {rel} not found — skipped")
            continue
        for finding in _scan_file(path, tool_count, command_count, scenario_count):
            print(f"{finding.file}:{finding.line}: '{finding.found}' expected {finding.expected}")
            all_findings.append(finding)
        # Size claims ride the SAME loop: a stale "640+ Python files" is a
        # numeric claim of the same family, and one doc step is the pinned
        # layering decision (see SIZE_OK above).
        for finding in scan_size_claims(path.read_text(encoding="utf-8"), stats):
            print(f"{finding.file}:{finding.line}: '{finding.found}' expected {finding.expected}")
            all_findings.append(finding)

    # MCP table membership, PER FILE: the doc↔reality audit checks the UNION
    # of agent-reference + README.md table names, so one file can silently omit a
    # tool the other documents.  Each agent-facing table must independently
    # document every registered tool (source-derived from server.py).
    # (ops(A1) 2026-11-08: the MCP table moved from AGENTS.md §9 to
    # docs/dev/agent-reference.md — the membership guard follows the table.)
    registered_tools = set(doc_reality_audit()["mcp_tools"]["declared"])
    for rel in ("docs/dev/agent-reference.md", "README.md"):
        path = REPO_ROOT / rel
        if not path.is_file():
            continue
        documented_tools, _documented_cmds = _documented_names(path.read_text(encoding="utf-8"))
        for name in sorted(registered_tools - documented_tools):
            print(
                f"{rel}: MCP tool table omits '{name}' — expected all "
                f"{len(registered_tools)} registered tools"
            )
            all_findings.append(
                Finding(
                    file=rel,
                    line=0,
                    found=name,
                    expected=f"all {len(registered_tools)} registered MCP tools in {rel}",
                )
            )

    # Link check: AGENTS.md only (its table-driven docs/ references are the
    # contract; README links are overwhelmingly external/anchored and the
    # README is regenerated manually — AGENTS.md is the agent-facing source).
    agents_path = REPO_ROOT / "AGENTS.md"
    if agents_path.is_file():
        for finding in scan_links(agents_path.read_text(encoding="utf-8"), REPO_ROOT):
            print(f"AGENTS.md:{finding.line}: link '{finding.found}' expected {finding.expected}")
            all_findings.append(finding)

    # Identifier check: AGENTS.md + README.md + docs/index.md. Resolver
    # rejections are gate-failing (a stale symbol reference in agent-facing
    # docs). Non-Python tokens never reach the resolver (exclusion set).
    for rel in ("AGENTS.md", "README.md", "docs/index.md"):
        path = REPO_ROOT / rel
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        for finding in scan_identifiers(text, _resolver):
            print(f"{rel}:{finding.line}: '{finding.found}' expected {finding.expected}")
            all_findings.append(finding)

    # Marker check: the committed docs/dev/doc-inventory.md must carry the exact
    # AUTO-GENERATED marker on its first line (plan item 1c/3).
    inventory_path = REPO_ROOT / "docs" / "dev" / "doc-inventory.md"
    if inventory_path.is_file():
        for finding in scan_marker(inventory_path.read_text(encoding="utf-8"), _INVENTORY_MARKER):
            print(
                f"docs/dev/doc-inventory.md:{finding.line}: '{finding.found}' "
                f"expected {finding.expected}"
            )
            all_findings.append(finding)

    # Structural claims: the four classes the 2026-10-29 audit found unguarded.
    # Tool PARAMETERS (not just names) in the MCP tools table — ops(A1) moved
    # that table from AGENTS.md §9 to docs/dev/agent-reference.md, so the two
    # table-bound scans follow it there; the skill lists stay in AGENTS.md §12.
    agent_ref_path = REPO_ROOT / "docs" / "dev" / "agent-reference.md"
    agent_ref_text = agent_ref_path.read_text(encoding="utf-8") if agent_ref_path.is_file() else ""
    agents_text = agents_path.read_text(encoding="utf-8") if agents_path.is_file() else ""
    if agent_ref_text:
        for finding in scan_tool_params(
            agent_ref_text,
            _tool_param_signatures(),
            section_heading="## MCP Tools Quick Reference",
        ):
            print(
                f"agent-reference.md:{finding.line}: '{finding.found}' expected {finding.expected}"
            )
            all_findings.append(finding)
        for finding in scan_cli_enumerations(
            agent_ref_text, _cli_subcommands(), heading="## CLI Commands Quick Reference"
        ):
            print(
                f"agent-reference.md:{finding.line}: '{finding.found}' expected {finding.expected}"
            )
            all_findings.append(finding)
    if agents_text:
        for label, directory in (
            ("Maintainer skills", ".opencode/skills"),
            ("User-facing skills", "docs/skills"),
        ):
            for finding in scan_skill_list(agents_text, _skill_names(directory), label=label):
                print(f"AGENTS.md:{finding.line}: '{finding.found}' expected {finding.expected}")
                all_findings.append(finding)

    # Agent governance layer (ops A13): C1/C3/C4/C5/C7 + A10 scope budgets.
    # Deterministic checks over the files the governance SOP landed; failures
    # gate CI exactly like the numeric-claim findings above.
    governance_findings = run_agent_governance_checks(scenario_count)
    for finding in governance_findings:
        print(f"{finding.file}:{finding.line}: '{finding.found}' expected {finding.expected}")
    all_findings.extend(governance_findings)

    # Directory tree: both AGENTS.md §3 and the agent-reference full tree.
    actual_subpackages = _package_subpackages()
    for rel in ("AGENTS.md", "docs/dev/agent-reference.md"):
        path = REPO_ROOT / rel
        if not path.is_file():
            continue
        for finding in scan_module_tree(path.read_text(encoding="utf-8"), actual_subpackages):
            print(f"{rel}:{finding.line}: '{finding.found}' expected {finding.expected}")
            all_findings.append(finding)

    # CLI sections: every command documented, no section for a phantom command.
    cli_ref_path = REPO_ROOT / "docs" / "user" / "cli-reference.md"
    if cli_ref_path.is_file():
        cli_text = cli_ref_path.read_text(encoding="utf-8")
        for finding in scan_cli_sections(cli_text, set(_cli_subcommands())):
            print(
                f"docs/user/cli-reference.md:{finding.line}: '{finding.found}' "
                f"expected {finding.expected}"
            )
            all_findings.append(finding)
        for finding in scan_cli_enumerations(
            cli_text, _cli_subcommands(), heading="## Commands Overview"
        ):
            print(
                f"docs/user/cli-reference.md:{finding.line}: '{finding.found}' "
                f"expected {finding.expected}"
            )
            all_findings.append(finding)

    blocking, informational = _run_doc_reality_audit()
    for line in informational:
        print(f"{line}  [informational]")
    for line in blocking:
        print(line)
    if all_findings or blocking:
        total = len(all_findings) + len(blocking)
        print(
            f"\nFAIL: {len(all_findings)} stale doc finding(s) + "
            f"{len(blocking)} blocking doc↔reality finding(s) = {total}"
        )
        return 1
    print("\nOK: all doc numeric claims match derived counts; doc↔reality audit clean")
    return 0


if __name__ == "__main__":
    sys.exit(main())
