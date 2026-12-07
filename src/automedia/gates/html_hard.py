"""G5 HTML Hard Gate — structural HTML integrity checks.

Checks:
    1. tag_integrity    — basic HTML tags are properly opened/closed
    2. no_markdown      — HTML text nodes contain no Markdown artifacts
    3. tag_count        — tags list ≥ 5 (skipped when no tags were supplied)

Issue #763: the three checks used to be unreliable — tag_integrity only compared
per-tag open/close counts (so misordered nesting such as
``<div><span>hi</div></span>`` passed), no_markdown scanned the raw HTML
(so ``<h1>标题</h1>`` could trip the ``^#{1,6}\\s`` rule), and an empty ``tags``
list (the default from ``publish_gate_wiring``) hard-failed the stop-mode gate.
"""

from __future__ import annotations

import re
from html.parser import HTMLParser
from typing import Any

from structlog import get_logger

from automedia.gates._context import GateContext
from automedia.gates._result import CheckResult, build_gate_result
from automedia.gates.base import BaseGate
from automedia.gates.helpers import apply_mock_overrides

log = get_logger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

_CHECK_NAMES: list[str] = [
    "tag_integrity",
    "no_markdown",
    "tag_count",
]

# Markdown artifacts that should NOT appear in rendered HTML
_MARKDOWN_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"^#{1,6}\s", re.MULTILINE),
    re.compile(r"\*\*[^*]+\*\*"),
    re.compile(r"(?m)^[-*]\s"),
    re.compile(r"(?m)^\d+\.\s"),
    re.compile(r"!\[.*?\]\(.*?\)"),
    re.compile(r"\[.*?\]\(.*?\)"),
    re.compile(r"`[^`]+`"),
    re.compile(r"```"),
    re.compile(r"~~.*?~~"),
]

# Tags that are expected to appear paired in well-formed HTML
_PAIRED_TAGS: list[str] = [
    "html",
    "head",
    "body",
    "div",
    "p",
    "span",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "ul",
    "ol",
    "li",
    "table",
    "tr",
    "td",
    "th",
    "a",
    "strong",
    "em",
    "b",
    "i",
    "u",
    "section",
    "article",
    "header",
    "footer",
    "nav",
    "main",
    "aside",
    "blockquote",
    "form",
    "label",
    "select",
    "option",
    "textarea",
]

# Tags that are self-closing (void elements)
_VOID_TAGS: set[str] = {
    "br",
    "hr",
    "img",
    "input",
    "meta",
    "link",
    "area",
    "base",
    "col",
    "embed",
    "source",
    "track",
    "wbr",
}

_PAIRED_TAG_SET: set[str] = set(_PAIRED_TAGS)
_HEADING_TAGS: set[str] = {"h1", "h2", "h3", "h4", "h5", "h6"}
_RAW_TEXT_TAGS: set[str] = {"script", "style"}


# ---------------------------------------------------------------------------
# HTML parsers
# ---------------------------------------------------------------------------


class _TagStructureParser(HTMLParser):
    """Validate nesting of the paired tags with an explicit stack.

    Only tags in :data:`_PAIRED_TAGS` are tracked; void elements never enter
    the stack, and explicitly self-closed tags (``<div/>``) are ignored.
    """

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._stack: list[tuple[str, int, int]] = []
        self.mismatched: list[str] = []
        self.unclosed: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in _VOID_TAGS or tag not in _PAIRED_TAG_SET:
            return
        line, column = self.getpos()
        self._stack.append((tag, line, column))

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        # ``<tag/>`` is already closed — it never enters the stack.
        return

    def handle_endtag(self, tag: str) -> None:
        if tag in _VOID_TAGS or tag not in _PAIRED_TAG_SET:
            return
        line, column = self.getpos()
        if not self._stack:
            self.mismatched.append(f"</{tag}> at line {line} col {column} has no matching open tag")
            return
        open_tag, open_line, open_column = self._stack[-1]
        if open_tag != tag:
            self.mismatched.append(
                f"</{tag}> at line {line} col {column} closes <{open_tag}> "
                f"opened at line {open_line} col {open_column} (wrong order)"
            )
            # Leave the stack untouched: the unclosed start tags are reported
            # separately at end of input.
            return
        self._stack.pop()

    def finish(self) -> None:
        """Record whatever is still on the stack as unclosed."""
        for tag, line, column in self._stack:
            self.unclosed.append(f"<{tag}> opened at line {line} col {column} is never closed")
        self._stack.clear()


class _TextNodeCollector(HTMLParser):
    """Collect text-node data, separating heading text from body text.

    Attributes, comments and ``<script>``/``<style>`` bodies are not text
    nodes for Markdown-residue purposes, so they never reach the patterns.
    """

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.body_segments: list[str] = []
        self.heading_segments: list[str] = []
        self._heading_depth = 0
        self._raw_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in _HEADING_TAGS:
            self._heading_depth += 1
        elif tag in _RAW_TEXT_TAGS:
            self._raw_depth += 1

    def handle_endtag(self, tag: str) -> None:
        if tag in _HEADING_TAGS:
            self._heading_depth = max(0, self._heading_depth - 1)
        elif tag in _RAW_TEXT_TAGS:
            self._raw_depth = max(0, self._raw_depth - 1)

    def handle_data(self, data: str) -> None:
        if self._raw_depth or not data.strip():
            return
        if self._heading_depth:
            self.heading_segments.append(data)
        else:
            self.body_segments.append(data)


