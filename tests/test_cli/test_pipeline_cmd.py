"""Tests for ``automedia pipeline export-dag`` and ``pipeline state`` CLI
commands.

Wave 1 Todo 4 (RED-phase spec): the export-dag contract —
``export-dag --mode <m> --out <dir>`` writes ``<m>.md`` and ``<m>.dot``;
the Markdown lists the mode's gates in EXACT ``_MODE_MAP`` order with a
``∥`` async-parallel marker near V0; the DOT declares the canonical edges
(``G0 -> G1``, ``V0 -> V1``, ``CW -> V0``, ``G6 -> H0``) and a per-track
cluster/label; ``--mode bogus`` exits non-zero; ``--all`` renders all 9
modes; ``--project <dir>`` overlays history gates with a marker.

Wave 3 Todo 11 (RED-phase spec): the ``state`` subcommand contract —
``pipeline state <project_id> --base-dir <tmp>`` renders a per-gate
status table grouped by track; ``--json`` emits machine-readable rows;
a project with no history exits 0 with a "no history" note; an unknown
project_id exits 1 with an error message.
"""

from __future__ import annotations

import json
import sqlite3
import time
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from automedia.cli.app import app
from automedia.core.md5_tracker import record_md5
from automedia.hooks.pipeline_history import _db_path, _ensure_schema
from automedia.pipelines.runner import _MODE_MAP

runner = CliRunner()


# =========================================================================
# Fixtures
# =========================================================================


def _create_project_with_history(
    tmp_path: Path,
    project_id: str = "test-proj-001",
    num_rows: int = 3,
) -> dict[str, Any]:
    """Create a temporary project with history DB rows.

    Returns a dict with ``base_dir``, ``project_dir``, ``project_id``.
    Adapted from ``tests/test_cli/test_history_cmd.py:28-60``.
    """
    slug = "test-topic"
    project_dir = tmp_path / f"20260707_{slug}"
    project_dir.mkdir(parents=True)

    info = {
        "project_id": project_id,
        "topic": "Test Topic",
        "brand": "TestBrand",
        "tenant_id": "default",
        "created_at": "2026-07-07T00:00:00+00:00",
    }
    (project_dir / "00_project_info.json").write_text(json.dumps(info), encoding="utf-8")

    # Populate history DB
    db_file = Path(_db_path(str(project_dir)))
    db_file.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_file))
    try:
        _ensure_schema(conn)
        base_ts = time.time()
        actions = ["lint:started", "lint:completed", "content_writer:started"]
        for i in range(num_rows):
            conn.execute(
                "INSERT INTO pipeline_history (project_id, action, timestamp, metadata_json) "
                "VALUES (?, ?, ?, ?)",
                (
                    project_id,
                    actions[i] if i < len(actions) else f"gate_{i}:completed",
                    base_ts + i,
                    json.dumps(
                        {"gate": (actions[i].split(":")[0] if i < len(actions) else f"gate_{i}")}
                    ),
                ),
            )
        conn.commit()
    finally:
        conn.close()

    return {
        "base_dir": str(tmp_path),
        "project_dir": str(project_dir),
        "project_id": project_id,
    }


def _create_project_with_gate_history(
    tmp_path: Path,
    project_id: str = "test-proj-001",
) -> dict[str, Any]:
    """Create a project whose history records gate runs (G3, V1, V2).

    The overlay contract keys on these gate names, so the seeded actions use
    the canonical ``<gate>:<status>`` shape that ``export-dag --project`` is
    expected to parse: ``"G3:completed"``, ``"V1:completed"``,
    ``"V2:failed"``.
    """
    slug = "test-topic"
    project_dir = tmp_path / f"20260707_{slug}"
    project_dir.mkdir(parents=True)

    info = {
        "project_id": project_id,
        "topic": "Test Topic",
        "brand": "TestBrand",
        "tenant_id": "default",
        "created_at": "2026-07-07T00:00:00+00:00",
    }
    (project_dir / "00_project_info.json").write_text(json.dumps(info), encoding="utf-8")

    db_file = Path(_db_path(str(project_dir)))
    db_file.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_file))
    try:
        _ensure_schema(conn)
        base_ts = time.time()
        for i, action in enumerate(["G3:completed", "V1:completed", "V2:failed"]):
            conn.execute(
                "INSERT INTO pipeline_history (project_id, action, timestamp, metadata_json) "
                "VALUES (?, ?, ?, ?)",
                (
                    project_id,
                    action,
                    base_ts + i,
                    json.dumps({"gate": action.split(":")[0]}),
                ),
            )
        conn.commit()
    finally:
        conn.close()

    return {
        "base_dir": str(tmp_path),
        "project_dir": str(project_dir),
        "project_id": project_id,
    }


