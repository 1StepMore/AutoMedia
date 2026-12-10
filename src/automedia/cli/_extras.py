"""Guards for CLI commands whose implementation needs an optional extra (#800).

Optional dependencies live in their own extras (``pyproject.toml``).  A command
that imports one of them must fail with a one-line install hint instead of a
traceback: a missing extra is a packaging state, not a bug in the command.

The check is ``importlib.util.find_spec`` only — importing the module to see
whether it exists would trigger exactly the import error we are reporting.
"""

from __future__ import annotations

import importlib.util

import typer

#: extra -> (modules the extra provides, human label, install hint)
_EXTRAS: dict[str, tuple[tuple[str, ...], str, str]] = {
    "mcp": (("mcp",), "MCP support", 'pip install -e ".[mcp]" (or ".[all]")'),
    "webui": (
        ("fastapi", "uvicorn"),
        "Web UI support",
        'pip install -e ".[webui]"',
    ),
}


def extra_available(extra: str) -> bool:
    """Whether every module provided by *extra* is importable in this interpreter."""
    modules, _, _ = _EXTRAS[extra]
    return all(importlib.util.find_spec(module) is not None for module in modules)


def require_extra(extra: str, *, cmd: str) -> None:
    """Exit with a one-line install hint when *extra* is not installed.

    *cmd* is the invocation the user typed, echoed back so the hint names the
    command that needs the extra.
    """
    if extra_available(extra):
        return
    _, label, hint = _EXTRAS[extra]
    typer.echo(f"{label} is not installed — {hint}; required by: {cmd}", err=True)
    raise typer.Exit(code=1)
