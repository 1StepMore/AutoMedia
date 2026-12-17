"""Static check: "no LLM" scenarios must not run LLM-capable scripts.

Scenarios advertise their environment needs in a header comment
(``#   env:  no LLM required (...)``).  A scenario that declares this but
invokes a script that can reach the LLM is a contradiction: the run then
spends its timeout budget on model calls that its assertions never read
(issue #839, ``group-topics``).

The check is deliberately source-level: it scans scenario comment lines,
extracts ``scripts/<name>.py`` references from ``command:`` lines, and reads
those scripts.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SCENARIOS_DIR = REPO_ROOT / "scenarios"
SCRIPT_REF = re.compile(r"scripts/[\w./-]+\.py")
# LLM entrypoint spellings that a script must not contain when its scenario
# promises a no-LLM run.  ``llm_complete`` also covers the ``_structured``
# variants by prefix.
LLM_ENTRYPOINTS = ("llm_client", "llm_complete")


def _declares_no_llm(text: str) -> bool:
    """True when a comment line declares that the scenario needs no LLM."""
    return any(
        line.lstrip().startswith("#") and "no llm" in line.lower() for line in text.splitlines()
    )


def _command_scripts(text: str) -> list[str]:
    """Collect ``scripts/*.py`` references from ``command:`` lines."""
    refs: set[str] = set()
    for line in text.splitlines():
        if line.lstrip().startswith("command:"):
            refs.update(SCRIPT_REF.findall(line))
    return sorted(refs)


def _no_llm_scenarios() -> list[tuple[Path, str]]:
    found: list[tuple[Path, str]] = []
    for scenario in sorted(SCENARIOS_DIR.rglob("*.yaml")):
        text = scenario.read_text(encoding="utf-8")
        if _declares_no_llm(text):
            found.append((scenario, text))
    return found


NO_LLM_SCENARIOS = _no_llm_scenarios()
CASES = [
    pytest.param(
        scenario.relative_to(REPO_ROOT).as_posix(),
        script_ref,
        id=f"{scenario.relative_to(REPO_ROOT).as_posix()}::{Path(script_ref).name}",
    )
    for scenario, text in NO_LLM_SCENARIOS
    for script_ref in _command_scripts(text)
]


def test_scan_finds_no_llm_scenarios() -> None:
    """Guard: a broken scan must not make the check vacuously green."""
    assert NO_LLM_SCENARIOS, "scan found no scenario declaring 'no LLM'"


@pytest.mark.parametrize(("scenario", "script_ref"), CASES)
def test_script_cannot_reach_llm(scenario: str, script_ref: str) -> None:
    script = REPO_ROOT / script_ref
    assert script.is_file(), f"{scenario} references missing script {script_ref}"

    source = script.read_text(encoding="utf-8")

    hits = [token for token in LLM_ENTRYPOINTS if token in source]
    assert not hits, (
        f"{scenario} declares 'no LLM' but {script_ref} references LLM entrypoint(s) {hits}"
    )

    if "TopicScorer(" in source:
        assert "enable_llm_scoring" in source, (
            f"{scenario} declares 'no LLM' but {script_ref} builds a "
            "TopicScorer without explicitly disabling LLM scoring "
            "(enable_llm_scoring)"
        )