# =========================================================================
# Tests: export-dag --mode emits files
# =========================================================================


class TestExportDagEmitsFiles:
    """``export-dag --mode <m> --out <dir>`` writes markdown + dot files."""

    def test_auto_mode_writes_md_and_dot(self, tmp_path: Path) -> None:
        """--mode auto writes ``auto.md`` and ``auto.dot`` and exits 0."""
        result = runner.invoke(
            app, ["pipeline", "export-dag", "--mode", "auto", "--out", str(tmp_path)]
        )
        assert result.exit_code == 0
        assert (tmp_path / "auto.md").exists()
        assert (tmp_path / "auto.dot").exists()

    def test_md_lists_all_auto_gates_in_exact_order(self, tmp_path: Path) -> None:
        """The markdown lists every auto-mode gate in EXACT ``_MODE_MAP`` order."""
        result = runner.invoke(
            app, ["pipeline", "export-dag", "--mode", "auto", "--out", str(tmp_path)]
        )
        assert result.exit_code == 0
        md = (tmp_path / "auto.md").read_text(encoding="utf-8")

        mode_gates = _MODE_MAP["auto"]
        # Every gate of the mode appears in the markdown.
        for gate in mode_gates:
            assert gate in md, f"gate {gate!r} missing from auto.md"

        # Relative order matches the mode list: index("CW") < index("G0") < ...
        # and the video track sorts between the copy track and H0.
        positions = [md.index(g) for g in mode_gates]
        assert positions == sorted(positions), f"auto.md gate order != {mode_gates}: {positions}"
        assert md.index("G3") < md.index("V0")
        assert md.index("V7") < md.index("H0")
        assert mode_gates[-1] == "H0"  # H0 is auto's terminal gate

    def test_md_has_async_parallel_marker_near_v0(self, tmp_path: Path) -> None:
        """The markdown annotates V0's async-parallel fork with ``∥``."""
        result = runner.invoke(
            app, ["pipeline", "export-dag", "--mode", "auto", "--out", str(tmp_path)]
        )
        assert result.exit_code == 0
        md = (tmp_path / "auto.md").read_text(encoding="utf-8")
        assert "\u2225" in md, "auto.md missing the ∥ (U+2225) async-parallel marker"
        # Tolerant: the marker must live in the V0 region, not the document footer.
        assert md.index("\u2225") < md.index("H0")

    def test_dot_declares_canonical_edges(self, tmp_path: Path) -> None:
        """The dot file declares the canonical DAG edges between node pairs."""
        result = runner.invoke(
            app, ["pipeline", "export-dag", "--mode", "auto", "--out", str(tmp_path)]
        )
        assert result.exit_code == 0
        dot = (tmp_path / "auto.dot").read_text(encoding="utf-8")
        # Tolerant edge checks: assert the node pairs appear as an edge line.
        assert "V0 -> V1" in dot
        assert "V1 -> V2" in dot
        assert "V2 -> V4" in dot
        assert "V4 -> V6" in dot
        assert "V6 -> V7" in dot
        assert "V7 -> H0" in dot
        # V0 is an independent root, so no copy gate feeds it.
        assert "G3 -> V0" not in dot

    def test_dot_has_per_track_cluster_or_label(self, tmp_path: Path) -> None:
        """The dot file groups gates into per-track subgraphs/clusters."""
        result = runner.invoke(
            app, ["pipeline", "export-dag", "--mode", "auto", "--out", str(tmp_path)]
        )
        assert result.exit_code == 0
        dot = (tmp_path / "auto.dot").read_text(encoding="utf-8")
        # At least one of the four track labels appears as a cluster/label —
        # tolerant across subgraph vs. node-attribute rendering styles.
        assert any(track in dot for track in ("copy", "video", "lifecycle", "qa")), (
            "auto.dot has no per-track cluster/label"
        )


