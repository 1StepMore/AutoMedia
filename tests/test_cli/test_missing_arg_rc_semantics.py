"""Exit-code semantics for "missing required argument" CLI failures.

Usage errors (the user did not supply a required argument) must exit with
rc=2, distinct from rc=1 which is reserved for environment/data failures
(same verdict as AutoInfo#1051). Covers the two bare invocations flagged in
the alignment audit:

- ``automedia cron run``            → rc=2
- ``automedia pipeline export-dag`` → rc=2

Environment/data failures must NOT be affected (they stay rc=1), and the
``--json`` error envelope shape must not change.
"""

from __future__ import annotations

import json

from typer.testing import CliRunner

from automedia.cli.app import app

runner = CliRunner()

CRON_USAGE_MSG = "Provide a job name or --due."
EXPORT_DAG_USAGE_MSG = "Specify --mode <name> or --all."


class TestCronRunMissingArg:
    def test_cron_run_bare_exits_2(self) -> None:
        """``automedia cron run`` with no job name and no --due exits 2."""
        result = runner.invoke(app, ["cron", "run"])
        assert result.exit_code == 2, result.output
        assert CRON_USAGE_MSG in result.output

    def test_cron_run_bare_json_envelope_unchanged(self) -> None:
        """--json mode keeps the ``{"status": "error", "error": ...}`` envelope."""
        result = runner.invoke(app, ["--json", "cron", "run"])
        assert result.exit_code == 2, result.output
        payload = json.loads(result.output)
        assert payload["status"] == "error"
        assert CRON_USAGE_MSG in payload["error"]

    def test_cron_run_unknown_job_still_exits_1(self) -> None:
        """Unknown job name is a data error, not a usage error — stays rc=1."""
        result = runner.invoke(app, ["cron", "run", "nonexistent-job"])
        assert result.exit_code == 1, result.output


class TestPipelineExportDagMissingArg:
    def test_export_dag_bare_exits_2(self) -> None:
        """``automedia pipeline export-dag`` with neither --mode nor --all exits 2."""
        result = runner.invoke(app, ["pipeline", "export-dag"])
        assert result.exit_code == 2, result.output
        assert EXPORT_DAG_USAGE_MSG in result.output

    def test_export_dag_bare_json_mode_keeps_plain_stderr(self) -> None:
        """--json mode behavior is unchanged: plain message on stderr (this
        path never used the error envelope — pre-existing, not touched here)."""
        result = runner.invoke(app, ["--json", "pipeline", "export-dag"])
        assert result.exit_code == 2, result.output
        assert EXPORT_DAG_USAGE_MSG in result.output
