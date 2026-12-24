"""Tests for the workflow-level MCP surface (Goal 3 · B).

The default advertised ``tools/list`` carries three meta tools while all 64
real tools stay registered and callable by name.  ``AUTOMEDIA_MCP_SURFACE=full``
restores the flat catalog.  All tests use synthetic data.
"""

from __future__ import annotations

import asyncio
from typing import Any

import pytest
from mcp.types import ListToolsRequest

from automedia.mcp.surface import (
    CATEGORIES,
    META_TOOL_NAMES,
    surface_mode,
)


def _advertised(server: Any) -> list[str]:
    """Tool names the low-level ``tools/list`` handler advertises."""

    async def _run() -> list[str]:
        handler = server._mcp_server.request_handlers[ListToolsRequest]
        result = await handler(None)
        return [tool.name for tool in result.root.tools]

    return asyncio.run(_run())


def _unwrap(raw: Any) -> dict[str, Any]:
    """Extract the structured payload from a FastMCP dispatcher result."""
    if isinstance(raw, tuple) and len(raw) == 2 and isinstance(raw[1], dict):
        return raw[1]
    structured = getattr(raw, "structuredContent", None)
    if isinstance(structured, dict):
        return structured
    if isinstance(raw, dict):
        return raw
    raise AssertionError(f"unexpected dispatcher result shape: {raw!r}")


@pytest.fixture()
def workflow_server(monkeypatch: pytest.MonkeyPatch) -> Any:
    """A server built in the default workflow surface."""
    monkeypatch.setenv("AUTOMEDIA_MCP_SURFACE", "workflow")
    from automedia.mcp.server import create_server

    return create_server()


@pytest.fixture()
def full_server(monkeypatch: pytest.MonkeyPatch) -> Any:
    """A server built in the flat (full) surface."""
    monkeypatch.setenv("AUTOMEDIA_MCP_SURFACE", "full")
    from automedia.mcp.server import create_server

    return create_server()


# ---------------------------------------------------------------------------
# Category coverage
# ---------------------------------------------------------------------------


def test_categories_partition_registered_tools(workflow_server: Any) -> None:
    """CATEGORIES' union equals the registered catalog, with no duplicates."""
    registered = set(workflow_server._tool_manager._tools)
    grouped = [name for names in CATEGORIES.values() for name in names]
    assert len(grouped) == len(set(grouped)), "a tool is listed in two categories"
    assert set(grouped) == registered
    assert len(registered) == 64


def test_meta_tools_are_not_registered(workflow_server: Any) -> None:
    """The meta tools are advertised but never enter the tool manager."""
    registered = set(workflow_server._tool_manager._tools)
    assert not (set(META_TOOL_NAMES) & registered)
    assert len(registered) == 64


# ---------------------------------------------------------------------------
# Advertised surface
# ---------------------------------------------------------------------------


def test_default_surface_advertises_only_meta_tools(workflow_server: Any) -> None:
    """Default ``tools/list`` returns exactly the three meta tools."""
    assert _advertised(workflow_server) == list(META_TOOL_NAMES)
    # ...but every real tool stays registered and callable.
    assert len(workflow_server._tool_manager._tools) == 64


def test_full_surface_advertises_flat_catalog(full_server: Any) -> None:
    """``full`` mode restores the flat 64-tool catalog."""
    advertised = _advertised(full_server)
    assert len(advertised) == 64
    assert set(advertised) == set(full_server._tool_manager._tools)


def test_surface_mode_aliases(monkeypatch: pytest.MonkeyPatch) -> None:
    """``full`` / ``legacy`` / ``flat`` all restore the flat surface."""
    for value in ("full", "legacy", "flat"):
        monkeypatch.setenv("AUTOMEDIA_MCP_SURFACE", value)
        assert surface_mode() == "full"
    monkeypatch.delenv("AUTOMEDIA_MCP_SURFACE", raising=False)
    assert surface_mode() == "workflow"


# ---------------------------------------------------------------------------
# Meta tools
# ---------------------------------------------------------------------------


def test_tools_discover_covers_all_64(workflow_server: Any) -> None:
    """``tools_discover`` reports every catalog tool exactly once."""
    payload = _unwrap(asyncio.run(workflow_server.call_tool("tools_discover", {})))
    assert payload["catalog_tools"] == 64
    listed = [
        tool["name"]
        for category in payload["categories"]
        for tool in category["tools"]
    ]
    assert len(listed) == 64
    assert set(listed) == set(workflow_server._tool_manager._tools)


def test_tools_discover_single_category(workflow_server: Any) -> None:
    """A category filter returns only that category's tools."""
    payload = _unwrap(
        asyncio.run(workflow_server.call_tool("tools_discover", {"category": "omni"}))
    )
    assert payload["category"] == "omni"
    assert {tool["name"] for tool in payload["tools"]} == set(CATEGORIES["omni"])


def test_tools_discover_unknown_category_errors(workflow_server: Any) -> None:
    """An unknown category returns a structured error."""
    payload = _unwrap(
        asyncio.run(workflow_server.call_tool("tools_discover", {"category": "nope"}))
    )
    assert payload["success"] is False
    assert "Unknown category" in payload["error"]


def test_tools_schema_returns_full_schema(workflow_server: Any) -> None:
    """``tools_schema`` returns the real tool's inputSchema."""
    payload = _unwrap(
        asyncio.run(workflow_server.call_tool("tools_schema", {"name": "run_pipeline"}))
    )
    assert payload["tool"] == "run_pipeline"
    schema = payload["inputSchema"]
    assert schema["type"] == "object"
    assert "topic" in schema["properties"]
    assert "topic" in schema["required"]


def test_tools_schema_unknown_tool_errors(workflow_server: Any) -> None:
    """An unknown schema target returns a structured error."""
    payload = _unwrap(
        asyncio.run(workflow_server.call_tool("tools_schema", {"name": "nope"}))
    )
    assert payload["success"] is False
    assert "Unknown tool" in payload["error"]


def test_tools_call_dispatches_real_tool(workflow_server: Any) -> None:
    """``tools_call`` reaches a real tool by name."""
    payload = _unwrap(
        asyncio.run(
            workflow_server.call_tool(
                "tools_call", {"name": "health_check", "arguments": {}}
            )
        )
    )
    assert payload["status"] == "ok"
    assert payload["tools_count"] == 64


def test_tools_call_unknown_name_errors(workflow_server: Any) -> None:
    """An unknown ``tools_call`` target returns a structured error."""
    payload = _unwrap(
        asyncio.run(
            workflow_server.call_tool(
                "tools_call", {"name": "nope", "arguments": {}}
            )
        )
    )
    assert payload["success"] is False
    assert "Unknown tool" in payload["error"]


def test_tools_call_rejects_nested_meta_tool(workflow_server: Any) -> None:
    """Meta tools cannot be nested through ``tools_call``."""
    payload = _unwrap(
        asyncio.run(
            workflow_server.call_tool(
                "tools_call", {"name": "tools_call", "arguments": {}}
            )
        )
    )
    assert payload["success"] is False
    assert "Cannot nest" in payload["error"]


def test_hidden_tool_still_callable_by_name(workflow_server: Any) -> None:
    """A tool hidden from ``tools/list`` is still reachable by direct dispatch."""
    payload = _unwrap(asyncio.run(workflow_server.call_tool("get_config", {})))
    assert "config" in payload