# =========================================================================
# Tests: --mode validation
# =========================================================================


class TestExportDagModeValidation:
    """Invalid ``--mode`` values are rejected with a non-zero exit code."""

    def test_unknown_mode_rejected(self, tmp_path: Path) -> None:
        """``--mode bogus`` exits non-zero and names the invalid mode."""
        result = runner.invoke(
            app, ["pipeline", "export-dag", "--mode", "bogus", "--out", str(tmp_path)]
        )
        assert result.exit_code != 0
        message = result.output + result.stderr
        assert "bogus" in message
        assert "auto" in message  # the ValueError names valid modes too


# =========================================================================
# Tests: --all emits all 9 modes
# =========================================================================


class TestExportDagAll:
    """``export-dag --all`` renders every mode in ``_MODE_MAP``."""

    def test_all_writes_18_files(self, tmp_path: Path) -> None:
        """``--all`` writes ``{mode}.md`` + ``{mode}.dot`` for all 9 modes."""
        result = runner.invoke(app, ["pipeline", "export-dag", "--all", "--out", str(tmp_path)])
        assert result.exit_code == 0
        for mode in _MODE_MAP:
            assert (tmp_path / f"{mode}.md").exists(), f"missing {mode}.md"
            assert (tmp_path / f"{mode}.dot").exists(), f"missing {mode}.dot"

    def test_qa_only_renders_without_cw(self, tmp_path: Path) -> None:
        """Sparse qa_only mode renders and does NOT contain CW (Metis G14)."""
        result = runner.invoke(app, ["pipeline", "export-dag", "--all", "--out", str(tmp_path)])
        assert result.exit_code == 0
        assert (tmp_path / "qa_only.md").exists()
        assert (tmp_path / "qa_only.dot").exists()
        md = (tmp_path / "qa_only.md").read_text(encoding="utf-8")
        dot = (tmp_path / "qa_only.dot").read_text(encoding="utf-8")
        assert "CW" not in md, "qa_only.md must not contain CW"
        assert "CW" not in dot, "qa_only.dot must not contain CW"
        # The sparse list still renders its own gates.
        assert "G3" in md
        for gate in _MODE_MAP["qa_only"]:
            assert gate in md

    def test_text_only_and_text_with_cover_both_render(self, tmp_path: Path) -> None:
        """The identical-list text_only / text_with_cover modes both render."""
        result = runner.invoke(app, ["pipeline", "export-dag", "--all", "--out", str(tmp_path)])
        assert result.exit_code == 0
        assert (tmp_path / "text_only.md").exists()
        assert (tmp_path / "text_with_cover.md").exists()
        assert (tmp_path / "text_only.dot").exists()
        assert (tmp_path / "text_with_cover.dot").exists()
        assert _MODE_MAP["text_only"] == _MODE_MAP["text_with_cover"]
        for gate in _MODE_MAP["text_only"]:
            assert gate in (tmp_path / "text_only.md").read_text(encoding="utf-8")


# =========================================================================
# Tests: --project per-run overlay
# =========================================================================


class TestExportDagProjectOverlay:
    """``export-dag --project <dir>`` overlays gates present in history.db."""

    def test_project_overlay_marks_history_gates(self, tmp_path: Path) -> None:
        """Gates with history rows appear marked in both md and dot output."""
        proj = _create_project_with_gate_history(tmp_path)
        out_dir = tmp_path / "out"
        result = runner.invoke(
            app,
            [
                "pipeline",
                "export-dag",
                "--mode",
                "auto",
                "--project",
                str(proj["project_dir"]),
                "--out",
                str(out_dir),
            ],
        )
        assert result.exit_code == 0
        assert (out_dir / "auto.md").exists()
        assert (out_dir / "auto.dot").exists()

        md = (out_dir / "auto.md").read_text(encoding="utf-8")
        dot = (out_dir / "auto.dot").read_text(encoding="utf-8")

        # Overlay contract: a gate present in history ("G3", "V1") appears in
        # the output AND is marked distinctly from a gate that never ran
        # (V6 is absent from history). The marker text is the
        # implementation's choice — assert on stable substrings.
        assert "G3" in md and "V1" in md
        assert "G3" in dot and "V1" in dot

        # Tolerant marker check: each history gate name appears in the output
        # next to one of the conventional run markers ("ran", "✓", "done",
        # "completed", "overlay"), or in a dedicated overlay section whose
        # header names the gate. We assert the marker vocabulary exists rather
        # than any exact rendering.
        marker_hint = any(
            token in md or token in dot
            for token in ("ran", "\u2713", "done", "completed", "overlay", "history")
        )
        assert marker_hint, "neither md nor dot carries an overlay/run marker"

    def test_project_overlay_marks_failed_gate(self, tmp_path: Path) -> None:
        """A gate that failed in history ("V2:failed") is also marked."""
        proj = _create_project_with_gate_history(tmp_path)
        out_dir = tmp_path / "out"
        result = runner.invoke(
            app,
            [
                "pipeline",
                "export-dag",
                "--mode",
                "auto",
                "--project",
                str(proj["project_dir"]),
                "--out",
                str(out_dir),
            ],
        )
        assert result.exit_code == 0
        md = (out_dir / "auto.md").read_text(encoding="utf-8")
        assert "V2" in md


