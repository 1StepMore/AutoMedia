"""Shared pytest fixtures and configuration for AutoMedia E2E tests.

All fixtures produce synthetic data — zero production project data.
"""

from __future__ import annotations

import errno
import ipaddress
import os
import socket
from collections.abc import Generator
from pathlib import Path
from typing import Any

import pytest

# Legacy tests mock the live LLM provider; keep them on the llm engine path
# while src defaults to engine=agent (#915). Tests asserting the default must
# clear this env var explicitly (monkeypatch.delenv).
os.environ.setdefault("AUTOMEDIA_LLM_ENGINE", "llm")

# ---------------------------------------------------------------------------
# pytest hooks
# ---------------------------------------------------------------------------


def pytest_configure(config: pytest.Config) -> None:
    """Register custom markers and warning filters."""

    config.addinivalue_line("markers", "e2e: end-to-end pipeline integration tests")
    config.addinivalue_line("markers", "redline: red-line enforcement tests")
    config.addinivalue_line("markers", "slow: tests that take more than a few seconds")
    config.addinivalue_line("markers", "smoke: quick smoke tests for fast feedback")
    config.addinivalue_line("markers", "cruel: cruel acceptance tests requiring real API access")
    # Suppress RL7 warnings for test-only gate names (single-letter-prefix
    # test gates like G99, D99 are not in failure_modes.py — expected).
    config.addinivalue_line(
        "filterwarnings",
        "ignore:Gate '[A-Z][0-9]+' is registered but missing from FAILURE_MODES",
    )


# ---------------------------------------------------------------------------
# Environment-leak guard
# ---------------------------------------------------------------------------

_ENV_WATCHLIST: tuple[str, ...] = (
    "AUTOMEDIA_MASTER_KEY",
    "AUTOMEDIA_FAKE_LLM",
    "AUTOMEDIA_LLM_API_KEY",
    "AUTOMEDIA_CONFIG_DIR",
    # Omni MCP adapters read these to decide validate_env(); an import-time
    # write leaks into tests that assert the variable is absent (#518).
    "MCP_ALLOWED_DIRECTORIES",
    "OL_MCP_ALLOWED_DIRS",
    "OPP_MCP_ALLOWED_DIRS",
    "ORF_MCP_ALLOWED_DIRS",
)
"""Environment variables the leak guard watches.

pytest collects and imports every test module up front, then runs the whole
session in one process.  A raw ``os.environ[name] = value`` executed at module
import time survives for the rest of the session and silently leaks into every
later test — the account-MCP modules used to set ``AUTOMEDIA_MASTER_KEY`` at
import time, which broke tests asserting the variable is absent.  Use
``monkeypatch.setenv`` / ``monkeypatch.delenv`` (auto-restored) instead.

The guard detects *import-time* mutations only: it snapshots the watched vars
in ``pytest_sessionstart`` (before collection) and re-checks them in
``pytest_collection_finish`` (after every test module has been imported but
before any test runs).  It deliberately does NOT police per-test mutations —
product code legitimately sets some of these (e.g. ``AUTOMEDIA_CONFIG_DIR`` in
``scripts/validation_run_affected.py``), so a per-test failure guard would
produce false positives.
"""

_session_env_baseline: dict[str, str | None] = {}


def pytest_sessionstart(session: pytest.Session) -> None:
    """Snapshot watched env vars before collection imports any test module.

    The snapshot must happen here rather than in a session-scoped fixture:
    pytest imports every test module during collection, before the first
    fixture is set up, so an import-time mutation would already be baked into
    a fixture-captured baseline.  ``pytest_sessionstart`` runs before
    collection, so it records the real pre-session environment.
    """
    _session_env_baseline.clear()
    for name in _ENV_WATCHLIST:
        _session_env_baseline[name] = os.environ.get(name)


