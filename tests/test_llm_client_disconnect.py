"""Peer-disconnect and hung-peer bounds (issue #733 regression).

A provider that dies mid-run must not stall the pipeline: the LLM call
cascade (SDK timeout × transparent retries × tenacity × structured
fallback) previously had no socket-level bound when ``AUTOMEDIA_LLM_TIMEOUT``
was unset, hanging 45+ minutes on CLOSE_WAIT sockets.  These tests run the
real client stack against local loopback servers (exempt from the conftest
hermetic network guard) that reproduce the two pathological peer behaviors:

* **accept-and-close** — the peer RSTs/finishes immediately (the #733
  incident path): the call must fail fast with the wrapped ``LLMError``.
* **accept-never-respond** — the peer accepts but never writes a byte: the
  configured timeout plus the tenacity wall-clock stop must bound the call
  to roughly one attempt instead of ``timeout × max_attempts``.
"""

from __future__ import annotations

import socket
import threading
import time
from typing import Any

import pytest

from automedia.core.llm_client import LLMError, llm_complete


class _ClosingServer:
    """Local TCP server that accepts a connection and closes it at once."""

    def __init__(self) -> None:
        self._listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._listener.bind(("127.0.0.1", 0))
        self._listener.listen(5)
        self.port: int = self._listener.getsockname()[1]
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._serve, daemon=True)
        self._thread.start()

    def base_url(self) -> str:
        return f"http://127.0.0.1:{self.port}/v1"

    def _serve(self) -> None:
        self._listener.settimeout(0.2)
        while not self._stop.is_set():
            try:
                conn, _addr = self._listener.accept()
            except (TimeoutError, OSError):
                continue
            # Accept, then drop immediately — the CLOSE_WAIT shape from #733.
            conn.close()

    def close(self) -> None:
        self._stop.set()
        self._thread.join(timeout=2)
        self._listener.close()


class _SilentServer:
    """Local TCP server that accepts and never sends a response byte."""

    def __init__(self) -> None:
        self._listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._listener.bind(("127.0.0.1", 0))
        self._listener.listen(5)
        self.port: int = self._listener.getsockname()[1]
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._serve, daemon=True)
        self._thread.start()

    def base_url(self) -> str:
        return f"http://127.0.0.1:{self.port}/v1"

    def _serve(self) -> None:
        self._listener.settimeout(0.2)
        while not self._stop.is_set():
            try:
                conn, _addr = self._listener.accept()
            except (TimeoutError, OSError):
                continue
            # Hold the connection open without responding; close on shutdown.
            try:
                conn.settimeout(0.2)
                while not self._stop.is_set():
                    try:
                        data = conn.recv(4096)
                    except TimeoutError:
                        continue
                    if not data:
                        break
            except OSError:
                pass
            finally:
                conn.close()

    def close(self) -> None:
        self._stop.set()
        self._thread.join(timeout=2)
        self._listener.close()
        return None


def _config(base_url: str, **overrides: Any) -> dict[str, Any]:
    spec: dict[str, Any] = {
        "provider": "openai",
        "model": "test-model",
        "api_key": "sk-test-not-real",
        "base_url": base_url,
        "temperature": 0.0,
        "max_tokens": 10,
    }
    spec.update(overrides)
    return {"llm": {"text_generation": spec}}


@pytest.fixture(autouse=True)
def _no_fake_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep the real client path — fake mode would short-circuit the network."""
    monkeypatch.delenv("AUTOMEDIA_FAKE_LLM", raising=False)


def test_accept_and_close_endpoint_fails_fast_with_llm_error() -> None:
    """The #733 incident path: peer accepts then disconnects at once.

    The call must end with the wrapped chain error within seconds — never
    minutes of CLOSE_WAIT with no verdict.
    """
    server = _ClosingServer()
    try:
        start = time.monotonic()
        with pytest.raises(LLMError, match="LLM completion failed"):
            llm_complete("hello", config=_config(server.base_url()))
        elapsed = time.monotonic() - start
    finally:
        server.close()
    assert elapsed < 60, f"peer disconnect must fail fast, not hang (took {elapsed:.1f}s)"


def test_silent_endpoint_bounded_by_configured_timeout() -> None:
    """A peer that accepts but never answers is cut by the configured timeout.

    With ``timeout=2`` the tenacity wall-clock stop spends the whole budget
    on the first hung attempt instead of stacking ``2s × 3 attempts``.
    """
    server = _SilentServer()
    try:
        start = time.monotonic()
        with pytest.raises(LLMError, match="LLM completion failed"):
            llm_complete("hello", config=_config(server.base_url(), timeout=2))
        elapsed = time.monotonic() - start
    finally:
        server.close()
    # One hung attempt (2s) + jitter slack; the old stack would have burned
    # three attempts plus SDK transparent retries on top.
    assert elapsed < 20, f"hung peer must be bounded by the timeout (took {elapsed:.1f}s)"
