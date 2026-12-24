"""AutoMedia MCP Server — stdio transport with 64 tools and 6 resources.

Provides an MCP-compliant server exposing AutoMedia pipeline operations
as LLM-callable tools.  All file-system operations are gated behind a
path allowlist loaded from ``mcp_allowlist.yaml``.

Tool surface: all 64 tools are always registered (``tools_count`` stays 64),
but the default advertised surface is the *workflow* surface — three meta
tools (``tools_discover`` / ``tools_schema`` / ``tools_call``) that expose
the whole catalog through discovery + dispatch
(:mod:`automedia.mcp.surface`).  ``AUTOMEDIA_MCP_SURFACE=full`` (aliases
``legacy`` / ``flat``) restores the flat 64-tool ``tools/list``.

.. note::

   **Dual-allowlist architecture:** This module implements the *MCP server*
   allowlist (``mcp_allowlist.yaml`` — ``allowed_directories`` schema).
   There is a separate *Omni adapter* allowlist at ``~/.automedia/omni_allowlist.yaml``
   (``allowed_paths`` / ``write_paths`` schema) consumed by
   :mod:`automedia.omni.allowlist`.  The two serve different layers — MCP
   file-access gating vs. Omni adapter file operations — and should not be
   confused.

Usage::

    # Install with the ``mcp`` extra
    pip install -e ".[mcp]"

    # Run the server (stdio transport)
    python3 -m automedia.mcp.server

    # Or show help
    python3 -m automedia.mcp.server --help
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Annotated, Any, cast

from pydantic import Field
from structlog import get_logger
from structlog.contextvars import bind_contextvars, clear_contextvars, get_contextvars

from automedia._version import __version__ as _automedia_version

if TYPE_CHECKING:
    from mcp.server.fastmcp import FastMCP

    from automedia.mcp.server_types import PipelineMode

# ---------------------------------------------------------------------------
# Tool handler imports (from tools.py)
# ---------------------------------------------------------------------------
from automedia.effects.mcp import analyze_content as effects_analyze_content
from automedia.mcp.accounts import (
    connect_account,
    disconnect_account,
    get_account_health,
    list_accounts,
)

# ---------------------------------------------------------------------------
# Allowlist imports (from allowlist.py)
# ---------------------------------------------------------------------------
from automedia.mcp.allowlist import (
    _require_allowed,
    check_path_allowed,
)

# ---------------------------------------------------------------------------
# Resource imports (from resources.py)
# ---------------------------------------------------------------------------
from automedia.mcp.resources import (
    gate_info_resource,
    getting_started_resource,
    list_projects_resource,
    pipeline_metrics_resource,
    pipeline_status_resource,
    topic_pool_resource,
)

# ---------------------------------------------------------------------------
# Helper / utility imports (from tools.py)
# ---------------------------------------------------------------------------
from automedia.mcp.tools import (
    add_brand,
    add_cron_schedule,
    approve_gate,
    archive_project,
    cancel_pipeline,
    configure_llm,
    evaluate_content_quality,
    extract_brief,
    format_output,
    get_config,
    get_cron_health,
    get_gate_report,
    get_pending_approvals,
    get_pipeline_progress,
    get_pipeline_state,
    get_pipeline_status,
    get_project_assets,
    get_redlines,
    health_check,
    init_config,
    list_active_pipelines,
    list_brands,
    list_cron_schedules,
    list_overridable_templates,
    list_platforms,
    list_projects,
    list_topic_pool,
    list_workflows,
    localize_content,
    localize_output,
    onboard,
    pause_pipeline,
    publish_content,
    register_platform_adapter,
    reject_gate,
    remove_cron_schedule,
    research_topics,
    resume_pipeline,
    retry_gate,
    review_decision,
    run_brand_strategy,
    run_pipeline,
    run_pipeline_from_strategy,
    search_assets,
    select_topic,
    skip_gate,
    test_cron_schedule,
    update_engine_config,
)
from automedia.mcp.tools_distribution import distribute_content
from automedia.validation.mcp_tools import (
    get_validation_report,
    list_validation_scenarios,
    run_validation_scenario,
    run_validation_suite,
    validation_coverage_audit,
    validation_matrix,
)

log = get_logger(__name__)

# ---------------------------------------------------------------------------
# Public API — backward-compatible re-exports
# ---------------------------------------------------------------------------
__all__ = [  # noqa: RUF022 - entries grouped by category; order intentional
    # Server factory
    "create_server",
    "main",
    # Tool handlers
    "add_brand",
    "run_batch",
    "configure_llm",
    "evaluate_content_quality",
    "research_topics",
    "run_brand_strategy",
    "run_pipeline_from_strategy",
    "select_topic",
    "run_pipeline",
    "get_pipeline_progress",
    "get_gate_report",
    "get_pipeline_state",
    "get_pipeline_status",
    "init_config",
    "list_active_pipelines",
    "list_projects",
    "get_project_assets",
    "archive_project",
    "list_topic_pool",
    "add_pool_topic",
    "publish_content",
    "register_platform_adapter",
    "extract_brief",
    "localize_content",
    "localize_output",
    "format_output",
    "get_config",
    "get_redlines",
    "health_check",
    "list_brands",
    # Asset library tools
    "search_assets",
    # Cron schedule tools
    "add_cron_schedule",
    "list_cron_schedules",
    "list_overridable_templates",
    "list_platforms",
    "list_workflows",
    "remove_cron_schedule",
    "test_cron_schedule",
    # Engine health tool
    "health_engine",
    # Account tools
    "connect_account",
    "list_accounts",
    "get_account_health",
    "disconnect_account",
    # Pipeline control tools
    "cancel_pipeline",
    "pause_pipeline",
    "resume_pipeline",
    "retry_gate",
    "skip_gate",
    # Approval / rejection tools (director mode)
    "approve_gate",
    "reject_gate",
    # Live HITL review tool (H0 path)
    "review_decision",
    "get_pending_approvals",
    # Allowlist helpers
    "_require_allowed",
    "check_path_allowed",
    "help_mcp",
    # Onboarding
    "onboard",
    # Distribution
    "distribute_content",
    # Effects
    "effects_analyze_content",
    # Validation tools (agent-tester validation surface)
    "list_validation_scenarios",
    "run_validation_scenario",
    "run_validation_suite",
    "get_validation_report",
    "validation_coverage_audit",
    "validation_matrix",
]


# ---------------------------------------------------------------------------
# Tool registry cache for help_mcp — populated at registration time
# ---------------------------------------------------------------------------

_tool_registry: dict[str, dict[str, Any]] = {}

# Prefix → category mapping for dynamic tool grouping.
# The first matching prefix determines the category; unmatched tools fall
# to "Other".  Ordered with more-specific prefixes first where needed.
_CATEGORY_PREFIXES: list[tuple[str, str]] = [
    ("disconnect_", "Account Management"),
    ("connect_", "Account Management"),
    ("get_", "Get / Query"),
    ("list_", "List / Browse"),
    ("run_", "Run / Execute"),
    ("add_", "Add / Create"),
    ("remove_", "Remove / Delete"),
    ("test_", "Test / Validate"),
    ("pool_", "Topic Pool"),
    ("search_", "Search"),
    ("publish_", "Publishing"),
    ("distribute_", "Publishing"),
    ("select_", "Topic Selection"),
    ("register_", "Registration"),
    ("extract_", "Document Processing"),
    ("localize_", "Document Processing"),
    ("format_", "Document Processing"),
    ("evaluate_", "Content Quality"),
    ("analyze_", "Content Quality"),
    ("batch_", "Batch Operations"),
    ("health_", "Server / Engine"),
    ("help_", "Help / Introspection"),
    ("engine_", "Server / Engine"),
    ("research_", "Research"),
    ("archive_", "Archive"),
    ("init_", "Setup / Configuration"),
    ("onboard", "Setup / Configuration"),
    ("configure_", "Setup / Configuration"),
    ("update_", "Update"),
    ("approve_", "Approval"),
    ("reject_", "Approval"),
]


def _categorize_tool(name: str) -> str:
    """Determine the display category for a tool based on its name prefix."""
    for prefix, category in _CATEGORY_PREFIXES:
        if name.startswith(prefix):
            return category
    return "Other"


def help_mcp() -> dict[str, Any]:
    """Get a categorized listing of all available MCP tools with descriptions.

    Use this to discover what tools are available at runtime — the output is
    dynamically generated from the registered tool set rather than hardcoded.

    Returns
    -------
    dict
        ``{"categories": {...}, "tool_count": int, "hint": str}``
        where *categories* maps category name → list of ``{name, description}``
        objects sorted alphabetically within each group.
    """
    categorized: dict[str, list[dict[str, Any]]] = {}
    for name, info in _tool_registry.items():
        category = _categorize_tool(name)
        categorized.setdefault(category, []).append(
            {
                "name": name,
                "description": info["description"],
                "parameters": info.get("parameters"),
            }
        )

    sorted_categories: dict[str, list[dict[str, str]]] = {}
    for cat in sorted(categorized):
        sorted_categories[cat] = sorted(categorized[cat], key=lambda t: t["name"])

    return {
        "categories": sorted_categories,
        "tool_count": len(_tool_registry),
        "hint": (
            "Call a tool by name from the categories above. "
            "Use get_pipeline_progress to poll async tasks."
        ),
    }


# ---------------------------------------------------------------------------
# Wrapper functions for renamed tools (backward-compatible aliases kept)
# ---------------------------------------------------------------------------


def add_pool_topic(
    title: Annotated[
        str,
        Field(
            description=(
                "Topic title to add to the pool (deduplicated later by "
                "TopicDeduplicator on research inserts)."
            )
        ),
    ],
    category: Annotated[
        str,
        Field(
            description=(
                "Category label stored with the topic, e.g. 'tech'; empty leaves it uncategorised."
            )
        ),
    ] = "",
    pool_db_path: Annotated[
        str,
        Field(
            description=(
                "Path to the topic-pool SQLite database; must be under a "
                "directory allowed by mcp_allowlist.yaml. Empty uses the "
                "default pool location."
            )
        ),
    ] = "",
) -> dict[str, Any]:
    """Add a topic to the topic pool."""
    from automedia.mcp.tools import add_pool_topic as _impl

    return _impl(title=title, category=category, pool_db_path=pool_db_path)


def run_batch(
    topics: Annotated[
        list[str],
        Field(
            description=(
                "Content topics to run one after another; each becomes its own "
                "project. A failing topic does not stop the remaining ones."
            )
        ),
    ],
    brand: Annotated[
        str,
        Field(
            description=(
                "Brand profile name, i.e. the key in brand_profiles.yaml "
                "(e.g. 'Acme'); applied to every topic in the batch."
            )
        ),
    ],
    mode: Annotated[
        str,
        Field(
            description=(
                "Pipeline mode applied to every topic: 'auto' (full run), "
                "'text_only' (no image/video gates), 'text_with_cover', "
                "'video_only', 'qa_only', 'image-carousel', 'social-thread', "
                "or 'short-video'. Default 'auto'."
            )
        ),
    ] = "auto",
) -> dict[str, Any]:
    """Execute pipelines for multiple topics sequentially."""
    from automedia.mcp.tools import run_batch as _impl

    return _impl(topics=topics, brand=brand, mode=cast("PipelineMode", mode))


def health_engine() -> dict[str, Any]:
    """Check all engine-related dependencies health."""
    from automedia.mcp.tools import health_engine as _impl

    return _impl()


# ---------------------------------------------------------------------------
# Correlation-id instrumentation (trace propagation, issue #13)
# ---------------------------------------------------------------------------


def _restamp_text_blocks(blocks: list[Any], structured: dict[str, Any]) -> list[Any]:
    """Rewrite JSON text blocks so unstructured content matches *structured*.

    FastMCP renders the tool's return dict into text blocks before the
    dispatcher sees it.  When the dispatcher stamps an id onto the structured
    dict, the matching text payload must be re-rendered too so both wire
    representations of the response carry the identifier.
    """
    try:
        rendered = json.dumps(structured, indent=2)
    except (TypeError, ValueError):
        return blocks
    restamped: list[Any] = []
    for block in blocks:  # type: ignore[union-attr]
        text = getattr(block, "text", None)
        if isinstance(text, str):
            restamped.append(block.model_copy(update={"text": rendered}))
        else:
            restamped.append(block)
    return restamped


def _stamp_trace(result: object, correlation_id: str) -> object:
    """Attach *correlation_id* to a dispatcher result.

    Handles both FastMCP result shapes: a plain dict, or the
    ``(text_blocks, structured_dict)`` tuple FastMCP returns for
    dict-annotated tools.  Never overwrites a value the tool already set
    (``attach_trace_id`` is a no-op in that case).
    """
    from automedia.mcp.mcp_error import attach_trace_id

    if isinstance(result, tuple) and len(result) == 2:
        blocks, structured = result
        if isinstance(structured, dict):
            stamped = attach_trace_id(structured, correlation_id)
            if stamped is not structured:
                return _restamp_text_blocks(blocks, stamped), stamped
        return result
    if isinstance(result, dict):
        return attach_trace_id(result, correlation_id)
    return result


def _signals_failure(structured: object) -> bool:
    """True when a tool's structured payload reports a failure.

    Conservative by design: only an explicit ``success: false`` alongside an
    ``error`` object counts.  Tools that use other status vocabularies are
    left untouched.
    """
    return (
        isinstance(structured, dict)
        and "error" in structured
        and structured.get("success") is False
    )


def _as_error_result(result: object) -> object:
    """Promote a structured failure to a protocol-level ``isError`` result.

    The low-level MCP handler emits ``isError: false`` for every dict/tuple a
    tool returns and only passes an existing ``CallToolResult`` through
    verbatim (``mcp.server.lowlevel.server`` ``call_tool``).  Returning the
    SDK's error result object is therefore the only way to signal failure on
    the wire *and* keep the structured payload: raising ``ToolError`` would
    set ``isError`` but discard ``structuredContent``.

    Success results are returned unchanged.
    """
    from mcp.types import CallToolResult, TextContent

    if isinstance(result, tuple) and len(result) == 2:
        blocks, structured = result
        if not _signals_failure(structured):
            return result
        return CallToolResult(
            content=list(blocks),
            structuredContent=cast("dict[str, Any]", structured),
            isError=True,
        )
    if _signals_failure(result):
        payload = cast("dict[str, Any]", result)
        return CallToolResult(
            content=[TextContent(type="text", text=json.dumps(payload, indent=2))],
            structuredContent=payload,
            isError=True,
        )
    return result


def _instrument_tool_dispatch(mcp: FastMCP) -> None:
    """Bind a correlation id around every tool call at the dispatch choke point.

    ``ToolManager.call_tool`` is the single function every invocation passes
    through: ``FastMCP.call_tool`` (the real dispatcher the validation
    ``ToolAdapter`` and direct clients use) delegates to it, and the stdio
    protocol handler registers ``FastMCP.call_tool``.  Wrapping it once binds
    the id for the whole tool body and stamps the response, so tools that
    build their own dicts are covered without per-tool boilerplate.  The
    structlog context is snapshotted and restored afterwards, so a call never
    leaks a correlation id into the next call or back into the caller.
    """
    manager = mcp._tool_manager
    original = manager.call_tool

    async def _call_tool_with_trace(
        name: str,
        arguments: dict[str, Any],
        context: Any = None,  # noqa: ANN401 — FastMCP dispatch boundary; mirrors ToolManager.call_tool
        convert_result: bool = False,
    ) -> Any:  # noqa: ANN401 — returns tool-specific payloads the wrapper must pass through
        from automedia.core.logging import bind_correlation_id, get_correlation_id

        saved = get_contextvars()
        correlation_id = get_correlation_id()
        if correlation_id is None:
            correlation_id = bind_correlation_id()
        try:
            result = await original(name, arguments, context=context, convert_result=convert_result)
            return _as_error_result(_stamp_trace(result, correlation_id))
        finally:
            clear_contextvars()
            bind_contextvars(**saved)

    manager.call_tool = _call_tool_with_trace  # type: ignore[method-assign]


# ---------------------------------------------------------------------------
# Workflow surface (default advertised tools/list)
# ---------------------------------------------------------------------------


def _install_surface(mcp: FastMCP) -> None:
    """Advertise the workflow surface instead of the flat 64-tool catalog.

    The 64 real tools stay registered in the FastMCP tool manager, so
    ``tools_count`` and every by-name ``call_tool`` dispatch are unchanged.
    Only the low-level ``tools/list`` handler is replaced: in ``workflow`` mode
    it returns the three meta tools, and the tool-manager ``call_tool`` is
    wrapped so ``tools_call`` dispatches to the named real tool.

    In ``full`` mode (``AUTOMEDIA_MCP_SURFACE=full`` / ``legacy`` / ``flat``)
    the flat catalog is advertised and the wrapper is a pass-through.
    """
    from mcp.types import Tool as MCPTool

    from automedia.mcp.surface import (
        META_TOOL_NAMES,
        SurfaceArgumentError,
        build_surface_tools,
        discover_surface,
        resolve_call,
        schema_for,
        surface_mode,
    )

    catalog = [
        MCPTool(
            name=tool.name,
            description=tool.description,
            inputSchema=tool.parameters,
        )
        for tool in mcp._tool_manager._tools.values()
    ]
    meta_tools = build_surface_tools(catalog)

    @mcp._mcp_server.list_tools()
    async def _list_surface_tools() -> list[MCPTool]:
        """Advertise the meta tools (workflow) or the flat catalog (full)."""
        if surface_mode() == "full":
            return catalog
        return meta_tools

    manager = mcp._tool_manager
    original = manager.call_tool

    async def _call_tool_with_surface(
        name: str,
        arguments: dict[str, Any],
        context: Any = None,  # noqa: ANN401 — FastMCP dispatch boundary; mirrors ToolManager.call_tool
        convert_result: bool = False,
    ) -> Any:  # noqa: ANN401 — returns tool-specific payloads the wrapper must pass through
        if name in META_TOOL_NAMES:
            try:
                if name == "tools_discover":
                    return discover_surface(arguments, catalog)
                if name == "tools_schema":
                    return schema_for(arguments, catalog)
                target, call_args = resolve_call(arguments, catalog)
                return await original(
                    target, call_args, context=context, convert_result=convert_result
                )
            except SurfaceArgumentError as exc:
                return {"error": str(exc), "success": False}
        return await original(name, arguments, context=context, convert_result=convert_result)

    manager.call_tool = _call_tool_with_surface  # type: ignore[method-assign]


# ---------------------------------------------------------------------------
# MCP Server construction
# ---------------------------------------------------------------------------


def create_server() -> FastMCP:
    """Create and configure the FastMCP server instance.

    Returns
    -------
    FastMCP
        A fully configured server with all 64 tools and 6 resources registered.

    Raises
    ------
    ValueError
        When ``AUTOMEDIA_MCP_TRANSPORT`` selects HTTP without
        ``AUTOMEDIA_MCP_AUTH_TOKEN`` — fail-closed, see
        :mod:`automedia.mcp.transport`.
    """
    from mcp.server.fastmcp import FastMCP

    from automedia.mcp.transport import fastmcp_transport_kwargs, resolve_transport_config

    mcp = FastMCP(
        name="AutoMedia",
        instructions="",
        # stdio (default) ⇒ {} — zero change for every existing caller; HTTP ⇒
        # host/port + Bearer-token auth (transport-layer authentication).
        **fastmcp_transport_kwargs(resolve_transport_config()),
    )

    # Register all tools
    mcp.tool(
        description=(
            "Return server health status — version, uptime in seconds, "
            "and the number of registered tools."
        ),
    )(health_check)

    mcp.tool(
        description=(
            "Return merged configuration (excluding secrets). "
            "When key is empty, returns all non-secret config keys. "
            "When key is specified (e.g. 'llm.temperature'), returns that value. "
            "Dot-notation traversal is supported. "
            "Secret keys (containing 'key', 'secret', 'password', or 'token') are redacted."
        ),
    )(get_config)

    mcp.tool(
        description=(
            "Return the list of agent red-line constraints. "
            "The 9 red lines are MUST/MUST NOT rules that agents must obey "
            "while working in this codebase — sourced from AGENTS.md §5."
        ),
    )(get_redlines)

    mcp.tool(
        description=(
            "Select the highest-scored pending topic from the pool. "
            "Returns the selected topic and remaining count."
        ),
    )(select_topic)

    mcp.tool(
        description=(
            "Research trending or high-potential topics within a category using LLM. "
            "Takes a category name, optional count (default 5), and optional trending "
            "data. Returns a structured list of topics with angles, confidence scores, "
            "and format recommendations. The result is ready to feed into the topic pool. "
            "Requires AUTOMEDIA_TAVILY_API_KEY for real-time trending data; "
            "defaults to simulated results when the env var is not set."
        ),
    )(research_topics)

    mcp.tool(
        description=(
            "Execute the full AutoMedia production pipeline asynchronously. "
            "Returns {'project_id', 'status': 'started'} immediately — poll "
            "get_pipeline_progress for gate-by-gate progress. The run never "
            "blocks on a human: if it parks at the H0 review gate the "
            "background run ends with status 'awaiting_review' (visible via "
            "list_active_pipelines) and the caller should hand off to a "
            "reviewer. Pass an existing project_id to resume a parked run "
            "after the human decision. "
            "Modes: auto, text_only, text_with_cover, video_only, qa_only, "
            "image-carousel, social-thread, short-video. "
            "Accepts optional workflow name to apply workflow-level config overrides."
        ),
    )(run_pipeline)

    mcp.tool(
        description=(
            "Get the current progress of a running pipeline by project_id. "
            "Returns the current gate, all gate progress events (start / "
            "passed / failed), and any errors captured from the background "
            "thread. Poll this after run_pipeline to observe execution."
        ),
    )(get_pipeline_progress)

    mcp.tool(
        description=(
            "Return all active and recently-finished pipelines. "
            "Reads the persistent session tracker (active_pipelines.json) "
            "and returns pipelines that are currently running, finished "
            "within the last 5 minutes, or marked 'lost' from a previous "
            "server session. Each entry includes project_id, status, "
            "current_gate, elapsed_s, mode, and topic. "
            "Survives server restarts."
        ),
    )(list_active_pipelines)

    mcp.tool(
        description=("Return the current status / progress of a pipeline run by project ID."),
    )(get_pipeline_status)

    mcp.tool(
        description=(
            "Return per-gate pipeline state (passed/failed/pending/skipped/awaiting_review + md5) "
            "for a project. Read-only aggregation of the project's history "
            "and md5 records; a project without history yields all-pending "
            "rows. Takes project_id, optional base_dir, and optional mode "
            "(default 'auto')."
        ),
    )(get_pipeline_state)

    mcp.tool(
        description=(
            "Return the latest gate-report JSON for a project (written to "
            "05_review/gate-report/ at the end of every production run). "
            "Read-only. Takes project_id and optional base_dir (must be "
            "within a directory allowed by mcp_allowlist.yaml — requests "
            "outside the allowlist are denied, fail-closed). Returns a "
            "structured NOT_FOUND error when the project or any report "
            "does not exist."
        ),
    )(get_gate_report)

    mcp.tool(
        description=(
            "List all projects found under a base directory, optionally filtered by status."
        ),
    )(list_projects)

    mcp.tool(
        description=("Return the list of asset files inside a project directory."),
    )(get_project_assets)

    mcp.tool(
        description=(
            "Compute content analytics for a project. "
            "Scans the project's 01_content/drafts/ for markdown files and "
            "returns word count, sentiment, readability, and brand mentions. "
            "Takes project_id and optional base_dir."
        ),
    )(effects_analyze_content)

    mcp.tool(
        description=(
            "Archive a project. Red Line 8: refuses unless status is 'published' or force=True."
        ),
    )(archive_project)

    mcp.tool(
        description=("List topics in the pool, optionally filtered by status or category."),
    )(list_topic_pool)

    mcp.tool(
        description=(
            "Add a topic to the topic pool. "
            "Takes title, optional category, and optional pool_db_path. "
            "Returns the new topic id, title, category, and status."
        ),
    )(add_pool_topic)

    # ------------------------------------------------------------------
    # Cron schedule tools
    # ------------------------------------------------------------------

    mcp.tool(
        description=(
            "Add a cron schedule entry. "
            "Takes a unique name, a 5-field cron expression, optional brand, "
            "category, and count. Validates the cron expression format and "
            "prevents duplicate names. Appends to cron/jobs.yaml."
        ),
    )(add_cron_schedule)

    mcp.tool(
        description=(
            "List cron schedule entries from cron/jobs.yaml "
            "with optional platform and mode filters. "
            "Returns entries sorted by name with their expression, "
            "brand, category, count, platform, and mode fields."
        ),
    )(list_cron_schedules)

    mcp.tool(
        description=(
            "Remove a cron schedule entry by name. Returns an error if the name is not found."
        ),
    )(remove_cron_schedule)

    # ------------------------------------------------------------------
    # Workflow tools
    # ------------------------------------------------------------------

    mcp.tool(
        description=(
            "List all defined workflow configurations. "
            "Discovers workflow YAML files from .automedia/workflows/ "
            "and ~/.automedia/workflows/. Returns name, mode, platforms, "
            "and optional schedule/brand/gates/prompts/media for each "
            "workflow. Returns empty list when no workflows are defined."
        ),
    )(list_workflows)

    mcp.tool(
        description=(
            "Check cron system health. Validates cron/jobs.yaml schedule "
            "definitions and reports schedule counts. Does not include "
            "runtime monitoring data because AutoMedia has no built-in "
            "cron daemon — scheduling is delegated to an external crond. "
            "Returns jobs_valid, schedule_count, valid/invalid expression "
            "counts, static job definitions, and a note about limitations."
        ),
    )(get_cron_health)

    mcp.tool(
        description=(
            "Test and validate a cron expression. "
            "Returns whether the 5-field expression is syntactically valid, "
            "and if croniter is available, computes the next N trigger times. "
            "Accepts an optional count parameter (default 5, max 20)."
        ),
    )(test_cron_schedule)

    mcp.tool(
        description=(
            "List all overridable prompt templates with metadata (variables, "
            "purpose, override status). Checks ~/.automedia/overrides/prompts/ "
            "for existing overrides. Returns template names, their Jinja2 "
            "variables, purpose descriptions, and whether a user override exists."
        ),
    )(list_overridable_templates)

    mcp.tool(
        description=(
            "Publish a project to a platform. "
            "Takes project_id, platform name, optional account_id, and optional base_dir. "
            "Returns the publish result including URL."
        ),
    )(publish_content)

    mcp.tool(
        description=(
            "Publish a project's content to one or more platforms. "
            "Publishes DIRECTLY via PublishEngine — this tool does NOT run the "
            "D1-D7 distribution gates (the CLI 'automedia distribute' runs those "
            "gates: platform rewrites written to disk, no external calls; "
            "publish_content publishes a single platform with brand automation "
            "levels). "
            "Takes project_id, optional comma-separated platforms (e.g. 'wechat,zhihu'), "
            "all (bool) to distribute to every registered platform, dry_run (bool) "
            "to validate without publishing, and optional base_dir. "
            "Returns a mapping of platform -> status and a summary string. "
            "When all=True, overrides the platforms parameter."
        ),
    )(distribute_content)

    mcp.tool(
        description=(
            "List all registered publishing platforms. "
            "Returns sorted list platform names and total count. "
            "Returns empty list when no adapters are registered (not an error)."
        ),
    )(list_platforms)

    mcp.tool(
        description=(
            "Register a platform adapter (stub). Provide platform_name "
            "and optional adapter_class dotted path."
        ),
    )(register_platform_adapter)

    # ------------------------------------------------------------------
    # Omni tools
    # ------------------------------------------------------------------

    mcp.tool(
        description=(
            "Extract a content brief from a document file using OPP. "
            "Processes the document through OPPAdapter.extract() and "
            "returns structured markdown content, a manifest JSON with "
            "segment metadata, and any warnings encountered."
        ),
    )(extract_brief)

    mcp.tool(
        description=(
            "Translate markdown content from source to target language. "
            "Delegates to OLAdapter.translate() which uses the OL shield "
            "→ LLM-translate → repair → unshield pipeline. Returns the "
            "translated markdown, optional XLIFF path, and warnings."
        ),
    )(localize_content)

    mcp.tool(
        description=(
            "Convert content to the specified output format. "
            "Delegates to ORFAdapter.convert() to transform content "
            "into the requested format. Returns the output path, "
            "format identifier, and any warnings or errors."
        ),
    )(format_output)

    mcp.tool(
        description=(
            "Translate all project drafts into multiple target languages. "
            "Reads markdown from 01_content/drafts/, translates via OLAdapter, "
            "writes translated files to 06_publish/{lang}/. "
            "Returns a mapping of language code to list of output file paths."
        ),
    )(localize_output)

    # ------------------------------------------------------------------
    # Content quality evaluation tool
    # ------------------------------------------------------------------

    mcp.tool(
        description=(
            "Evaluate content quality using an LLM. Scores content against "
            "specified criteria (clarity, accuracy, brand voice, etc.) and "
            "returns a quality score (0.0-1.0), issues with severity prefixes, "
            "concrete suggestions, and an overall assessment with verdict."
        ),
    )(evaluate_content_quality)

    # ------------------------------------------------------------------
    # Strategy tools
    # ------------------------------------------------------------------

    mcp.tool(
        description=(
            "Generate a brand strategy using LLM-driven analysis. "
            "Takes brand_name, industry, target_audience, and optional context. "
            "Returns a structured strategy with brand positioning, audience "
            "analysis, competitive landscape, key differentiators, and "
            "suggested messaging."
        ),
    )(run_brand_strategy)

    mcp.tool(
        description=(
            "Execute pipelines for multiple topics sequentially. "
            "Takes a list of topics, brand, and optional mode "
            "(auto, text_only, text_with_cover, video_only, qa_only, "
            "image-carousel, social-thread, short-video). "
            "A single topic failure does not stop the batch. "
            "Returns per-topic results with a pass/fail summary."
        ),
    )(run_batch)

    mcp.tool(
        description=(
            "Generate a content strategy via LLM then execute the AutoMedia "
            "production pipeline. Takes topic, brand, optional mode "
            "(auto, text_only, text_with_cover, video_only, qa_only, "
            "image-carousel, social-thread, short-video), optional "
            "strategy_context, and optional workflow name. Returns both "
            "the strategy output and the pipeline result."
        ),
    )(run_pipeline_from_strategy)

    # ------------------------------------------------------------------
    # Setup / Configuration tools (first-time setup)
    # ------------------------------------------------------------------

    mcp.tool(
        description=(
            "Initialize AutoMedia configuration with sensible defaults. "
            "Creates the .automedia/ directory structure and a default "
            "config.yaml.  When project_dir is provided, creates there; "
            "otherwise uses the current working directory. "
            "Returns the config directory and file paths."
        ),
    )(init_config)

    mcp.tool(
        description=(
            "Configure the LLM provider for AutoMedia. "
            "Writes provider, optional model, and optional API key to "
            "~/.automedia/model_config.yaml. "
            "WARNING: Storing API keys in config files is less secure "
            "than using AUTOMEDIA_LLM_API_KEY environment variable. "
            "Returns success status, provider, model, and config file path."
        ),
    )(configure_llm)

    mcp.tool(
        description=(
            "Create a new brand profile. "
            "Writes to ~/.automedia/brand_profiles.yaml using the brand "
            "profile schema.  The brand name is required; industry and "
            "target_audience are optional. "
            "Returns success status and brand metadata."
        ),
    )(add_brand)

    mcp.tool(
        description=(
            "One-step onboarding: configure LLM and create a brand profile. "
            "Accepts brand_name, llm_provider, llm_key, and optional base_url. "
            "Delegates to the same config-writing logic as the CLI onboard wizard. "
            "Returns success status, brand name, provider, and config directory."
        ),
    )(onboard)

    # ------------------------------------------------------------------
    # Brand tools
    # ------------------------------------------------------------------

    mcp.tool(
        description=(
            "List all configured brands with full profile metadata. "
            "Returns structured list including aliases, CTA principles, "
            "blocked words, tone guidelines, brand identity, languages, "
            "industry, target audience, personality, and platforms. "
            "Returns empty list when no brands configured (not an error)."
        ),
    )(list_brands)

    mcp.tool(
        description=(
            "Search the asset library for brand assets. "
            "Performs combined SQLite keyword search and Chroma semantic search. "
            "Takes query, brand, optional limit (default 10), and optional filters "
            "(type, tags, lang, stage). "
            "Returns ranked results with relevance scores, metadata, and content. "
            "Empty query returns all assets filtered by other criteria (not an error)."
        ),
    )(search_assets)

    # ------------------------------------------------------------------
    # Account tools
    # ------------------------------------------------------------------

    mcp.tool(
        description=(
            "Register a new platform account for publishing. Returns the account_id and metadata."
        ),
    )(connect_account)

    mcp.tool(
        description=(
            "List all registered accounts with optional platform/status filters. "
            "Returns account metadata."
        ),
    )(list_accounts)

    mcp.tool(
        description=(
            "Check an account's health status. "
            "Returns status, platform, and last health check time."
        ),
    )(get_account_health)

    mcp.tool(
        description=("Disconnect/remove a platform account. Requires account_id."),
    )(disconnect_account)

    # ------------------------------------------------------------------
    # Pipeline control tools
    # ------------------------------------------------------------------

    mcp.tool(
        description=(
            "Cancel a running pipeline by project_id. "
            "Sets the cancellation flag so the pipeline exits after the "
            "current gate completes."
        ),
    )(cancel_pipeline)

    mcp.tool(
        description=(
            "Pause a running pipeline by project_id. "
            "Signals the pipeline to pause after the current gate completes."
        ),
    )(pause_pipeline)

    mcp.tool(
        description=(
            "Resume a paused pipeline by project_id. "
            "Resumes execution of a previously paused pipeline."
        ),
    )(resume_pipeline)

    mcp.tool(
        description=(
            "Mark a specific gate for retry in a running pipeline. "
            "Takes project_id and gate_name (e.g. 'G3', 'V1'). "
            "The pipeline will re-execute the named gate on its next iteration."
        ),
    )(retry_gate)

    mcp.tool(
        description=(
            "Mark a specific gate for skipping in a running pipeline. "
            "Takes project_id and gate_name (e.g. 'G3', 'V1'). "
            "The pipeline will skip the named gate on its next iteration."
        ),
    )(skip_gate)

    # ------------------------------------------------------------------
    # Approval / rejection tools (director mode)
    # ------------------------------------------------------------------

    mcp.tool(
        description=(
            "RESERVED / not wired (A3): the pause_on_approval mechanism never "
            "fires today, so no gate is ever awaiting this approval. Use "
            "review_decision for the live H0 pause. When wired: approves a "
            "gate output and resumes pipeline execution via engine.resume() "
            "with approved=True. Takes project_id, gate_name, and optional "
            "modifications dict. Returns approved status."
        ),
    )(approve_gate)

    mcp.tool(
        description=(
            "RESERVED / not wired (A3): the pause_on_approval mechanism never "
            "fires today, so no gate is ever awaiting this rejection. Use "
            "review_decision for the live H0 pause. When wired: rejects a "
            "gate output and resumes pipeline execution via engine.resume() "
            "with approved=False. Takes project_id, gate_name, and optional "
            "reason string. Returns rejected status."
        ),
    )(reject_gate)

    mcp.tool(
        description=(
            "RESERVED / not wired (A3): returns an empty list today because "
            "the pause_on_approval mechanism never fires. Use "
            "get_pipeline_progress to see a run parked at the H0 review "
            "gate. When wired: lists gates currently awaiting approval in "
            "active pipelines, filtered to project_id when provided."
        ),
    )(get_pending_approvals)

    mcp.tool(
        description=(
            "Approve or reject a pipeline paused at a HITL review gate on the "
            "LIVE H0 path (H0HumanReviewGate → PipelineProgress.wait_for_hitl). "
            "Takes project_id (uuid[:12] from run_pipeline), gate_name, action "
            "('approve' or 'reject'), an optional reason, and show_diff. "
            "Approve resumes the pipeline; reject halts it (stop-failure). "
            "show_diff=True renders a unified diff from the latest "
            ".automedia/gate_diffs/ record (diff_unavailable when none). "
            "Same-process constraint: only pipelines started by THIS MCP "
            "server process are reachable; CLI-started pipelines return a "
            "structured NOT_FOUND error immediately (never a deadlock)."
        ),
    )(review_decision)

    mcp.tool(
        description=(
            "Check all engine-related dependencies (ComfyUI, hyperframes, "
            "edge-tts, whisper, FFmpeg, Bun, Chrome, LLM API) and return "
            "their installation and health status."
        ),
    )(health_engine)

    mcp.tool(
        description=(
            "Update an engine configuration setting. "
            "Writes a YAML override to ~/.automedia/overrides/rules/. "
            "Modality: tts, asr, image, or video. "
            "Setting: e.g. default, voice, host, port, model."
        ),
    )(update_engine_config)

    # ------------------------------------------------------------------
    # Validation tools (agent-tester validation surface, plan W4-T2)
    # ------------------------------------------------------------------

    mcp.tool(
        description=(
            "List the agent-tester validation scenario library. "
            "Loads every committed scenario (AUTOMEDIA_VALIDATION_SCENARIOS_DIR "
            "when set, else the repo scenarios/ directory) and returns name, "
            "description, category, and a static status_hint per scenario "
            "(ready / requires-env / error-boundary probe)."
        ),
    )(list_validation_scenarios)

    mcp.tool(
        description=(
            "Run ONE named validation scenario in-process against this server. "
            "scenario_name is REQUIRED (the name filter is the recursion bound). "
            "Returns the run record: status passed/failed/partial-pass/"
            "recovered/unconfigured, per-step traces, summary, trace_id. "
            "save=True persists an immutable scenarios.json under runs_root "
            "(default validation-runs/, created on demand). In-process "
            "isolation: MCP runs share server state (GateRegistry), so "
            "mutating scenarios prefer the CLI surface. For a whole-library "
            "run use run_validation_suite."
        ),
    )(run_validation_scenario)

    mcp.tool(
        description=(
            "Run the WHOLE validation scenario library in-process and persist "
            "ONE immutable suite record. scenarios_dir defaults to the "
            "committed library; a path that is not a directory is rejected "
            "with INVALID_PARAM before any dispatch. save=True writes "
            "scenarios.json + latest.txt under runs_root (default "
            "validation-runs/, created on demand). Returns the suite record "
            "plus run_dir."
        ),
    )(run_validation_suite)

    mcp.tool(
        description=(
            "Read a persisted validation run record. With no run_dir, reads "
            "the latest run named by latest.txt. Returns {run_dir, trace_id, "
            "generated_at, scenarios} — the suite record shape."
        ),
    )(get_validation_report)

    mcp.tool(
        description=(
            "Run the static coverage audit over the validation scenario "
            "library: declared/used/covered/missing/phantom/boundary-only "
            "sets for the MCP and CLI surfaces plus a numeric summary. "
            "Deterministic — regex/parse only, no runtime probes."
        ),
    )(validation_coverage_audit)

    mcp.tool(
        description=(
            "Render the validation matrix: per-scenario surface coverage "
            "(mcp/cli/gates/modes) combined with the latest-run status and "
            "hard-safety flags. Non-recursive — takes no scenario name."
        ),
    )(validation_matrix)

    # ------------------------------------------------------------------
    # Help/introspection tool
    # ------------------------------------------------------------------

    mcp.tool(
        description=(
            "Get a categorized listing of all available MCP tools with descriptions. "
            "Use this to discover what tools are available."
        ),
    )(help_mcp)

    # Populate tool registry for help_mcp to introspect at call time
    _tool_registry.clear()
    for _name, _tool in mcp._tool_manager._tools.items():
        _tool_registry[_name] = {
            "name": _name,
            "description": _tool.description,
            "parameters": _tool.parameters,
        }

    # Generate dynamic instructions from the populated tool registry
    from automedia.mcp.instructions import generate_instructions

    mcp._mcp_server.instructions = generate_instructions(_tool_registry)

    # Set dynamic tool count for health_check
    from automedia.mcp.tools import set_tools_count

    set_tools_count(len(mcp._tool_manager._tools))

    # ------------------------------------------------------------------
    # MCP resources
    # ------------------------------------------------------------------

    @mcp.resource("automedia://projects")
    def _projects_resource() -> str:
        """List all projects as a JSON array of summaries."""
        return list_projects_resource()

    @mcp.resource("automedia://pipeline/{project_id}")
    def _pipeline_status(project_id: str) -> str:
        """Get pipeline status for a specific project by ID."""
        return pipeline_status_resource(project_id)

    @mcp.resource("automedia://pool")
    def _pool_resource() -> str:
        """List all topics in the pool as a JSON array."""
        return topic_pool_resource()

    @mcp.resource("automedia://pipeline/{project_id}/metrics")
    def _pipeline_metrics(project_id: str) -> str:
        """Get live pipeline metrics (gate timing, status) for a project."""
        return pipeline_metrics_resource(project_id)

    @mcp.resource("automedia://gate/{gate_name}/info")
    def _gate_info(gate_name: str) -> str:
        """Get gate description, failure mode, common causes, and fixes."""
        return gate_info_resource(gate_name)

    @mcp.resource("automedia://getting_started")
    def _getting_started() -> str:
        """Return a setup checklist with steps and completion status."""
        return getting_started_resource()

    # Pass AutoMedia version to MCP protocol-level server info
    mcp._mcp_server.version = _automedia_version

    # Advertise the workflow surface (default) or the flat catalog (full).
    # Installed BEFORE the trace wrapper so meta-tool results are stamped too.
    _install_surface(mcp)

    # Bind + stamp a correlation id for every tool invocation (issue #13).
    _instrument_tool_dispatch(mcp)

    return mcp


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------


def _shutdown_handler(signum: int, frame: object) -> None:  # signal handler frame is untyped
    """Clean shutdown on SIGTERM/SIGINT."""
    import signal

    from automedia.core.logging import get_logger

    log = get_logger(__name__)
    log.info("server.shutdown", signal=signum, hint="Shutting down MCP server")
    signal.signal(signum, signal.SIG_DFL)
    raise SystemExit(0)


def main() -> None:
    """Run the AutoMedia MCP server (stdio by default; HTTP + auth on request)."""
    import argparse
    import signal

    from automedia.mcp.transport import HTTP_TRANSPORT, resolve_transport_config

    signal.signal(signal.SIGTERM, _shutdown_handler)
    signal.signal(signal.SIGINT, _shutdown_handler)

    parser = argparse.ArgumentParser(
        prog="python3 -m automedia.mcp.server",
        description=(
            "AutoMedia MCP Server — stdio transport by default (64 tools, 6 resources). "
            "Set AUTOMEDIA_MCP_TRANSPORT=streamable-http together with "
            "AUTOMEDIA_MCP_AUTH_TOKEN for an authenticated HTTP endpoint."
        ),
    )
    parser.add_argument(
        "--show-tools",
        action="store_true",
        help="List registered tool names and exit.",
    )
    args = parser.parse_args()

    transport_config = resolve_transport_config()
    server = create_server()

    if args.show_tools:
        # FastMCP stores tools internally; print names for quick inspection
        print("Registered MCP tools:")
        for name in sorted(server._tool_manager._tools.keys()):
            print(f"  - {name}")
        print("\nRegistered MCP resources:")
        for uri in sorted(server._resource_manager._resources.keys()):
            print(f"  - {uri}")
        for uri in sorted(server._resource_manager._templates.keys()):
            print(f"  - {uri}  (template)")
        return

    if transport_config.transport == HTTP_TRANSPORT:
        log.info(
            "server.listen",
            transport=transport_config.transport,
            host=transport_config.host,
            port=transport_config.port,
            auth="bearer",
        )
    server.run(transport=transport_config.transport)


if __name__ == "__main__":
    main()