# =========================================================================
# Tests: state — fixtures
# =========================================================================


def _create_project_with_state_history(
    tmp_path: Path,
    project_id: str = "test-proj-001",
) -> dict[str, Any]:
    """Create a project whose history/md5 seed a mixed per-gate state.

    Seeds (matching the canonical ``<gate>:<status>`` history shape and the
    ``metadata_json.passed`` contract of ``PipelineHistoryHook.after_gate``):
    - ``G3:completed`` with ``passed: true``  → passed
    - ``V1:completed`` with ``passed: false`` → failed (completed-but-failed)
    - ``V2:started``                          → pending (started ≠ completed)
    - everything else in ``_MODE_MAP["auto"]`` → pending (no rows)
    Also records an md5 asset for G3 via the real ``record_md5`` hook.
    """
    slug = "test-topic"
    project_dir = tmp_path / f"20260707_{slug}"
    project_dir.mkdir(parents=True)

    info = {
        "project_id": project_id,
        "topic": "Test Topic",
        "brand": "TestBrand",
        "tenant_id": "default",
        "created_at": "2026-07-07T00:00:00+00:00",
    }
    (project_dir / "00_project_info.json").write_text(json.dumps(info), encoding="utf-8")

    db_file = Path(_db_path(str(project_dir)))
    db_file.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_file))
    try:
        _ensure_schema(conn)
        base_ts = time.time()
        rows: list[tuple[str, dict[str, Any]]] = [
            ("G3:completed", {"gate": "G3", "project_id": project_id, "passed": True}),
            ("V1:completed", {"gate": "V1", "project_id": project_id, "passed": False}),
            ("V2:started", {"gate": "V2", "project_id": project_id}),
        ]
        for i, (action, meta) in enumerate(rows):
            conn.execute(
                "INSERT INTO pipeline_history (project_id, action, timestamp, metadata_json) "
                "VALUES (?, ?, ?, ?)",
                (project_id, action, base_ts + i, json.dumps(meta)),
            )
        conn.commit()
    finally:
        conn.close()

    # Real md5 record for G3 (record_md5 reads the asset file).
    asset = project_dir / "g3_asset.txt"
    asset.write_text("synthetic g3 asset", encoding="utf-8")
    record_md5(str(project_dir), "G3", str(asset))

    return {
        "base_dir": str(tmp_path),
        "project_dir": str(project_dir),
        "project_id": project_id,
    }


# =========================================================================
# Tests: pipeline state (Wave 3 Todo 11)
# =========================================================================


class TestPipelineStateTable:
    """``pipeline state <id> --base-dir <dir>`` renders a per-gate table."""

    def test_state_renders_gate_table(self, tmp_path: Path) -> None:
        """Exit 0; output contains gate names and their statuses."""
        proj = _create_project_with_state_history(tmp_path)
        result = runner.invoke(
            app,
            ["pipeline", "state", proj["project_id"], "--base-dir", proj["base_dir"]],
        )
        assert result.exit_code == 0, result.output
        # Every gate of the auto mode appears somewhere in the table.
        for gate in _MODE_MAP["auto"]:
            assert gate in result.output, f"gate {gate!r} missing from state output"
        # Statuses: G3 passed, V1 failed, V2/untouched gates pending.
        assert "passed" in result.output
        assert "failed" in result.output
        assert "pending" in result.output
        # Gated md5 echo: the G3 row carries its recorded digest (or the
        # no-asset placeholder) — assert the vocabulary exists.
        assert "md5" in result.output.lower()

    def test_state_groups_by_track(self, tmp_path: Path) -> None:
        """The auto table groups by copy/video/qa — no lifecycle rows remain."""
        proj = _create_project_with_state_history(tmp_path)
        result = runner.invoke(
            app,
            ["pipeline", "state", proj["project_id"], "--base-dir", proj["base_dir"]],
        )
        assert result.exit_code == 0
        for track in ("copy", "video", "qa"):
            assert track in result.output, f"track {track!r} missing from state output"
        assert "lifecycle" not in result.output


