"""Workflow-level MCP surface (Goal 3 · B).

The flat catalog stays intact: :func:`automedia.mcp.server.create_server`
still registers all 64 tools and ``tools_count`` still reports 64.  This
module describes the default *advertised* surface instead — three meta tools
(``tools_discover`` / ``tools_schema`` / ``tools_call``) that expose the whole
catalog through discovery + dispatch, so a client's ``tools/list`` carries a
few hundred tokens instead of ~12k.

``AUTOMEDIA_MCP_SURFACE=full`` (aliases ``legacy`` / ``flat``) restores the
flat 64-tool catalog for troubleshooting and old clients; the default is
``workflow``.  The mode is read from the environment on every call, never
cached, so tests and clients can switch modes within one process.
"""

from __future__ import annotations

import os
from typing import Any

from mcp.types import Tool

SURFACE_ENV = "AUTOMEDIA_MCP_SURFACE"

#: The flat catalog grouped into business categories.  Order is meaningful: it
#: is the order advertised by ``tools_discover``.  The union must equal the
#: registered tool names (tests enforce this).
CATEGORIES: dict[str, tuple[str, ...]] = {
    "pipeline": (
        "select_topic",
        "run_pipeline",
        "run_pipeline_from_strategy",
        "run_batch",
        "get_pipeline_progress",
        "get_pipeline_status",
        "get_pipeline_state",
        "get_gate_report",
        "list_active_pipelines",
        "list_projects",
        "get_project_assets",
        "analyze_content",
        "archive_project",
        "cancel_pipeline",
        "pause_pipeline",
        "resume_pipeline",
        "retry_gate",
        "skip_gate",
    ),
    "strategy": (
        "run_brand_strategy",
        "research_topics",
        "evaluate_content_quality",
    ),
    "omni": (
        "extract_brief",
        "localize_content",
        "localize_output",
        "format_output",
    ),
    "pool": (
        "list_topic_pool",
        "add_pool_topic",
    ),
    "server": (
        "health_check",
        "health_engine",
        "update_engine_config",
    ),
    "cron": (
        "add_cron_schedule",
        "list_cron_schedules",
        "remove_cron_schedule",
        "get_cron_health",
        "test_cron_schedule",
    ),
    "accounts": (
        "connect_account",
        "list_accounts",
        "get_account_health",
        "disconnect_account",
    ),
    "publishing": (
        "distribute_content",
        "publish_content",
        "list_platforms",
        "register_platform_adapter",
    ),
    "hitl": (
        "approve_gate",
        "reject_gate",
        "review_decision",
        "get_pending_approvals",
    ),
    "assets": ("search_assets",),
    "config": (
        "init_config",
        "configure_llm",
        "onboard",
        "add_brand",
        "list_brands",
        "get_config",
        "get_redlines",
        "list_overridable_templates",
        "list_workflows",
    ),
    "validation": (
        "list_validation_scenarios",
        "run_validation_scenario",
        "run_validation_suite",
        "get_validation_report",
        "validation_coverage_audit",
        "validation_matrix",
    ),
    "help": ("help_mcp",),
}

CATEGORY_DESCRIPTIONS: dict[str, str] = {
    "pipeline": "Topic selection, production runs, progress, projects and archiving.",
    "strategy": "Brand strategy, topic research and content quality evaluation.",
    "omni": "Document extraction, localization and output formatting (Omni Triad).",
    "pool": "Topic pool listing and insertion.",
    "server": "Server/engine health and engine configuration.",
    "cron": "Cron schedule management and validation.",
    "accounts": "Platform account registration and health.",
    "publishing": "Publishing, distribution and platform adapters.",
    "hitl": "Human-in-the-loop review and director-mode approvals.",
    "assets": "Brand asset library search.",
    "config": "Setup, brands, configuration, red lines and workflows.",
    "validation": "Agent-tester validation scenarios, runs and coverage.",
    "help": "Tool introspection.",
}

#: The three meta tools advertised by the default surface.  They are NOT
#: registered in the FastMCP tool manager (the catalog count stays 64); they
#: are dispatched by :mod:`automedia.mcp.server` at the tool-manager boundary.
META_TOOL_NAMES: tuple[str, ...] = ("tools_discover", "tools_schema", "tools_call")

#: Accepted ``AUTOMEDIA_MCP_SURFACE`` values: ``workflow`` (default, two-layer)
#: and the flat-catalog aliases.
SURFACE_MODE_VALUES: tuple[str, ...] = ("workflow", "full", "legacy", "flat")

_FULL_ALIASES: frozenset[str] = frozenset({"full", "legacy", "flat"})


class SurfaceArgumentError(ValueError):
    """Invalid arguments passed to a surface meta tool."""


def surface_mode() -> str:
    """Return the active MCP surface mode (``workflow`` by default).

    Read from the environment on every call, never cached: tests and clients
    switch modes within one process via ``AUTOMEDIA_MCP_SURFACE``.
    """
    value = os.environ.get(SURFACE_ENV, "")
    if value in _FULL_ALIASES:
        return "full"
    return "workflow"


def _one_line(description: str | None, limit: int = 120) -> str:
    """First non-empty line of *description*, capped at *limit* characters."""
    if not description:
        return ""
    line = description.split("\n", 1)[0].strip()
    return line if len(line) <= limit else line[: limit - 1] + "…"