def _find_markdown_artifacts(segments: list[str]) -> list[str]:
    """Return human-readable hits for Markdown patterns in *segments*."""
    artifacts: list[str] = []
    for segment in segments:
        for pattern in _MARKDOWN_PATTERNS:
            if pattern.search(segment):
                artifacts.append(f"{pattern.pattern!r} in {segment.strip()[:40]!r}")
                break
    return artifacts


# ---------------------------------------------------------------------------
# Individual check functions
# ---------------------------------------------------------------------------


def _check_tag_integrity(content: str) -> CheckResult:
    """Check 1: HTML tags are correctly nested (stack matching, not counts).

    A closing tag must match the current stack top; a mismatch is recorded
    with the offending tag and its position, and anything still open when the
    input ends is reported as unclosed.  ``<div><span>hi</div></span>`` is
    therefore a failure even though the per-tag counts are equal.
    """
    name = "tag_integrity"
    if not content.strip():
        return {"name": name, "passed": True, "detail": "empty content"}

    parser = _TagStructureParser()
    parser.feed(content)
    parser.close()
    parser.finish()

    problems: list[str] = []
    if parser.mismatched:
        problems.append(f"mismatched: {'; '.join(parser.mismatched[:3])}")
    if parser.unclosed:
        problems.append(f"unclosed: {'; '.join(parser.unclosed[:3])}")

    if problems:
        return {
            "name": name,
            "passed": False,
            "detail": f"tag integrity failure — {' | '.join(problems)}",
        }
    return {"name": name, "passed": True, "detail": "all paired tags are properly nested"}


def _check_no_markdown(content: str) -> CheckResult:
    """Check 2: HTML text nodes contain no Markdown artifacts.

    Only text nodes are scanned, never tag text or attributes.  Rendered
    headings such as ``<h1>标题</h1>`` therefore pass naturally, while a real
    Markdown residue in body text (``## 二级标题``, ``**粗体**``) still fails.
    A ``#``-looking fragment inside heading text is reported as a warning, not
    a hard failure, because it may be literal copy rather than residue.
    """
    name = "no_markdown"
    if not content.strip():
        return {"name": name, "passed": True, "detail": "empty content"}

    collector = _TextNodeCollector()
    collector.feed(content)
    collector.close()

    body_hits = _find_markdown_artifacts(collector.body_segments)
    if body_hits:
        return {
            "name": name,
            "passed": False,
            "detail": f"Markdown artifact(s) in body text: {'; '.join(body_hits[:3])}",
        }

    heading_hits = _find_markdown_artifacts(collector.heading_segments)
    if heading_hits:
        return {
            "name": name,
            "passed": True,
            "status": "warning",
            "detail": f"possible Markdown residue in heading text: {'; '.join(heading_hits[:3])}",
        }
    return {"name": name, "passed": True, "detail": "no Markdown artifacts detected"}


def _check_tag_count(tags: list[str]) -> CheckResult:
    """Check 3: tags count ≥ 5, or skipped when no tags were supplied.

    ``publish_gate_wiring`` defaults ``tags`` to ``[]`` when the project
    carries none.  That is "no input", not "a failing tag list", so the check
    is skipped (``passed=True`` + ``status="skipped"``) instead of failing the
    stop-mode gate.  A non-empty list below five tags still fails.
    """
    name = "tag_count"
    if not tags:
        log.info("G5 tag_count skipped: no tags supplied")
        return {
            "name": name,
            "passed": True,
            "status": "skipped",
            "detail": "skipped (no tags supplied)",
        }
    count = len(tags)
    if count >= 5:
        return {"name": name, "passed": True, "detail": f"{count} tags ≥ 5"}
    return {"name": name, "passed": False, "detail": f"{count} tags < 5"}


# ---------------------------------------------------------------------------
# Result builder
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# G5HtmlHard gate
# ---------------------------------------------------------------------------


class G5HtmlHard(BaseGate):
    """G5 HTML Hard Gate — structural HTML integrity checks.

    ``gate_context`` expected keys:
        - ``content``: str — HTML string to validate
        - ``tags``: list[str] — article tags
        - ``_mock_results`` (optional): dict mapping check names to
          ``{"passed": bool, "detail": str}`` — drives deterministic results
          for testing without running real detection.

    Returns:
        dict with keys: ``passed``, ``gate``, ``checks``, ``error``.
    """

    _gate_name = "G5"
    _failure_mode = "stop"

    def execute(self, gate_context: GateContext | dict[str, Any]) -> dict[str, Any]:
        """Run HTML-hard checks and return structured result."""
        content: str = gate_context.get("content", "")
        tags: list[str] = gate_context.get("tags", [])
        mock_results: dict[str, dict[str, Any]] | None = gate_context.get("_mock_results")

        check_fns: list[tuple[str, Any]] = [
            ("tag_integrity", lambda: _check_tag_integrity(content)),
            ("no_markdown", lambda: _check_no_markdown(content)),
            ("tag_count", lambda: _check_tag_count(tags)),
        ]

        checks = apply_mock_overrides(check_fns, mock_results)

        return build_gate_result(checks, gate="G5", expected_suffix=".")
