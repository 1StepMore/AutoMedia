"""Contract tests for ``scripts/check_release_health.py`` (issue #741).

The script compares four release artifacts: the release-please manifest, the
package ``__version__``, the ``automedia-v<ver>`` tag on ``origin``, and the
GitHub release.  A merge without a tag/release must fail loudly; an offline
environment must skip loudly.

``scripts/`` has no ``__init__.py``, so the module is loaded by path (same
loader convention as ``tests/test_check_release_pr_guard.py``).  All state is
synthetic: temp-dir manifest/version files plus a fake command runner.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from collections.abc import Sequence
from pathlib import Path
from types import ModuleType

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "check_release_health.py"

VERSION = "1.2.3"
TAG = f"automedia-v{VERSION}"


def _load(name: str, path: Path) -> ModuleType:
    if name in sys.modules:
        return sys.modules[name]
    if not path.is_file():
        pytest.fail(f"script missing: {path}")
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)  # type: ignore[union-attr]
    return module


@pytest.fixture(scope="session")
def health() -> ModuleType:
    """Load the real ``scripts/check_release_health.py`` module (once)."""
    return _load("check_release_health", SCRIPT)


class _Proc:
    """Minimal ``subprocess.CompletedProcess`` stand-in."""

    def __init__(self, returncode: int, stdout: str = "", stderr: str = "") -> None:
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr


def _write_tree(tmp_path: Path, version: str = VERSION, file_version: str | None = None):
    manifest = tmp_path / ".release-please-manifest.json"
    manifest.write_text(json.dumps({".": version}), encoding="utf-8")
    version_file = tmp_path / "_version.py"
    version_file.write_text(
        f'__version__ = "{file_version or version}"  # x-release-please-version\n',
        encoding="utf-8",
    )
    return manifest, version_file


def _fake_runner(
    *,
    tag_present: bool = True,
    release_present: bool = True,
    gh_missing: bool = False,
    gh_network_error: bool = False,
):
    """Build a ``_run_command`` replacement keyed on the program name."""

    def fake(command: Sequence[str], timeout: float = 30.0) -> _Proc:
        if command[0] == "git":
            if not tag_present:
                return _Proc(0, stdout="")
            return _Proc(0, stdout=f"deadbeef\trefs/tags/{TAG}\n")
        if command[0] == "gh":
            if gh_missing:
                raise FileNotFoundError("gh")
            if gh_network_error:
                return _Proc(
                    1,
                    stderr="error connecting to api.github.com: "
                    "Could not resolve host: api.github.com",
                )
            if not release_present:
                return _Proc(1, stderr=f"release not found: {TAG}")
            return _Proc(0, stdout=json.dumps({"tagName": TAG}))
        raise AssertionError(f"unexpected command: {command!r}")

    return fake


def test_consistent_release_is_green(
    health: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """All four sources agree -> exit 0."""
    manifest, version_file = _write_tree(tmp_path)
    monkeypatch.setattr(health, "_run_command", _fake_runner())

    rc = health.main(["--manifest", str(manifest), "--version-file", str(version_file)])

    assert rc == 0


def test_manifest_version_mismatch_fails(
    health: ModuleType,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """manifest and _version.py disagree -> exit 1 with a repair hint."""
    manifest, version_file = _write_tree(tmp_path, version=VERSION, file_version="1.2.4")
    monkeypatch.setattr(health, "_run_command", _fake_runner())

    rc = health.main(["--manifest", str(manifest), "--version-file", str(version_file)])

    assert rc == 1
    out = capsys.readouterr().out
    assert "版本不一致" in out


def test_missing_tag_fails(
    health: ModuleType,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """A bumped version with no origin tag -> exit 1."""
    manifest, version_file = _write_tree(tmp_path)
    monkeypatch.setattr(health, "_run_command", _fake_runner(tag_present=False))

    rc = health.main(["--manifest", str(manifest), "--version-file", str(version_file)])

    assert rc == 1
    out = capsys.readouterr().out
    assert "tag 缺失" in out
    assert "RELEASE_PLEASE_TOKEN" in out


def test_missing_release_fails(
    health: ModuleType,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A tag that never got a GitHub release -> exit 1."""
    manifest, version_file = _write_tree(tmp_path)
    monkeypatch.setattr(health, "_run_command", _fake_runner(release_present=False))

    rc = health.main(["--manifest", str(manifest), "--version-file", str(version_file)])

    assert rc == 1


def test_gh_unavailable_is_skipped_not_red(
    health: ModuleType,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """No gh CLI -> exit 0, but the skip is printed (never silent)."""
    manifest, version_file = _write_tree(tmp_path)
    monkeypatch.setattr(health, "_run_command", _fake_runner(gh_missing=True))

    rc = health.main(["--manifest", str(manifest), "--version-file", str(version_file)])

    assert rc == 0
    out = capsys.readouterr().out
    assert "skipped:" in out
    assert "gh CLI" in out


def test_gh_network_error_is_skipped_not_red(
    health: ModuleType,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Network failure reaching GitHub -> exit 0 with a printed skip reason."""
    manifest, version_file = _write_tree(tmp_path)
    monkeypatch.setattr(health, "_run_command", _fake_runner(gh_network_error=True))

    rc = health.main(["--manifest", str(manifest), "--version-file", str(version_file)])

    assert rc == 0
    out = capsys.readouterr().out
    assert "skipped:" in out
    assert "Could not resolve host" in out


def test_json_output_is_machine_readable(
    health: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys
) -> None:
    """``--json`` emits the report so a future job can diff it."""
    manifest, version_file = _write_tree(tmp_path)
    monkeypatch.setattr(health, "_run_command", _fake_runner())

    rc = health.main(
        [
            "--manifest",
            str(manifest),
            "--version-file",
            str(version_file),
            "--json",
        ]
    )

    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is True
    assert payload["manifest_version"] == VERSION
    assert {check["status"] for check in payload["checks"]} == {"ok"}
