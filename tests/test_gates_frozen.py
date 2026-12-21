"""Frozen main-chain LLM gates stay declared but do not run by default (#859).

Phase B3 freezes 8 LLM gates: their implementations and registrations stay,
``gate_plan.MODE_GATE_NAMES`` keeps declaring them, and the runner filters them
out of the effective list unless ``AUTOMEDIA_ENABLE_FROZEN_LLM_GATES`` opts
back in.
"""

from __future__ import annotations

import pytest

import automedia.gates
from automedia.gates.base import GateRegistry, _registry
from automedia.pipelines import gate_plan
from automedia.pipelines.runner import _compose_gate_list, _frozen_llm_gates_enabled

#: The H4 list from the Phase B3 design: the main-chain LLM gates to freeze.
H4_FROZEN_LLM_GATES = ("pre-gate", "CW", "G0", "G1", "G2", "G6", "V3", "V5")

#: ``short-video`` minus the frozen gates, in declared order.
_SHORT_VIDEO_NON_FROZEN = ["G3", "V0", "V1", "V2", "V4", "V6", "V7", "H0"]


def test_frozen_names_are_the_h4_list() -> None:
    assert gate_plan.FROZEN_LLM_GATE_NAMES == H4_FROZEN_LLM_GATES


def test_short_video_plan_still_declares_all_sixteen_gates() -> None:
    declared = gate_plan.MODE_GATE_NAMES["short-video"]

    assert len(declared) == 16
    assert set(H4_FROZEN_LLM_GATES) <= set(declared)


def test_frozen_file_constants_cover_the_frozen_set() -> None:
    assert set(gate_plan.FROZEN_LLM_GATE_FILES) == set(H4_FROZEN_LLM_GATES)
    assert all(path.endswith(".py") for path in gate_plan.FROZEN_LLM_GATE_FILES.values())
    assert all(path.endswith(".py") for path in gate_plan.FROZEN_LLM_HELPER_FILES)


def test_compose_short_video_defaults_to_non_frozen_gates(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("AUTOMEDIA_ENABLE_FROZEN_LLM_GATES", raising=False)

    names, override_fm = _compose_gate_list("short-video")

    assert override_fm == {}
    assert names == _SHORT_VIDEO_NON_FROZEN
    assert not set(names) & set(H4_FROZEN_LLM_GATES)


def test_compose_short_video_with_frozen_enabled_returns_full_plan(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AUTOMEDIA_ENABLE_FROZEN_LLM_GATES", "1")

    names, _ = _compose_gate_list("short-video")

    assert names == gate_plan.MODE_GATE_NAMES["short-video"]


def test_platform_include_cannot_readd_a_frozen_gate(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("AUTOMEDIA_ENABLE_FROZEN_LLM_GATES", raising=False)

    names, _ = _compose_gate_list("text_only", {"gates": {"include": ["V3"]}})

    assert "V3" not in names
    assert not set(names) & set(H4_FROZEN_LLM_GATES)


@pytest.mark.parametrize("value", ["1", "true", "TRUE", "yes", "on", " On "])
def test_truthy_enable_values(monkeypatch: pytest.MonkeyPatch, value: str) -> None:
    monkeypatch.setenv("AUTOMEDIA_ENABLE_FROZEN_LLM_GATES", value)

    assert _frozen_llm_gates_enabled() is True


@pytest.mark.parametrize("value", ["", "0", "false", "no", "off", "2"])
def test_falsey_enable_values(monkeypatch: pytest.MonkeyPatch, value: str) -> None:
    monkeypatch.setenv("AUTOMEDIA_ENABLE_FROZEN_LLM_GATES", value)

    assert _frozen_llm_gates_enabled() is False


def test_frozen_gate_classes_are_importable_and_registered() -> None:
    expected = {
        "pre-gate": automedia.gates.TopicSelectionGate,
        "CW": automedia.gates.ContentWriterGate,
        "G0": automedia.gates.G0FactCheck,
        "G1": automedia.gates.G1Humanizer,
        "G2": automedia.gates.G2CopyReview,
        "G6": automedia.gates.G6ToneCheckGate,
        "V3": automedia.gates.V3ContentSemantic,
        "V5": automedia.gates.V5Mp3VsSrt,
    }

    registry = GateRegistry()
    assert registry is _registry
    for name, gate_cls in expected.items():
        # .get() raises KeyError for a missing gate, so a registry change can
        # never make this assertion pass silently.
        registered = registry.get(name)
        assert registered is gate_cls, name
        assert name in registry
