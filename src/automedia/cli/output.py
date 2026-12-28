"""Shared JSON output helpers for the AutoMedia CLI.

Provides :class:`OutputMode`, :func:`get_output_mode`, :func:`output_json`,
and :func:`output_error_json` so every command can branch on the ``--json``
flag without duplicating serialization logic.
"""

from __future__ import annotations

import json
from enum import Enum
from typing import Any

import structlog
import typer

try:
    # typer >= 0.12 vendors click as typer._click — uses its own context
    # stack that is separate from the externally installed click package.
    from typer._click.globals import get_current_context
except ImportError:
    # typer < 0.12 — click is an external dependency; context stack is
    # shared between typer and the externally installed click package.
    from click import get_current_context  # type: ignore[no-redef]

logger = structlog.get_logger()

# Stable machine-readable error codes carried by the JSON error envelope.
# Agents branch on ``code`` instead of substring-matching ``error``.
AUTOMEDIA_ERROR = "AUTOMEDIA_ERROR"
AUTOMEDIA_CONFIG_MISSING = "AUTOMEDIA_CONFIG_MISSING"
AUTOMEDIA_CREDENTIALS_MISSING = "AUTOMEDIA_CREDENTIALS_MISSING"
AUTOMEDIA_UNKNOWN_PLATFORM = "AUTOMEDIA_UNKNOWN_PLATFORM"
AUTOMEDIA_USAGE_ERROR = "AUTOMEDIA_USAGE_ERROR"

# §1.6 error contract: every known code carries a non-empty fix hint and a
# retryability flag so agent callers can act without parsing free text.
_DEFAULT_FIX_HINT = "Check the error message, fix the underlying issue, then retry"

FIX_HINTS: dict[str, str] = {
    AUTOMEDIA_ERROR: "Check the error message and logs, fix the issue, then retry",
    AUTOMEDIA_CONFIG_MISSING: "Run 'automedia init' to create the configuration",
    AUTOMEDIA_CREDENTIALS_MISSING: (
        "Configure an API key in model_config.yaml or set AUTOMEDIA_LLM_API_KEY"
    ),
    AUTOMEDIA_UNKNOWN_PLATFORM: "Run 'automedia platforms' to list supported platforms",
    AUTOMEDIA_USAGE_ERROR: "Check command usage with --help and fix the arguments",
}

# Whether retrying the exact same request may succeed without user changes.
RETRYABLE: dict[str, bool] = {
    AUTOMEDIA_ERROR: False,
    AUTOMEDIA_CONFIG_MISSING: False,
    AUTOMEDIA_CREDENTIALS_MISSING: False,
    AUTOMEDIA_UNKNOWN_PLATFORM: False,
    AUTOMEDIA_USAGE_ERROR: False,
}


class OutputMode(Enum):
    """CLI output mode."""

    TEXT = "text"
    JSON = "json"


def get_output_mode() -> OutputMode:
    """Read the ``--json`` flag from the current click context and return the output mode."""
    try:
        ctx = get_current_context(silent=True)
        if ctx and ctx.obj and ctx.obj.get("json"):
            return OutputMode.JSON
    except Exception as exc:
        logger.debug("failed to read click context for --json flag", error=str(exc))
    return OutputMode.TEXT


def output_json(data: object) -> None:
    """Serialize *data* as pretty-printed JSON and print it to stdout."""
    typer.echo(json.dumps(data, indent=2, ensure_ascii=False, default=str))


def error_envelope(
    code: str,
    message: str,
    *,
    hint: str | None = None,
    warnings: list[str] | None = None,
    retryable: bool | None = None,
) -> dict[str, Any]:
    """Build the unified JSON error envelope.

    ``status`` and ``error`` keep the pre-existing contract **byte for byte**
    (``error`` stays a plain string — ``tests/test_cli/test_missing_arg_rc_semantics.py``
    pins it, and external scripts read it). The new fields are purely additive:
    ``code`` (stable identifier), ``hint`` (present only when supplied),
    ``fix_hint`` (always non-empty) and ``retryable`` (§1.6 contract).
    """
    envelope: dict[str, Any] = {
        "status": "error",
        "code": code,
        "error": message,
    }
    if hint:
        envelope["hint"] = hint
    resolved_fix_hint = hint or FIX_HINTS.get(code) or _DEFAULT_FIX_HINT
    envelope["fix_hint"] = resolved_fix_hint
    if retryable is None:
        envelope["retryable"] = RETRYABLE.get(code, False)
    else:
        envelope["retryable"] = bool(retryable)
    envelope["warnings"] = list(warnings or [])
    return envelope


def output_error_json(
    error: str,
    *,
    code: str = AUTOMEDIA_ERROR,
    hint: str | None = None,
    warnings: list[str] | None = None,
    retryable: bool | None = None,
) -> None:
    """Print a JSON error envelope to stdout."""
    output_json(error_envelope(code, error, hint=hint, warnings=warnings, retryable=retryable))


def output_error(
    msg: str,
    code: int = 1,
    *,
    error_code: str = AUTOMEDIA_ERROR,
    hint: str | None = None,
    warnings: list[str] | None = None,
) -> None:
    """Print an error message (JSON or red text) and optionally exit.

    Args:
        msg: Error message to display.
        code: Exit code (default 1).  Pass ``code=0`` to only print without
            raising ``typer.Exit`` (e.g. when the caller needs to chain
            the exception with ``from exc``).
        error_code: Stable machine-readable code for the JSON envelope.
        hint: Optional actionable hint for the JSON envelope (ignored in
            text mode, whose output stays byte-identical to before).
        warnings: Optional warnings for the JSON envelope.

    Raises:
        typer.Exit: When *code* is non-zero.
    """
    if get_output_mode() == OutputMode.JSON:
        output_error_json(msg, code=error_code, hint=hint, warnings=warnings)
    else:
        typer.secho(msg, fg=typer.colors.RED, err=True)
    if code:
        raise typer.Exit(code=code)


def output_text(
    msg: str | None = None,
    data: dict[str, Any] | None = None,
    *,
    green: bool = False,
) -> bool:
    """Display a message in the current output mode.

    In JSON mode (*is_json* is true) the *data* dict is printed and the
    function returns ``True`` so callers can ``return`` early.

    In text mode the string *msg* is printed via ``typer.echo`` (or
    ``typer.secho`` with green styling when *green* is ``True``).  When
    *msg* is ``None`` nothing is printed in text mode.

    Args:
        msg: Human-readable message for text mode (``None`` → silent).
        data: Data dict for JSON mode.  When ``None`` the JSON output is
            ``{"message": "<msg>"}``.
        green: Use green styling in text mode.

    Returns:
        ``True`` when the output mode is JSON.
    """
    is_json = get_output_mode() == OutputMode.JSON
    if is_json:
        output_json(data if data is not None else {"message": msg or ""})
        return True
    if msg:
        if green:
            typer.secho(msg, fg=typer.colors.GREEN)
        else:
            typer.echo(msg)
    return False
