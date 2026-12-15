"""Media-stage regeneration after a level-2 content rewrite (#825).

Round 1 produces the media artifacts once and the runner records
``_media_stage_done`` on the shared gate context.  When a V gate fails and
level 2 rewrites the content from CW, that marker must be cleared: the old
audio/subtitles/video describe the old draft, so re-running V5 against them
can only reproduce the same failure.  Publish-only gates (``P*`` / H0) resume
at the failing gate with the content intact, so their media must NOT be
re-produced.

Both tests use a fake media stage that mirrors the runner's contract
(``_produce_media_assets`` returns early when ``_media_stage_done`` is set and
sets it in ``finally``) — no real TTS/ffmpeg.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from automedia.pipelines.gate_engine import GateEngine


class _FakeGate:
    """Lightweight gate stub: scripted verdicts, no BaseGate registration."""

    def __init__(
        self,
        name: str,
        mode: str,
        verdicts: list[bool],
        *,
        writes_content: str | None = None,
    ) -> None:
        self._name = name
        self._mode = mode
        self._verdicts = list(verdicts)
        self._writes_content = writes_content

    @property
    def gate_name(self) -> str:
        return self._name

    @property
    def failure_mode(self) -> str:
        return self._mode

    def execute(self, ctx: dict[str, Any]) -> dict[str, Any]:
        if self._writes_content is not None:
            ctx["content"] = self._writes_content
        passed = self._verdicts.pop(0) if self._verdicts else True
        result: dict[str, Any] = {"passed": passed, "gate": self._name}
        if not passed:
            result["error"] = "scripted failure"
        return result


def _media_stage(calls: list[int]) -> Callable[[dict[str, Any]], None]:
    """Fake media stage with the runner's one-shot marker contract."""

    def _stage(ctx: dict[str, Any]) -> None:
        if ctx.get("_media_stage_done"):
            return
        calls.append(1)
        ctx["_media_stage_done"] = True

    return _stage


def test_content_rewrite_reproduces_media() -> None:
    """V5 keeps failing → level 2 rewrites from CW → media stage runs again."""
    calls: list[int] = []
    engine = GateEngine(
        [
            _FakeGate("CW", "stop", [True, True], writes_content="draft-2"),
            _FakeGate("G0", "stop", [True, True]),
            _FakeGate("V5", "retry", [False, False]),
        ],
        media_stage=_media_stage(calls),
        max_quality_retries=0,
        max_regenerations=1,
    )

    ok, _results = engine.run({"topic": "test"})

    assert ok is False
    # Round 1 (before V5) + the post-rewrite sub-run (before V5 again).
    # Without clearing the marker the second call is a no-op and this is 1.
    assert len(calls) == 2


def test_publish_gate_resume_keeps_media() -> None:
    """P2 resumes at itself without a rewrite → media stage stays one-shot."""
    calls: list[int] = []
    engine = GateEngine(
        [
            _FakeGate("CW", "stop", [True, True], writes_content="draft-1"),
            _FakeGate("V5", "stop", [True, True]),
            _FakeGate("P2", "retry", [False, True]),
            _FakeGate("V6", "stop", [True]),
        ],
        media_stage=_media_stage(calls),
        max_quality_retries=0,
        max_regenerations=1,
    )

    ok, _results = engine.run({"topic": "test"})

    assert ok is True
    # The sub-run restarts at P2 and reaches V6, but the content did not
    # change: the media stage must short-circuit on the surviving marker.
    assert len(calls) == 1