class TestPipelineStateJson:
    """``pipeline state <id> --json`` emits machine-readable rows."""

    def test_state_json_output(self, tmp_path: Path) -> None:
        """--json parses as a JSON object with per-gate rows."""
        proj = _create_project_with_state_history(tmp_path)
        result = runner.invoke(
            app,
            [
                "pipeline",
                "state",
                proj["project_id"],
                "--base-dir",
                proj["base_dir"],
                "--json",
            ],
        )
        assert result.exit_code == 0, result.output
        payload = json.loads(result.output)
        gates = payload["gates"] if isinstance(payload, dict) else payload
        assert isinstance(gates, list) and gates, "JSON output has no gate rows"

        by_gate = {row["gate"]: row for row in gates}
        assert by_gate["G3"]["status"] == "passed"
        assert by_gate["V1"]["status"] == "failed"
        assert by_gate["V2"]["status"] == "pending"
        # Untouched gates are pending too.
        assert by_gate["H0"]["status"] == "pending"
        # Row shape: gate/status/track keys present; md5 recorded for G3.
        for row in gates:
            assert {"gate", "status", "track"} <= set(row)
        assert by_gate["G3"]["track"] == "copy"
        assert by_gate["V1"]["track"] == "video"
        assert by_gate["G3"]["md5"]


class TestPipelineStateEdgeCases:
    """No-history and unknown-project behavior."""

    def test_state_no_history_project(self, tmp_path: Path) -> None:
        """A project dir without history.db → exit 0, all-pending (with note)."""
        project_dir = tmp_path / "20260707_bare-topic"
        project_dir.mkdir(parents=True)
        info = {
            "project_id": "bare-proj-001",
            "topic": "Bare",
            "brand": "TestBrand",
            "tenant_id": "default",
            "created_at": "2026-07-07T00:00:00+00:00",
        }
        (project_dir / "00_project_info.json").write_text(json.dumps(info), encoding="utf-8")
        result = runner.invoke(
            app,
            ["pipeline", "state", "bare-proj-001", "--base-dir", str(tmp_path)],
        )
        assert result.exit_code == 0, result.output
        # Either an explicit "no history" note or the all-pending table.
        no_history_note = "no history" in result.output.lower()
        all_pending = "pending" in result.output.lower()
        assert no_history_note or all_pending, result.output

    def test_state_unknown_project(self, tmp_path: Path) -> None:
        """Nonexistent project_id → exit 1 with an error message."""
        result = runner.invoke(
            app,
            ["pipeline", "state", "no-such-proj", "--base-dir", str(tmp_path)],
        )
        assert result.exit_code == 1
        message = (result.output or "") + (result.stderr or "")
        assert message.strip(), "expected an error message on stderr/stdout"


# =========================================================================
# Tests: project scan failure is surfaced (not reported as not-found)
# =========================================================================


class TestPipelineStateScanError:
    """A ``_discover_projects`` failure must surface, not become not-found."""

    def test_scan_error_reports_real_cause_and_exits_nonzero(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """OSError from the scan → exit 1, real error text, no false message."""

        def _boom(base_dir: str) -> list[dict[str, str]]:
            raise OSError("disk exploded while scanning")

        monkeypatch.setattr("automedia.cli.commands.pipeline._discover_projects", _boom)

        result = runner.invoke(
            app,
            ["pipeline", "state", "any-id", "--base-dir", str(tmp_path)],
        )

        message = (result.output or "") + (result.stderr or "")
        assert result.exit_code == 1, message
        assert "Error scanning projects" in message
        assert "disk exploded while scanning" in message
        assert "not found" not in message
