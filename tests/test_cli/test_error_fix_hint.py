"""§1.6 error contract: fix_hint / retryable on CLI and MCP error envelopes (#888)."""

from __future__ import annotations

import json

from automedia.cli.output import (
    AUTOMEDIA_CONFIG_MISSING,
    AUTOMEDIA_CREDENTIALS_MISSING,
    AUTOMEDIA_ERROR,
    AUTOMEDIA_UNKNOWN_PLATFORM,
    AUTOMEDIA_USAGE_ERROR,
    FIX_HINTS,
    RETRYABLE,
    error_envelope,
    output_error_json,
)
from automedia.mcp.mcp_error import MCPErrorCode, error_response

CLI_CODES = [
    AUTOMEDIA_ERROR,
    AUTOMEDIA_CONFIG_MISSING,
    AUTOMEDIA_CREDENTIALS_MISSING,
    AUTOMEDIA_UNKNOWN_PLATFORM,
    AUTOMEDIA_USAGE_ERROR,
]


class TestCliErrorEnvelopeContract:
    def test_every_known_code_has_table_entries(self) -> None:
        for code in CLI_CODES:
            assert FIX_HINTS.get(code), f"missing FIX_HINTS entry for {code}"
            assert isinstance(RETRYABLE.get(code), bool), f"missing RETRYABLE entry for {code}"

    def test_every_known_code_produces_fix_hint_and_retryable(self) -> None:
        for code in CLI_CODES:
            envelope = error_envelope(code, "boom")
            assert isinstance(envelope["fix_hint"], str)
            assert envelope["fix_hint"].strip()
            assert isinstance(envelope["retryable"], bool)
            assert envelope["status"] == "error"
            assert envelope["code"] == code
            assert envelope["error"] == "boom"

    def test_existing_hint_field_preserved(self) -> None:
        envelope = error_envelope(AUTOMEDIA_ERROR, "boom", hint="do this")
        assert envelope["hint"] == "do this"
        assert envelope["fix_hint"] == "do this"
        assert envelope["warnings"] == []

    def test_explicit_retryable_overrides_table(self) -> None:
        envelope = error_envelope(AUTOMEDIA_ERROR, "boom", retryable=True)
        assert envelope["retryable"] is True

    def test_unknown_code_gets_nonempty_fallback(self) -> None:
        envelope = error_envelope("AUTOMEDIA_NOT_A_REAL_CODE", "boom")
        assert isinstance(envelope["fix_hint"], str)
        assert envelope["fix_hint"].strip()
        assert envelope["retryable"] is False

    def test_output_error_json_includes_fix_hint(self, capsys) -> None:
        output_error_json("boom", code=AUTOMEDIA_CONFIG_MISSING)
        payload = json.loads(capsys.readouterr().out)
        assert payload["status"] == "error"
        assert payload["code"] == AUTOMEDIA_CONFIG_MISSING
        assert payload["error"] == "boom"
        assert isinstance(payload["fix_hint"], str)
        assert payload["fix_hint"].strip()
        assert isinstance(payload["retryable"], bool)


class TestMcpErrorResponseContract:
    def test_every_mcp_code_produces_fix_hint_and_retryable(self) -> None:
        for member in MCPErrorCode:
            response = error_response(member, "boom")
            error = response["error"]
            assert isinstance(error["fix_hint"], str)
            assert error["fix_hint"].strip(), f"empty fix_hint for {member}"
            assert isinstance(error["retryable"], bool)
            assert error["code"] == member.value
            assert error["resolution"]

    def test_unknown_string_code_gets_nonempty_fallback(self) -> None:
        response = error_response("NOT_A_REAL_CODE", "boom")
        error = response["error"]
        assert isinstance(error["fix_hint"], str)
        assert error["fix_hint"].strip()
        assert error["retryable"] is False

    def test_explicit_resolution_drives_fix_hint(self) -> None:
        response = error_response(MCPErrorCode.INVALID_PARAM, "boom", "use a valid id")
        assert response["error"]["fix_hint"] == "use a valid id"
        assert response["error"]["resolution"] == "use a valid id"