def pytest_collection_finish(session: pytest.Session) -> None:
    """Abort the session if collection mutated a watched env var.

    Runs after every test module has been imported (collection end) but before
    any test executes.  An import-time ``os.environ`` write is the defect class
    this guard targets: it leaks into every subsequent test in the session.
    """
    leaked = [
        name for name in _ENV_WATCHLIST if os.environ.get(name) != _session_env_baseline.get(name)
    ]
    if not leaked:
        return
    detail = "\n".join(
        f"  {name}: {_session_env_baseline.get(name)!r} -> {os.environ.get(name)!r}"
        for name in leaked
    )
    pytest.exit(
        "Environment-leak guard: a watched variable was mutated at import time "
        "during collection:\n"
        f"{detail}\n"
        "A watchlist var mutated at import time leaks into every test of the "
        "session; move it into a fixture (monkeypatch.setenv) or set it in "
        "pytest_sessionstart-documented config.",
        returncode=1,
    )


# ---------------------------------------------------------------------------
# Hermetic network guard
# ---------------------------------------------------------------------------

_LOCAL_CONNECT_HOSTNAMES: frozenset[str] = frozenset({"localhost", ""})
"""Hostnames that always count as the local machine for the network guard."""

_SocketAddress = tuple[Any, ...] | str | bytes
"""Address shapes accepted by :meth:`socket.socket.connect` (INET tuple / UNIX path)."""

_real_socket_connect = socket.socket.connect
"""The unpatched :meth:`socket.socket.connect`, captured before any patch."""

_network_guard_state: dict[str, bool] = {"active": False}


def _is_local_connect_target(address: _SocketAddress) -> bool:
    """Return whether *address* targets the local machine.

    ``AF_UNIX`` addresses are ``str``/``bytes`` paths and are local by
    definition.  ``AF_INET``/``AF_INET6`` addresses are tuples whose first
    element is the host: ``localhost`` and any loopback IP literal
    (``127.0.0.0/8``, ``::1``) are local; every other host is external.
    """
    if isinstance(address, (str, bytes)):
        return True
    if not isinstance(address, tuple) or not address:
        return True
    host = address[0]
    if isinstance(host, bytes):
        host = host.decode("ascii", errors="ignore")
    host = str(host)
    if host in _LOCAL_CONNECT_HOSTNAMES:
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def _guarded_connect(self: socket.socket, address: _SocketAddress) -> None:
    """Refuse connects to non-local hosts during the test session.

    Raises ``ConnectionRefusedError`` (``errno.ECONNREFUSED``) — the same
    failure a dead proxy produces — so the hermetic test session behaves
    exactly like the measured "LLM provider unreachable" regime while every
    real client code path (retry, provider fallback, error classification)
    still runs.  Local connects are delegated unchanged.
    """
    if self.family in (socket.AF_INET, socket.AF_INET6) and not _is_local_connect_target(address):
        raise ConnectionRefusedError(
            errno.ECONNREFUSED,
            "Hermetic test guard: outbound network access is disabled. "
            "Request the `allow_network` fixture if this test genuinely "
            "needs to reach a non-local host.",
        )
    _real_socket_connect(self, address)


