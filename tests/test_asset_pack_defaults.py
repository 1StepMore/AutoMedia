"""Default asset-library resolution must not hard-code a developer machine path."""

from __future__ import annotations

import importlib
from collections.abc import Iterator
from pathlib import Path

import pytest

from automedia.core import asset_pack


@pytest.fixture(autouse=True)
def _restore_module(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Keep module-level defaults stable across tests that reload the module."""
    monkeypatch.delenv("AUTOMEDIA_ASSET_LIBRARY", raising=False)
    importlib.reload(asset_pack)
    yield
    monkeypatch.delenv("AUTOMEDIA_ASSET_LIBRARY", raising=False)
    importlib.reload(asset_pack)


def test_default_library_has_no_machine_specific_path() -> None:
    assert "/mnt/d/Hermes-Workspace" not in str(asset_pack.DEFAULT_LIBRARY)


def test_env_var_wins_over_every_other_candidate(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    override = tmp_path / "lib"
    monkeypatch.setenv("AUTOMEDIA_ASSET_LIBRARY", str(override))

    reloaded = importlib.reload(asset_pack)

    assert override == reloaded.DEFAULT_LIBRARY


def test_blank_env_var_falls_through_to_other_candidates(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AUTOMEDIA_ASSET_LIBRARY", "   ")
    monkeypatch.setattr(asset_pack, "_find_repo_root", lambda: None)
    monkeypatch.setattr(asset_pack, "_home_library", lambda: Path("/home-x/Automedia/AssetLibrary"))

    assert asset_pack._default_library() == Path("/home-x/Automedia/AssetLibrary")


def test_repo_relative_asset_library_is_second_choice(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    (tmp_path / "AssetLibrary").mkdir()
    monkeypatch.setattr(asset_pack, "_find_repo_root", lambda: tmp_path)
    monkeypatch.setattr(asset_pack, "_home_library", lambda: Path("/home-x/Automedia/AssetLibrary"))

    assert asset_pack._default_library() == tmp_path / "AssetLibrary"


def test_home_fallback_when_repo_has_no_asset_library(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(asset_pack, "_find_repo_root", lambda: tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))

    expected = tmp_path / "Automedia" / "AssetLibrary"
    assert asset_pack._default_library() == expected
    assert asset_pack._home_library() == expected


def test_missing_library_warning_tells_user_what_to_set(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    monkeypatch.setattr(asset_pack, "_find_repo_root", lambda: None)
    monkeypatch.delenv("AUTOMEDIA_SKIP_ASSET_PULL", raising=False)

    expected = tmp_path / "Automedia" / "AssetLibrary"
    assert not expected.exists()
    monkeypatch.setattr(asset_pack, "DEFAULT_LIBRARY", expected)

    with caplog.at_level("WARNING"):
        assert asset_pack.pull_video_assets(tmp_path / "project") is None

    assert "AUTOMEDIA_ASSET_LIBRARY" in caplog.text
    assert str(expected) in caplog.text
