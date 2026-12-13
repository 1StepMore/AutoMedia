"""AutoMedia CLI — main Typer application."""

from __future__ import annotations

import sys
from collections.abc import Sequence
from typing import Any, ClassVar

import click
import typer
from typer.core import TyperGroup

try:
    # typer >= 0.12 vendors click as typer._click; its exceptions are not
    # subclasses of the externally installed click's, so the handler must
    # catch the same family the command actually raises.
    from typer._click import exceptions as _click_exceptions
except ImportError:  # typer < 0.12 uses the external click
    from click import exceptions as _click_exceptions  # type: ignore[no-redef]
from typer.main import (
    get_command as _typer_get_command,
)
from typer.main import (
    get_command_from_info as _get_cmd_from_info,
)
from typer.models import CommandInfo

from automedia._version import __version__

# ---------------------------------------------------------------------------
# Lazy-loading Click group — defers module imports until command dispatch
# ---------------------------------------------------------------------------


class LazyTyperGroup(TyperGroup):
    """Click Group that defers module imports until command dispatch.

    Sub-command modules are registered with static help text so that
    ``--help`` renders instantly.  The actual ``typer.Typer`` instance
    (or callback function) is imported only when the subcommand is
    invoked.
    """

    _lazy_sub_apps: ClassVar[dict[str, tuple[str, str, str]]] = {}
    _lazy_fns: ClassVar[dict[str, tuple[str, str, str]]] = {}

    # ------------------------------------------------------------------
    # Registration helpers (class-level, called at import time)
    # ------------------------------------------------------------------

    @classmethod
    def register_sub_app(
        cls,
        name: str,
        module_path: str,
        attr_name: str = "app",
        help_text: str = "",
    ) -> None:
        """Register a ``typer.Typer`` sub-app for lazy loading."""
        cls._lazy_sub_apps[name] = (module_path, attr_name, help_text)

    @classmethod
    def register_fn(
        cls,
        name: str,
        module_path: str,
        attr_name: str,
        help_text: str = "",
    ) -> None:
        """Register a standalone Typer-annotated function for lazy loading."""
        cls._lazy_fns[name] = (module_path, attr_name, help_text)

    # ------------------------------------------------------------------
    # Resolution helpers
    # ------------------------------------------------------------------

    def _resolve_sub_app(self, cmd_name: str) -> click.Command | None:
        entry = self._lazy_sub_apps.get(cmd_name)
        if entry is None:
            return None
        import importlib

        mod = importlib.import_module(entry[0])
        app = getattr(mod, entry[1])
        cmd = _typer_get_command(app)
        # Rendered name must equal the invocation name: typer may resolve a
        # group whose ``.name`` is empty, or collapse a single-command sub-app
        # to a command named after its only verb (e.g. ``discover`` for ``mcp``).
        # Filing it under ``cmd_name`` alone would leave blank/phantom rows in
        # the rendered help (#696).
        cmd.name = cmd_name
        self.add_command(cmd, name=cmd_name)
        return cmd  # type: ignore[return-value]  # typer's vendored click Command vs external click.Command

    def _resolve_fn(self, cmd_name: str) -> click.Command | None:
        entry = self._lazy_fns.get(cmd_name)
        if entry is None:
            return None
        import importlib

        mod = importlib.import_module(entry[0])
        fn = getattr(mod, entry[1])
        cmd_info = CommandInfo(
            name=cmd_name,
            callback=fn,
            help=entry[2] or None,
        )
        cmd = _get_cmd_from_info(
            cmd_info,
            pretty_exceptions_short=True,
            rich_markup_mode=None,
        )
        self.add_command(cmd, name=cmd_name)
        return cmd  # type: ignore[return-value]  # typer's vendored click Command vs external click.Command

    # ------------------------------------------------------------------
    # Click overrides
    # ------------------------------------------------------------------

    def get_command(  # type: ignore[override]  # vendored typer click vs external click stubs
        self,
        ctx: click.Context,  # type: ignore[override]  # vendored typer click Context vs external click Context
        cmd_name: str,
    ) -> click.Command | None:
        # Already-resolved commands take priority.
        cmd = super().get_command(ctx, cmd_name)  # type: ignore[arg-type]  # vendored typer click Context
        if cmd is not None:
            return cmd  # type: ignore[return-value]  # vendored typer click Command
        cmd = self._resolve_sub_app(cmd_name)  # type: ignore[assignment]  # vendored typer click Command
        if cmd is not None:
            return cmd
        cmd = self._resolve_fn(cmd_name)  # type: ignore[assignment]  # vendored typer click Command
        if cmd is not None:
            return cmd
        return None

    def main(
        self,
        args: Sequence[str] | None = None,
        prog_name: str | None = None,
        complete_var: str | None = None,
        standalone_mode: bool = True,
        windows_expand_args: bool = True,
        **extra: Any,  # noqa: ANN401  # click's main() forwards arbitrary context kwargs
    ) -> Any:  # noqa: ANN401  # mirrors click's main() return type
        """Run the CLI, adding a JSON envelope to click's usage errors.

        In ``--json`` mode a parse error (unknown flag, bad value, ...) would
        otherwise be stderr text only, leaving an agent with no machine-readable
        answer.  Click's original text is still shown on stderr; the envelope
        goes to stdout.  Non-JSON invocations are delegated untouched, so
        their output is byte-identical to before.
        """
        # Imported here rather than at module scope on purpose:
        # `automedia.cli.output` pulls in structlog, and
        # `tests/test_lazy_logging.py` pins that importing the CLI must NOT
        # load structlog (lazy-import contract, #473).
        from automedia.cli.output import (
            AUTOMEDIA_ERROR,
            AUTOMEDIA_USAGE_ERROR,
            output_error_json,
        )

        raw_args = list(sys.argv[1:] if args is None else args)
        if not standalone_mode or "--json" not in raw_args:
            return super().main(
                args, prog_name, complete_var, standalone_mode, windows_expand_args, **extra
            )
        try:
            rv = super().main(args, prog_name, complete_var, False, windows_expand_args, **extra)
        except _click_exceptions.UsageError as exc:
            output_error_json(
                exc.format_message(),
                code=getattr(exc, "error_code", None) or AUTOMEDIA_USAGE_ERROR,
                hint=getattr(exc, "error_hint", None) or "run 'automedia --help' for usage",
            )
            exc.show()
            raise SystemExit(exc.exit_code) from exc
        except _click_exceptions.ClickException as exc:
            output_error_json(exc.format_message(), code=AUTOMEDIA_ERROR)
            exc.show()
            raise SystemExit(exc.exit_code) from exc
        except _click_exceptions.Abort as exc:
            typer.echo("Aborted!", err=True)
            raise SystemExit(1) from exc
        # With standalone_mode off click returns ``ctx.exit`` codes instead of
        # raising, so re-raise them: CliRunner reads SystemExit, not the return
        # value, as the process exit code.
        if isinstance(rv, int) and rv != 0:
            raise SystemExit(rv)
        return rv

    def list_commands(self, ctx: click.Context) -> list[str]:  # type: ignore[override]  # vendored typer click Context
        resolved = set(self.commands.keys())
        lazy_apps = [n for n in self._lazy_sub_apps if n not in resolved]
        lazy_fns = [n for n in self._lazy_fns if n not in resolved]
        return lazy_apps + lazy_fns + super().list_commands(ctx)  # type: ignore[arg-type]  # vendored typer click Context

    def format_commands(  # type: ignore[override]  # vendored typer click vs external click stubs
        self,
        ctx: click.Context,  # type: ignore[override]  # vendored typer click Context
        formatter: click.HelpFormatter,  # type: ignore[override]  # vendored typer click HelpFormatter
    ) -> None:
        """Format commands without importing lazy modules."""
        rows: list[tuple[str, str]] = []
        resolved = set(self.commands.keys())

        for sub_name in self.commands:
            cmd = self.commands[sub_name]
            help_str = cmd.short_help or cmd.help or ""
            rows.append((cmd.name or sub_name, help_str))

        for name, (*_, help_text) in sorted(self._lazy_sub_apps.items()):
            if name not in resolved:
                rows.append((name, help_text))

        for name, (*_, help_text) in sorted(self._lazy_fns.items()):
            if name not in resolved:
                rows.append((name, help_text))

        if rows:
            with formatter.section("Commands"):
                formatter.write_dl(rows)