@pytest.fixture(scope="session", autouse=True)
def _hermetic_network_guard() -> Generator[None, None, None]:
    """Block outbound socket connects to non-loopback hosts for the session.

    Why
    ---
    With a live LLM provider configured, ``python3 -m pytest`` issues real
    ``openai``/``httpx`` calls (background ``mode="auto"`` pipelines, the topic
    ``HotCollector``, the cron ``pool-collect`` job).  When the provider answers
    or holds the socket open the suite becomes slow, non-deterministic, and can
    hang inside a blocking SSL read that pytest-timeout's ``thread`` method
    cannot interrupt.  The suite is only reliably green in the measured
    "provider unreachable" regime (``4636 passed``), which is precisely a
    refused ``socket.connect``.

    This session-scoped, autouse guard reproduces that regime in-process: it
    patches :meth:`socket.socket.connect` to raise ``ConnectionRefusedError``
    for any non-loopback target.  It patches **no** ``automedia`` function, so
    tests that mock or inspect ``llm_complete`` /
    ``_structured_completion_with_fallback`` behaviour are unaffected.

    Loopback (``localhost``, ``127.0.0.0/8``, ``::1``) and ``AF_UNIX`` sockets
    remain reachable, so tests that start local servers (e.g. the OAuth2
    localhost callback server) keep working.

    Opt-out
    -------
    Request the ``allow_network`` fixture in a test that must make a genuine
    external connection.  Keep the exemption as narrow as possible.
    """
    socket.socket.connect = _guarded_connect  # type: ignore[assignment]
    _network_guard_state["active"] = True
    try:
        yield
    finally:
        socket.socket.connect = _real_socket_connect  # type: ignore[assignment]
        _network_guard_state["active"] = False


@pytest.fixture()
def allow_network() -> Generator[None, None, None]:
    """Lift :func:`_hermetic_network_guard` for the duration of one test.

    Use sparingly: lifting the guard means the test can reach the public
    network, which the rest of the suite deliberately treats as unreachable.
    """
    socket.socket.connect = _real_socket_connect  # type: ignore[assignment]
    try:
        yield
    finally:
        if _network_guard_state["active"]:
            socket.socket.connect = _guarded_connect  # type: ignore[assignment]


# ---------------------------------------------------------------------------
# Directory fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def _gate_registry_isolation() -> Generator[None, None, None]:
    """Save and restore :class:`GateRegistry` state between tests.

    ``GateRegistry`` is a singleton — concrete :class:`BaseGate` subclasses
    (including test-only ones like ``_AlwaysPassGate``) register themselves
    via ``__init_subclass__``.  Without isolation the registry state leaks
    across test files, causing false ``KeyError`` duplicates or phantom
    registrations.
    """
    from automedia.gates.base import GateRegistry

    registry = GateRegistry()
    saved = dict(registry._registry)  # intentional test isolation
    yield
    registry._registry.clear()
    registry._registry.update(saved)


@pytest.fixture(autouse=True)
def _correlation_id_isolation() -> Generator[None, None, None]:
    """Save and restore the structlog contextvar context between tests.

    ``bind_correlation_id`` binds into a thread-wide contextvar, and the
    runner/tools bind without unbinding.  Now that MCP envelopes carry the
    bound ``trace_id`` (issue #13), a leaked id would make exact-shape
    assertions order-dependent; snapshotting the context keeps each test
    hermetic.
    """
    import structlog.contextvars

    saved = structlog.contextvars.get_contextvars()
    yield
    structlog.contextvars.clear_contextvars()
    structlog.contextvars.bind_contextvars(**saved)


@pytest.fixture(autouse=True)
def _path_isolation() -> Generator[None, None, None]:
    """Save and restore ``PATH`` between tests.

    The validation harness prepends its stub-bin directory to
    ``os.environ["PATH"]`` so pipeline subprocesses resolve the committed
    stand-in ``ffmpeg``/``ffprobe``/``whisper`` binaries. That prepend is
    intentionally permanent for a CLI process, but in-process it outlives the
    test that set ``AUTOMEDIA_VALIDATION_STUB_BIN``: later tests (e.g. the
    real ``ffprobe`` integration probe) then resolve the stub, whose
    ``ffprobe`` prints a bare duration instead of JSON. Snapshotting ``PATH``
    keeps each test hermetic without weakening the harness.
    """
    saved = os.environ.get("PATH", "")
    yield
    os.environ["PATH"] = saved


