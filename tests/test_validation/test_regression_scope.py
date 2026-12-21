"""Regression-scoped validation runs (Phase B3, issue #861).

The acceptance line is the pinned regression set plus the retained clusters,
so ``run_validation_suite_async(..., regression_only=True)`` runs only
``scenario.regression`` scenarios and marks the record accordingly.  The
default record shape is unchanged.  All fixtures are synthetic (Red Line 4).
"""

from __future__ import annotations

import asyncio
import re
import shutil
from pathlib import Path

import pytest
from typer.testing import CliRunner

from automedia.cli.app import app
from automedia.validation.engine import run_validation_suite_async

runner = CliRunner()

_ANSI_ESCAPE = re.compile(r"\x1b\[[0-9;]*m")
_BOX_GLYPH = re.compile(r"[│╭╮╰╯─]")

STANDARDS_FIXTURE = (
    Path(__file__).resolve().parents[1]
    / "fixtures"
    / "synth"
    / "standards"
    / "standards_fixture.md"
)

_REGRESSION_SCENARIO = """\
name: regression-pinned
description: A passing synthetic regression scenario.
intent: Prove the suite can be scoped to pinned regressions.
user_level: L0
category: baseline
requires_env: []
regression: true
regression_issue: "#1"
steps:
  - name: echo prints ok
    kind: cli
    check: echo prints the word ok
    standard: founder-expectations.F02
    command: echo ok
    timeout_seconds: 30
    expect:
      exit_code: 0
      stdout_has: ["ok"]
"""

_PLAIN_SCENARIO = """\
name: regression-plain
description: A passing synthetic non-regression scenario.
intent: Prove a non-pinned scenario is excluded from the regression scope.
user_level: L0
category: baseline
requires_env: []
steps:
  - name: echo prints ok
    kind: cli
    check: echo prints the word ok
    standard: founder-expectations.F02
    command: echo ok
    timeout_seconds: 30
    expect:
      exit_code: 0
      stdout_has: ["ok"]
"""


def _flat(output: str) -> str:
    """Strip ANSI/box glyphs and collapse whitespace so wrapped errors match."""
    text = _ANSI_ESCAPE.sub("", output)
    text = _BOX_GLYPH.sub(" ", text)
    return " ".join(text.split())


def _scenario_names(record: dict[str, object]) -> list[str]:
    rows = record["scenarios"]
    assert isinstance(rows, list)
    return [str(row["scenario"]) for row in rows if isinstance(row, dict)]


@pytest.fixture()
def scenarios_dir(tmp_path: Path) -> Path:
    library = tmp_path / "scenarios"
    library.mkdir()
    shutil.copy2(STANDARDS_FIXTURE, library / "STANDARDS.md")
    (library / "pinned.yaml").write_text(_REGRESSION_SCENARIO, encoding="utf-8")
    (library / "plain.yaml").write_text(_PLAIN_SCENARIO, encoding="utf-8")
    return library


def test_regression_only_runs_only_pinned_scenarios(scenarios_dir: Path, tmp_path: Path) -> None:
    record = asyncio.run(
        run_validation_suite_async(
            None,
            scenarios_dir,
            runs_root=tmp_path / "runs",
            save=False,
            regression_only=True,
        )
    )
    assert record["regression_only"] is True
    assert record["regression_count"] == 1
    assert _scenario_names(record) == ["regression-pinned"]


def test_default_suite_keeps_full_library_and_record_shape(
    scenarios_dir: Path, tmp_path: Path
) -> None:
    record = asyncio.run(
        run_validation_suite_async(None, scenarios_dir, runs_root=tmp_path / "runs", save=False)
    )
    assert set(_scenario_names(record)) == {"regression-pinned", "regression-plain"}
    assert "regression_only" not in record
    assert "regression_count" not in record


def test_cli_regression_without_all_is_usage_error(tmp_path: Path) -> None:
    result = runner.invoke(
        app, ["validate", "run", "--regression", "--runs-root", str(tmp_path / "runs")]
    )
    assert result.exit_code == 2
    assert "--regression requires --all" in _flat(result.output)


def test_cli_run_help_lists_regression_option() -> None:
    # Wide, plain output: Typer/Rich clips or wraps the option table at a
    # narrow terminal width, which made the raw substring check flaky in CI.
    result = runner.invoke(
        app,
        ["validate", "run", "--help"],
        env={"COLUMNS": "200", "NO_COLOR": "1"},
    )
    assert result.exit_code == 0
    assert "--regression" in _flat(result.output)
