"""``AUTOMEDIA_LLM_*`` → minimal OL config fallback (#818).

When no OL config exists on the resolution ladder, a complete
``AUTOMEDIA_LLM_BASE_URL`` + ``AUTOMEDIA_LLM_API_KEY`` + ``AUTOMEDIA_LLM_MODEL``
triple is enough to derive one in a temporary file (deleted before returning).
A partial triple keeps the pre-existing "Config not found" warning.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml

from automedia.omni.ol_adapter import OLAdapter

pytest.importorskip("ol_mcp.translate_md")

_BASE_URL = "https://llm.example.test/v1"
_API_KEY = "test-key"
_MODEL = "test-model"

_CONFIG_NOT_FOUND = (
    "Config not found: no OL config path available. "
    "Set AUTOMEDIA_OL_CONFIG or create ~/.automedia/omni/ol_config.yaml."
)


def _isolate_ladder(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    """Empty the OL config ladder: no env, no cwd file, no HOME file."""
    home = tmp_path / "home"
    home.mkdir()
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.chdir(work)
    monkeypatch.delenv("AUTOMEDIA_OL_CONFIG", raising=False)
    monkeypatch.delenv("AUTOMEDIA_FAKE_LLM", raising=False)
    return work


def _set_triple(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AUTOMEDIA_LLM_BASE_URL", _BASE_URL)
    monkeypatch.setenv("AUTOMEDIA_LLM_API_KEY", _API_KEY)
    monkeypatch.setenv("AUTOMEDIA_LLM_MODEL", _MODEL)


def _stub_translate_single(
    monkeypatch: pytest.MonkeyPatch,
    captured: dict[str, Any],
    *,
    result: str = "translated body",
    error: Exception | None = None,
) -> None:
    """Replace ``ol_mcp.translate_md._translate_single`` and record its config path."""
    import ol_mcp.translate_md as translate_md

    async def _stub(
        content: str,
        source_lang: str,
        target_lang: str,
        glossary: dict[str, Any] | None,
        config_path: str,
        **kwargs: Any,
    ) -> tuple[str, list[str]]:
        captured["config_path"] = config_path
        captured["exists_during_call"] = Path(config_path).is_file()
        captured["text"] = Path(config_path).read_text(encoding="utf-8")
        if error is not None:
            raise error
        return result, []

    monkeypatch.setattr(translate_md, "_translate_single", _stub)


def test_env_triple_derives_minimal_ol_config(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Ladder empty + complete triple → a real temp config carrying the triple."""
    _isolate_ladder(monkeypatch, tmp_path)
    _set_triple(monkeypatch)
    captured: dict[str, Any] = {}
    _stub_translate_single(monkeypatch, captured)

    adapter = OLAdapter()
    assert adapter.config_path == ""
    result = adapter.translate("# Hello", source_lang="zh", target_lang="en")

    assert result.translated_md == "translated body"
    assert captured["exists_during_call"] is True

    data = yaml.safe_load(captured["text"])
    for role in ("translation", "judging", "restoration"):
        entries = data["llm_pool"][role]
        # The OL schema requires a primary + backup per role.
        assert len(entries) >= 2
        for entry in entries:
            assert entry["model"] == _MODEL
            assert entry["base_url"] == _BASE_URL
            assert entry["api_key"] == "${AUTOMEDIA_LLM_API_KEY}"
            assert entry["role"] == role

    # The temporary config is removed before translate() returns.
    assert not Path(captured["config_path"]).exists()


@pytest.mark.parametrize(
    "missing",
    ["AUTOMEDIA_LLM_BASE_URL", "AUTOMEDIA_LLM_API_KEY", "AUTOMEDIA_LLM_MODEL"],
)
def test_partial_env_triple_keeps_config_not_found(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, missing: str
) -> None:
    """Ladder empty + one env var missing → the original warning, no translation."""
    _isolate_ladder(monkeypatch, tmp_path)
    _set_triple(monkeypatch)
    monkeypatch.delenv(missing)
    captured: dict[str, Any] = {}
    _stub_translate_single(monkeypatch, captured)

    result = OLAdapter().translate("# Hello", source_lang="zh", target_lang="en")

    assert result.translated_md == ""
    assert result.warnings == [_CONFIG_NOT_FOUND]
    assert captured == {}


def test_temp_config_cleaned_up_when_translation_raises(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """A failing translation still removes the temporary config."""
    _isolate_ladder(monkeypatch, tmp_path)
    _set_triple(monkeypatch)
    captured: dict[str, Any] = {}
    _stub_translate_single(monkeypatch, captured, error=RuntimeError("boom"))

    result = OLAdapter().translate("# Hello", source_lang="zh", target_lang="en")

    assert result.translated_md == ""
    assert result.warnings == ["Translation failed: boom"]
    assert not Path(captured["config_path"]).exists()


def test_explicit_config_still_wins_over_env_triple(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """The fallback never overrides an existing ladder entry."""
    _isolate_ladder(monkeypatch, tmp_path)
    _set_triple(monkeypatch)
    explicit = tmp_path / "explicit-ol.yaml"
    explicit.write_text("project_id: explicit\n", encoding="utf-8")
    captured: dict[str, Any] = {}
    _stub_translate_single(monkeypatch, captured)

    adapter = OLAdapter(config_path=str(explicit))
    result = adapter.translate("# Hello", source_lang="zh", target_lang="en")

    assert result.translated_md == "translated body"
    assert captured["config_path"] == str(explicit)