@pytest.fixture(autouse=True)
def _hermetic_user_home(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Generator[None, None, None]:
    """Redirect ``Path.home()`` to a temp home and isolate the tools dir.

    Two real-machine leak paths need closing for every test:

    * ``Path.home()``-derived state — ``~/.automedia`` (pins written by a real
      pipeline run via :mod:`automedia.core.tool_paths`, model config, audit
      logs) must never be read or written by a test. Tests that mock home
      themselves simply replace this mock (``monkeypatch`` restores both).
    * ``AUTOMEDIA_TOOLS_DIR`` — the own tools directory
      (:func:`automedia.core.tool_paths.find_tool`, #510) points at a real
      ffmpeg on dev machines; a test without this would resolve the real
      binary instead of its stubs, and a tools-dir hit would persist a pin.

    ``AUTOMEDIA_CONFIG_DIR`` is deliberately NOT set: default-resolution
    tests assert the ``Path.home()/.automedia`` behavior, and the home mock
    above already lands that inside the fake home.
    """
    # A system temp dir, not *tmp_path*: tests that assert the exact contents
    # of *tmp_path* (e.g. project-init dir counts) must not see the fake home.
    import shutil
    import tempfile

    fake_home = Path(tempfile.mkdtemp(prefix="automedia-test-home-"))
    (fake_home / ".automedia").mkdir(parents=True)
    # A test that redirects home via raw env vars (HOME/USERPROFILE) must be
    # honored — the model-config scope guard (#208) simulates a *real* user
    # dir exactly that way and expects writes there to be refused.
    _env_home_key = "USERPROFILE" if os.name == "nt" else "HOME"
    _real_env_home = os.environ.get(_env_home_key, "")
    _real_norm = os.path.normpath(_real_env_home).lower() if _real_env_home else ""

    def _fake_expanduser(path: str) -> str:
        # Both home seams must land on the same fake home: tests in this suite
        # mock Path.home() or os.path.expanduser interchangeably (the config
        # layering tests patch the latter), and get_user_config_dir() goes
        # through whichever the patch chain leaves active.
        env_home = os.environ.get(_env_home_key, "")
        if env_home and _real_norm and os.path.normpath(env_home).lower() != _real_norm:
            honored = os.path.normpath(env_home)
            if path == "~":
                return honored
            if path.startswith("~/") or path.startswith("~\\"):
                return os.path.join(honored, path[2:])
        if path == "~":
            return str(fake_home)
        if path.startswith("~/") or path.startswith("~\\"):
            return os.path.join(str(fake_home), path[2:])
        return path

    monkeypatch.setattr(os.path, "expanduser", _fake_expanduser)
    # Path.home() must follow the expanduser seam (not a hard-coded value):
    # tests patch either one, and both have to agree on the fake home.
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: Path(os.path.expanduser("~"))))
    # The ``.env`` overlay is parsed once and cached process-wide, so whichever
    # test first touches it decides the LLM model every later test sees. A dev
    # machine has ~/.automedia/.env with real provider keys and a local model,
    # which is why assertions about the shipped defaults read that machine's
    # config instead of the code (issue #780). Reset it inside the fake home.
    from automedia.core.env_overlay import reset_dotenv_overlay_cache

    reset_dotenv_overlay_cache()
    saved_tools_dir = os.environ.get("AUTOMEDIA_TOOLS_DIR")
    os.environ["AUTOMEDIA_TOOLS_DIR"] = str(tmp_path / "tools")
    try:
        yield
    finally:
        if saved_tools_dir is None:
            os.environ.pop("AUTOMEDIA_TOOLS_DIR", None)
        else:
            os.environ["AUTOMEDIA_TOOLS_DIR"] = saved_tools_dir
        shutil.rmtree(fake_home, ignore_errors=True)


