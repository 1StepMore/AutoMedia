#!/bin/bash
# Healthcheck for AutoMedia MCP server
# Returns 0 if healthy, 1 if unhealthy
#
# Uses a two-phase check:
#   1. Fast pgrep pre-check — process must exist
#   2. Real MCP ping — server must respond to JSON-RPC ping

set -e

# ---------------------------------------------------------------------------
# Phase 1: Fast pre-check — is the process alive?
# ---------------------------------------------------------------------------
if ! pgrep -f "automedia.mcp.server" > /dev/null 2>&1; then
    echo "CRITICAL: automedia-mcp is not running"
    exit 1
fi

# ---------------------------------------------------------------------------
# Phase 2: Real MCP ping — is the server responsive?
# ---------------------------------------------------------------------------
# Send a JSON-RPC ping request via stdin.  If the server responds with a
# valid result the server is healthy.  The `timeout` prevents a hung
# server from blocking the healthcheck forever.
#
# `timeout` is GNU coreutils; macOS ships neither it nor `gtimeout` out of the
# box (see README "Platform support").  Resolve it when present and degrade to
# a plain invocation when it is not — a missing timeout must not turn a healthy
# server into CRITICAL.
PING_CMD=(python -m automedia.mcp.server)
if command -v timeout >/dev/null 2>&1; then
    PING_CMD=(timeout 5 "${PING_CMD[@]}")
elif command -v gtimeout >/dev/null 2>&1; then
    PING_CMD=(gtimeout 5 "${PING_CMD[@]}")
fi
RESPONSE=$(echo '{"jsonrpc":"2.0","method":"ping","id":1}' \
    | "${PING_CMD[@]}" 2>/dev/null \
    | head -1)

if echo "$RESPONSE" | grep -q '"result"'; then
    echo "OK: automedia-mcp is running"
    exit 0
else
    echo "CRITICAL: automedia-mcp is not responding"
    exit 1
fi