# ---------------------------------------------------------------------------
# Register all sub-commands lazily
# ---------------------------------------------------------------------------

LazyTyperGroup.register_sub_app(
    "account",
    "automedia.cli.commands.account",
    help_text="Manage platform accounts (connect, list, health, disconnect).",
)
LazyTyperGroup.register_sub_app(
    "adapter",
    "automedia.cli.commands.adapter",
    help_text="Manage platform adapters.",
)
LazyTyperGroup.register_sub_app(
    "cron",
    "automedia.cli.commands.cron",
    help_text="Execute scheduled cron jobs + pipeline runs.",
)
LazyTyperGroup.register_sub_app(
    "demo",
    "automedia.cli.commands.demo",
    help_text="Produce a complete sample project with zero credentials.",
)
LazyTyperGroup.register_sub_app(
    "hitl",
    "automedia.cli.commands.hitl",
    help_text="Human-in-the-loop review operations.",
)
LazyTyperGroup.register_sub_app(
    "ui",
    "automedia.cli.commands.ui",
    help_text="Minimal local web UI (loopback only).",
)
LazyTyperGroup.register_sub_app(
    "mcp",
    "automedia.cli.commands.mcp",
    help_text="MCP server management.",
)
LazyTyperGroup.register_sub_app(
    "omni",
    "automedia.cli.commands.omni",
    help_text="Omni Triad operations (ingest, localize, format-output).",
)
LazyTyperGroup.register_fn(
    "effects",
    "automedia.effects.cli",
    "effects_cmd",
    help_text="Compute content analytics for a project.",
)
LazyTyperGroup.register_sub_app(
    "onboard",
    "automedia.cli.commands.onboard",
    help_text="Onboarding wizard.",
)
LazyTyperGroup.register_sub_app(
    "pool",
    "automedia.cli.commands.pool",
    help_text="Topic pool management (list, add, score).",
)
LazyTyperGroup.register_sub_app(
    "projects",
    "automedia.cli.commands.projects",
    help_text="List and manage production projects.",
)
LazyTyperGroup.register_sub_app(
    "pipeline",
    "automedia.cli.commands.pipeline",
    help_text="Pipeline DAG export and state inspection.",
)