def _discover_tool() -> Tool:
    """The discovery meta tool: categories and their tool names."""
    return Tool(
        name="tools_discover",
        description=(
            "Discover the MCP tool catalog. Returns every category with its tool "
            "names and one-line descriptions; pass category to list a single "
            "category. Use tools_schema for a tool's full input schema and "
            "tools_call to invoke it."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "category": {
                    "type": "string",
                    "description": (
                        "Category name to list; empty (default) lists all categories."
                    ),
                }
            },
        },
    )


def _schema_tool() -> Tool:
    """The schema meta tool: a catalog tool's full inputSchema."""
    return Tool(
        name="tools_schema",
        description=(
            "Return a catalog tool's full input schema by name. Use after "
            "tools_discover to learn a tool's exact parameters before calling it."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Catalog tool name."},
            },
            "required": ["name"],
        },
    )


def _call_tool() -> Tool:
    """The escape hatch: any catalog tool by name plus its arguments."""
    return Tool(
        name="tools_call",
        description=(
            "Call any catalog tool by name with its arguments object. The same "
            "allowlist, permission and gate behavior applies as a direct call."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Catalog tool name to call."},
                "arguments": {
                    "type": "object",
                    "description": "Arguments object for the selected catalog tool.",
                    "additionalProperties": True,
                },
            },
            "required": ["name"],
        },
    )


def build_surface_tools(catalog_tools: list[Tool]) -> list[Tool]:
    """Build the three meta tools advertised by the default surface.

    ``catalog_tools`` is the flat catalog; it is accepted so callers keep the
    advertised surface in sync with the tools that actually exist (the meta
    definitions themselves are static).
    """
    del catalog_tools  # the meta definitions do not depend on the catalog
    return [_discover_tool(), _schema_tool(), _call_tool()]


def discover_surface(
    arguments: dict[str, Any],
    catalog_tools: list[Tool],
) -> dict[str, Any]:
    """Answer a ``tools_discover`` call from metadata only.

    Pure by design: no LLM call, no disk write.  Raises
    :class:`SurfaceArgumentError` for an unknown category or bad arguments.
    """
    args = dict(arguments or {})
    category = args.get("category") or ""
    if not isinstance(category, str):
        raise SurfaceArgumentError("tools_discover `category` must be a string")

    tools_by_name = {tool.name: tool for tool in catalog_tools}

    if category:
        if category not in CATEGORIES:
            raise SurfaceArgumentError(
                f"Unknown category '{category}'. Valid categories: {', '.join(CATEGORIES)}"
            )
        names = [name for name in CATEGORIES[category] if name in tools_by_name]
        return {
            "category": category,
            "description": CATEGORY_DESCRIPTIONS[category],
            "tool_count": len(names),
            "tools": [
                {"name": name, "description": _one_line(tools_by_name[name].description)}
                for name in names
            ],
        }

    return {
        "surface": surface_mode(),
        "catalog_tools": len(catalog_tools),
        "categories": [
            {
                "name": name,
                "description": CATEGORY_DESCRIPTIONS[name],
                "tool_count": len([n for n in names if n in tools_by_name]),
                "tools": [
                    {
                        "name": tool_name,
                        "description": _one_line(tools_by_name[tool_name].description),
                    }
                    for tool_name in names
                    if tool_name in tools_by_name
                ],
            }
            for name, names in CATEGORIES.items()
        ],
    }


def schema_for(
    arguments: dict[str, Any],
    catalog_tools: list[Tool],
) -> dict[str, Any]:
    """Answer a ``tools_schema`` call with a catalog tool's full inputSchema.

    Raises :class:`SurfaceArgumentError` for a missing or unknown tool name.
    """
    args = dict(arguments or {})
    name = args.get("name")
    if not isinstance(name, str) or not name.strip():
        raise SurfaceArgumentError("tools_schema requires a non-empty `name` string")
    name = name.strip()
    match = next((tool for tool in catalog_tools if tool.name == name), None)
    if match is None:
        raise SurfaceArgumentError(
            f"Unknown tool: {name}. Use tools_discover to list catalog tools."
        )
    return {
        "tool": match.name,
        "description": match.description,
        "inputSchema": match.inputSchema,
    }


def resolve_call(
    arguments: dict[str, Any],
    catalog_tools: list[Tool],
) -> tuple[str, dict[str, Any]]:
    """Resolve a ``tools_call`` call to ``(catalog tool name, arguments)``.

    Raises :class:`SurfaceArgumentError` for a missing/unknown name, a nested
    meta-tool name, or a non-object ``arguments`` value.
    """
    args = dict(arguments or {})
    target = args.get("name")
    if not isinstance(target, str) or not target.strip():
        raise SurfaceArgumentError("tools_call requires a non-empty `name` string")
    target = target.strip()
    if target in META_TOOL_NAMES:
        raise SurfaceArgumentError(
            f"Cannot nest surface meta tools: '{target}' is not a catalog tool"
        )
    call_args = args.get("arguments", {})
    if call_args is None:
        call_args = {}
    if not isinstance(call_args, dict):
        raise SurfaceArgumentError("tools_call `arguments` must be an object")
    if not any(tool.name == target for tool in catalog_tools):
        raise SurfaceArgumentError(
            f"Unknown tool: {target}. Use tools_discover to list catalog tools."
        )
    return target, call_args