@pytest.fixture(autouse=True)
def _no_mock_paths_in_cwd() -> Generator[None, None, None]:
    """Fail any test that leaves a ``MagicMock``-repr path in the CWD.

    Why
    ---
    ``run_full_pipeline`` hands ``project.project_dir`` to the gate-report
    writer and to ``PipelineHistoryHook``, and both build real filesystem paths
    from it. A test that patches :class:`Project` but forgets to set
    ``project_dir`` leaves a ``MagicMock`` there. ``str()`` of that mock is its
    ``repr``, which contains no ``/``, so it becomes a *relative* path and the
    writes land in the current working directory instead of a temp dir.

    The damage is invisible to ``git status``: ``.gitignore`` swallows the
    leaves — ``.automedia/`` matches the history db and the bare ``0[1-6]_*/``
    rule matches ``05_review/`` at any depth — so repeated suite runs silently
    accumulated 109 stray directories in the repository root.

    Scope
    -----
    Only ``MagicMock``-repr names are rejected. A test that legitimately creates
    a real directory in the CWD is unaffected, so this cannot be used to launder
    arbitrary filesystem side effects; it pins exactly the mock-as-path defect.

    Fix the test, not the guard: set ``project_dir`` to a real path (the
    ``tmp_path`` fixture is already a parameter in most such tests).
    """
    before = set(os.listdir("."))
    yield
    created = set(os.listdir(".")) - before
    leaked = sorted(
        name for name in created if name == "MagicMock" or name.startswith("<MagicMock")
    )
    if leaked:
        pytest.fail(
            "Test wrote MagicMock-repr paths into the CWD: "
            + ", ".join(repr(name) for name in leaked)
            + ". A patched Project left project_dir as a MagicMock, so str() of "
            "its repr became a relative path. Set "
            "mock_proj.project_dir = str(tmp_path / ...) in the test.",
            pytrace=False,
        )


@pytest.fixture()
def tmp_project_dir(tmp_path: Path) -> Path:
    """Create a temporary project directory with basic structure.

    Returns the ``tmp_path`` so tests can build on it.
    """
    (tmp_path / "output").mkdir()
    (tmp_path / "assets").mkdir()
    (tmp_path / ".automedia").mkdir()
    return tmp_path


@pytest.fixture()
def mock_config_dir(tmp_path: Path) -> Path:
    """Create a temporary configuration directory with a minimal config file.

    Returns the directory path.
    """
    config_dir = tmp_path / ".automedia"
    config_dir.mkdir(exist_ok=True)
    config_file = config_dir / "config.yaml"
    config_file.write_text(
        "brand: TestBrand\ntenant_id: test\nmode: auto\n",
        encoding="utf-8",
    )
    return config_dir


# ---------------------------------------------------------------------------
# Sample data fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def sample_topic() -> str:
    """A safe synthetic topic that passes TopicSelectionGate."""
    return "AI technology trends in 2025"


@pytest.fixture()
def sample_brand_profile() -> dict[str, Any]:
    """Synthetic brand profile — no real brand data."""
    return {
        "brand_name": "TestBrand",
        "brand_aliases": ["TB", "Test B"],
        "brand_identity": "AI内容生产",
        "tone": "professional",
        "cta_principles": [
            "Include clear call-to-action in every piece",
            "Link to product demo page",
            "Use action verbs: 立即体验, 免费试用",
        ],
        "blocked_words": ["竞品A", "竞品B"],
    }


@pytest.fixture()
def sample_source_data() -> dict[str, Any]:
    """Synthetic source data for fact-check gate."""
    return {
        "url": "https://example.com/ai-trends-2025",
        "published_date": "2025-06-01T00:00:00+00:00",
        "key_numbers": {
            "market_size": "$150 billion",
            "growth_rate": "35%",
        },
        "entities": ["OpenAI", "Google", "Microsoft"],
        "quotes": [
            "AI will transform every industry",
        ],
        "reference_text": "example.com",
    }


