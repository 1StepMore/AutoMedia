"""Regression tests for #813: a failed demo run must fail closed.

``run_full_pipeline`` reports an invalid mode by returning
``status="failed"`` instead of raising, so ``demo`` used to print
"Demo complete.", write ``DEMO.md`` and exit 0 anyway. These tests pin the
contract: only ``success`` / ``awaiting_review`` count as a completed demo.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from typer.testing import CliRunner

from automedia.cli.app import app

runner = CliRunner()

# The sandbox env vars ``demo`` sets for the duration of a run.
_DEMO_ENV_KEYS = ("AUTOMEDIA_FAKE_LLM", "AUTOMEDIA_CONFIG_DIR", "AUTOMEDIA_PROJECTS_DIR")


def _demo_env() -> dict[str, str | None]:
    return {key: os.environ.get(key) for key in _DEMO_ENV_KEYS}


@pytest.fixture()
def demo_sandbox(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Redirect the demo output into tmp and isolate the overlay."""
    import automedia.cli.commands.demo as demo_mod

    base = tmp_path / "demo"
    monkeypatch.setattr(
        demo_mod,
        "_demo_dirs",
        lambda: (base / "config", base / "projects"),
    )
    monkeypatch.setenv("AUTOMEDIA_DOTENV_PATH", str(tmp_path / "empty.env"))
    # make sure ambient credentials can't leak into the demo run
    monkeypatch.delenv("AUTOMEDIA_LLM_API_KEY", raising=False)
    # Isolate the sandbox env: monkeypatch records the original values and
    # restores them after the test, so nothing leaks between tests either way.
    for key in _DEMO_ENV_KEYS:
        monkeypatch.delenv(key, raising=False)
    return base


class TestIssue813DemoFailsClosed:
    def test_failed_run_exits_nonzero_and_writes_no_marker(self, demo_sandbox: Path) -> None:
        before = _demo_env()
        result = runner.invoke(app, ["demo", "--mode", "bogus_mode"])

        assert result.exit_code != 0, result.output
        assert "Demo complete" not in result.output
        # the error explains which mode failed and with what status
        assert "bogus_mode" in result.output
        assert "failed" in result.output
        # a failed run must leave the process env exactly as it found it
        assert _demo_env() == before, "failed demo run leaked the sandbox env"

        projects = demo_sandbox / "projects"
        assert list(projects.rglob("DEMO.md")) == [], "failed run wrote the completion marker"

    def test_raised_exception_also_restores_env(
        self, demo_sandbox: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import automedia

        def boom(*args: object, **kwargs: object) -> None:
            raise RuntimeError("boom")

        monkeypatch.setattr(automedia, "run_full_pipeline", boom)
        before = _demo_env()

        result = runner.invoke(app, ["demo"])

        assert result.exit_code != 0, result.output
        assert "Demo run failed" in result.output
        assert _demo_env() == before, "failed demo run leaked the sandbox env"

    def test_successful_run_still_writes_marker_inside_project(self, demo_sandbox: Path) -> None:
        result = runner.invoke(app, ["demo", "--mode", "text_with_cover"])

        assert result.exit_code == 0, result.output
        assert "Demo complete" in result.output

        projects = demo_sandbox / "projects"
        info_files = list(projects.glob("*/00_project_info.json"))
        assert info_files, "no project info produced"
        project_dir = info_files[0].parent
        assert (project_dir / "DEMO.md").is_file()
        # the marker never lands at the projects root
        assert not (projects / "DEMO.md").exists()