LazyTyperGroup.register_fn(
    "archive",
    "automedia.cli.commands.archive",
    "archive_cmd",
    help_text="Archive a project. Requires --force unless published.",
)
LazyTyperGroup.register_fn(
    "doctor",
    "automedia.cli.commands.doctor",
    "doctor_cmd",
    help_text="Check system dependencies and environment health.",
)
LazyTyperGroup.register_fn(
    "history",
    "automedia.cli.commands.history_cmd",
    "history_cmd",
    help_text="Show pipeline execution history for a project.",
)
LazyTyperGroup.register_fn(
    "init",
    "automedia.cli.commands.init_cmd",
    "init_cmd",
    help_text="Initialize AutoMedia configuration.",
)
LazyTyperGroup.register_fn(
    "rollback",
    "automedia.cli.commands.rollback",
    "rollback_cmd",
    help_text="Roll back a project: archive it and revert status to draft.",
)
LazyTyperGroup.register_fn(
    "run",
    "automedia.cli.commands.run",
    "run_cmd",
    help_text="Execute the full AutoMedia production pipeline.",
)
LazyTyperGroup.register_fn(
    "distribute",
    "automedia.cli.commands.distribute",
    "distribute_cmd",
    help_text="Run D-gates to prepare project content for distribution platforms.",
)
LazyTyperGroup.register_sub_app(
    "validate",
    "automedia.cli.commands.validate",
    help_text=(
        "Run the agent-tester validation suite (list, run, report, diff, coverage, matrix, sign)."
    ),
)


# ---------------------------------------------------------------------------
# Main Typer application
# ---------------------------------------------------------------------------

app = typer.Typer(
    name="automedia",
    cls=LazyTyperGroup,
    help="AutoMedia — automated media production pipeline.",
    no_args_is_help=True,
    epilog=(
        f"AutoMedia v{__version__} — automated media production pipeline. "
        "Documentation: https://github.com/1StepMore/AutoMedia"
    ),
)


def _version_callback(value: bool) -> None:
    """Print version and exit."""
    if value:
        typer.echo(__version__)
        raise typer.Exit()


@app.callback()
def main(
    ctx: typer.Context,
    version: bool = typer.Option(
        False,
        "--version",
        help="Show the AutoMedia version and exit.",
        callback=_version_callback,
        is_eager=True,
    ),
    json_flag: bool = typer.Option(
        False,
        "--json",
        help="Output in JSON format (machine-readable).",
    ),
) -> None:
    """AutoMedia CLI — automated media production pipeline."""
    ctx.obj = {"version": version, "json": json_flag}