@pytest.fixture()
def sample_gate_context(
    sample_topic: str,
    sample_brand_profile: dict[str, Any],
    sample_source_data: dict[str, Any],
) -> dict[str, Any]:
    """Synthetic gate context suitable for the full pipeline.

    Uses ``_mock_results`` to drive deterministic gate outputs without
    calling any LLM or external service.
    """
    _pass = {"passed": True, "detail": "mock-pass"}
    _all_pass = dict.fromkeys(
        [
            # pre-gate
            "topic_not_charity",
            "topic_not_gov_tool",
            "topic_not_investment",
            "topic_not_finance",
            "topic_not_entertainment",
            "topic_length_valid",
            # G0
            "source_trace",
            "number_verification",
            "timeline",
            "quotes",
            "entities",
            # G1
            "overused_adverbs",
            "hollow_intros",
            "vague_subjects",
            "filler_connectors",
            "long_conjunctions",
            "template_conclusions",
            "overacademic_vocabulary",
            "absolute_assertions",
            "repetitive_structures",
            # G2
            "clarity",
            "tone",
            "so_what",
            "evidence",
            "specificity",
            # G3
            "brand_name_present",
            "cta_present",
            "brand_identity",
            "blocked_words_absent",
            "cta_direction_sync",
            "bridge_sentence",
            # G4
            "title_length",
            "digest_length",
            "no_markdown",
            "cover_exists",
            "tag_count",
            "body_image_count",
            "sensitive_words",
            # G5
            "tag_integrity",
            "no_markdown",
            "tag_count",
            # V0
            "lint_errors",
            "lint_warnings",
            "syntax_valid",
            # V1
            "mid_frame_valid",
            "end_silence_valid",
            "all_entries_passed",
            "red_line_6",
            # V2
            "whisper_transcription",
            "transcription_length",
            "md5_integrity",
            "red_line_7",
            # V3
            "keyword_coverage",
            "source_alignment",
            "no_hallucination",
            # V4
            "voice_id_match",
            "speaking_rate",
            "voice_consistency",
            # V5
            "whisper_vs_srt_diff",
            "srt_not_empty",
            "whisper_not_empty",
            # V6
            "subtitle_region_brightness",
            "subtitle_region_contrast",
            "subtitle_visible",
            "red_line_5",
            # V7
            "file_exists",
            "file_size_valid",
            "md5_verified",
            "whisper_full",
            "format_valid",
            "duration_valid",
            # L1
            "topic_present",
            "content_present",
            "media_paths_valid",
            "platform_valid",
            "version_valid",
            "timestamp_valid",
            # L2
            "archive_status",
            "force_flag",
            "archive_path_exists",
            "archive_metadata_complete",
            "archive_version_valid",
            "output_directory_exists",
            # L3
            "all_platforms_present",
            "no_platform_splitting",
            "material_integrity",
            "cross_platform_consistency",
            "format_completeness",
            "metadata_integrity",
        ],
        _pass,
    )

    return {
        # Shared
        "topic": sample_topic,
        "content": (
            "TestBrand delivers AI内容生产 solutions. "
            "立即体验 our platform for free. "
            "Contact us to learn more about how we can help."
        ),
        "brand_profile": sample_brand_profile,
        "source_data": sample_source_data,
        "_mock_results": _all_pass,
        "decision_mode": "build",
        # pre-gate
        # (topic is already set above)
        # G4 — WeChat checklist
        "title": "AI趋势",
        "digest": "AI trends 2025 overview",
        "cover_image": "https://example.com/cover.jpg",
        "tags": ["AI", "tech", "trends", "2025", "innovation"],
        "body_images": [
            "<img src='a.jpg'>",
            "<img src='b.jpg'>",
            "<img src='c.jpg'>",
            "<img src='d.jpg'>",
        ],
        # G5 — HTML hard
        # (content and tags already set)
        # V0 — Lint
        "lint_result": {"errors": 0, "warnings": 0, "syntax_ok": True},
        # V1 — Vision QA
        "entries": [
            {
                "mid_frame_path": f"/synthetic/frame_{i}.png",
                "end_silence_frame_path": f"/synthetic/end_{i}.png",
                "qa_passed": True,
                "checked": True,
            }
            for i in range(5)
        ],
        # V2 — Pre-send whisper
        "transcription": "Full audio transcription text for testing purposes.",
        "audio_path": "/synthetic/test_audio.mp3",
        "expected_md5": "",
        "full_audio": True,
        # V3 — Content semantic
        "source_keywords": ["AI", "technology", "trends", "2025", "production"],
        "content_keywords": ["AI", "technology", "trends", "2025", "production"],
        "source_texts": [
            "Source 1 about AI trends in 2025.",
            "Source 2 about content production.",
            "Source 3 about technology advances.",
        ],
        # V4 — TTS brand asset
        "voice_id": "brand_voice_001",
        "expected_voice_id": "brand_voice_001",
        "speaking_rate": 1.0,
        "segments": [
            {"voice_params": {"pitch": 0, "rate": 1.0}},
            {"voice_params": {"pitch": 0, "rate": 1.0}},
        ],
        # V5 — MP3 vs SRT
        "whisper_text": "Hello world, this is a test transcription.",
        "srt_text": (
            "1\n00:00:00,000 --> 00:00:02,000\nHello world, this is a test transcription.\n"
        ),
        # V6 — Subtitle render
        "avg_brightness": 128,
        "contrast": 150,
        "opacity": 1.0,
        "pixel_valid": True,
        # V7 — 6-step hard
        "required_files": [],
        "file_sizes": {},
        "md5_records": {},
        "whisper_full_audio": True,
        "actual_format": "mp4",
        "expected_format": "mp4",
        "actual_duration": 120.0,
        "expected_duration_min": 60.0,
        "expected_duration_max": 180.0,
        # L1 — Publish log schema
        "publish_log": {
            "topic": sample_topic,
            "content": "Test article content for publish log.",
            "media_paths": ["/synthetic/output/video.mp4"],
            "platform": "wechat",
            "version": "1.0",
            "created_at": "2025-06-01T12:00:00",
        },
        # L2 — Archive validation
        "archive_status": "published",
        "force": True,
        "archive_path": "/synthetic/archive.zip",
        "archive_metadata": {
            "title": "AI Trends 2025",
            "platform": "wechat",
            "created_at": "2025-06-01T12:00:00",
        },
        "output_dir": "/synthetic/output",
        # L3 — Platform integrity
        "platforms": ["wechat", "weibo"],
        "expected_platforms": ["wechat", "weibo"],
        "unified_content": "Unified content body for all platforms.",
        "media_files": [],
        "file_paths": [],
        "formats": ["mp4", "txt", "json"],
        "required_formats": ["mp4", "txt", "json"],
    }


# ---------------------------------------------------------------------------
# LLM mock fixture for LLM-driven gate tests (G0/G2)
# ---------------------------------------------------------------------------


@pytest.fixture()
def llm_mock() -> dict[str, Any]:
    """Fixture providing LLM mock helpers for gate tests.

    Returns a dict with three keys:

    ``response``
        :func:`tests.mock_llm.mock_llm_response` — mock LLM to return a
        given Pydantic model instance.
    ``failure``
        :func:`tests.mock_llm.mock_llm_failure` — simulate LLM API
        failure to force deterministic fallback.
    ``assert_called``
        :func:`tests.mock_llm.assert_llm_called` — assert the LLM was
        called an expected number of times.

    Example
    -------
    >>> def test_my_gate(llm_mock):
    ...     from automedia.gates.llm_helpers import G0CheckResult
    ...     data = G0CheckResult(passed=True, issues=[])
    ...     with llm_mock["response"](data):
    ...         # gate code that calls llm_complete_structured_safe
    ...         pass
    """
    from tests.mock_llm import (
        assert_llm_called,
        mock_llm_failure,
        mock_llm_response,
    )

    return {
        "response": mock_llm_response,
        "failure": mock_llm_failure,
        "assert_called": assert_llm_called,
    }
