#!/usr/bin/env python3
"""Read-only release health self-check (issue #741).

A release can be *merged* and still never exist: on 2026-11-26 the 1.18.0
release PR landed while ``RELEASE_PLEASE_TOKEN`` was invalid, so
``automedia-v1.18.0`` never got a tag or a GitHub release.  release-please then
rebuilt the CHANGELOG from 1.17.5, re-listed hundreds of already-shipped
commits, and the release chain stalled for five days.  Every CI job stayed
green because nothing compared the version number against the artifacts it is
supposed to name.

This script closes that gap.  It compares four things and exits non-zero when
they disagree:

1. ``.github/.release-please-manifest.json`` (what release-please will bump)
2. ``src/automedia/_version.py`` (what the package reports)
3. ``git tag automedia-v<ver>`` on ``origin`` (what consumers can install)
4. the GitHub release ``automedia-v<ver>`` (what release-please publishes)

Pure stdlib + the ``gh`` CLI.  It never writes: no tag, no release, no bump.

Environment honesty: when the network or ``gh`` is unavailable the check is
reported as ``skipped: <reason>`` and the exit code is 0 — an offline laptop
must not turn this into a false red — but the skip is always printed, never
silent.

Usage::

    python3 scripts/check_release_health.py
    python3 scripts/check_release_health.py --json
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

DEFAULT_MANIFEST = Path(".github/.release-please-manifest.json")
DEFAULT_VERSION_FILE = Path("src/automedia/_version.py")
DEFAULT_TAG_PREFIX = "automedia-v"
DEFAULT_TIMEOUT_S = 30.0

_VERSION_RE = re.compile(r"""^__version__\s*=\s*["'](?P<version>[^"']+)["']""", re.MULTILINE)

# ``gh`` returns a plain "release not found" for a genuinely missing release:
# that is a FAIL, not an environment skip.
_RELEASE_NOT_FOUND_MARKERS = (
    "release not found",
    "http 404",
    "not found",
)
# These mean the *environment* cannot answer, so the check is skipped.
_UNAVAILABLE_MARKERS = (
    "could not resolve host",
    "temporary failure in name resolution",
    "name or service not known",
    "no such host",
    "network is unreachable",
    "connection timed out",
    "timed out",
    "connection refused",
    "connection reset",
    "proxy",
    "authentication",
    "not logged in",
    "gh auth login",
    "requires authentication",
    "bad credentials",
    "http 401",
    "http 403",
    "rate limit",
)


@dataclass
class Check:
    """One compared invariant."""

    name: str
    status: str  # "ok" | "fail" | "skipped"
    detail: str


@dataclass
class Report:
    """Outcome of all checks; ``ok`` is False only on an explicit failure."""

    manifest_version: str | None
    version_file_version: str | None
    tag: str | None
    checks: list[Check]

    @property
    def ok(self) -> bool:
        return not any(check.status == "fail" for check in self.checks)

    def to_dict(self) -> dict[str, object]:
        return {
            "ok": self.ok,
            "manifest_version": self.manifest_version,
            "version_file_version": self.version_file_version,
            "tag": self.tag,
            "checks": [
                {"name": check.name, "status": check.status, "detail": check.detail}
                for check in self.checks
            ],
        }


def _run_command(
    command: Sequence[str], timeout: float = DEFAULT_TIMEOUT_S
) -> subprocess.CompletedProcess[str]:
    """Run one read-only command.  Tests monkeypatch this seam."""
    return subprocess.run(  # noqa: S603 — fixed argv, read-only, no shell
        list(command),
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )


def _is_unavailable(text: str) -> bool:
    lowered = text.lower()
    return any(marker in lowered for marker in _UNAVAILABLE_MARKERS)


def _is_release_not_found(text: str) -> bool:
    lowered = text.lower()
    return any(marker in lowered for marker in _RELEASE_NOT_FOUND_MARKERS)


def read_manifest_version(path: Path) -> str | None:
    """Return the root package version from a release-please manifest."""
    data = json.loads(path.read_text(encoding="utf-8"))
    version = data.get(".")
    return str(version) if version else None


def read_version_file(path: Path) -> str | None:
    """Return ``__version__`` from a Python version module."""
    match = _VERSION_RE.search(path.read_text(encoding="utf-8"))
    return match.group("version") if match else None


def check_manifest_vs_version_file(
    manifest_version: str | None, version_file_version: str | None
) -> Check:
    """The manifest and the package's own version must name the same release."""
    if manifest_version is None:
        return Check(
            "manifest",
            "fail",
            "manifest has no root package version: check .github/.release-please-manifest.json",
        )
    if version_file_version is None:
        return Check(
            "version_file",
            "fail",
            "src/automedia/_version.py has no __version__ assignment",
        )
    if manifest_version != version_file_version:
        return Check(
            "version_match",
            "fail",
            "版本不一致：manifest="
            f"{manifest_version} 但 _version.py={version_file_version}。"
            "让 Release Please 重新生成版本 PR，或手动把两处对齐",
        )
    return Check(
        "version_match",
        "ok",
        f"manifest 与 _version.py 一致（{manifest_version}）",
    )


def check_tag(tag: str, *, remote: str, timeout: float = DEFAULT_TIMEOUT_S) -> Check:
    """The release tag must exist on *remote* (``origin``)."""
    try:
        proc = _run_command(["git", "ls-remote", "--tags", remote], timeout=timeout)
    except FileNotFoundError:
        return Check("tag", "skipped", "skipped: git CLI 不可用（未安装）")
    except (OSError, subprocess.SubprocessError) as exc:
        return Check("tag", "skipped", f"skipped: git 不可用（{exc}）")

    if proc.returncode != 0:
        detail = " ".join(part for part in (proc.stderr, proc.stdout) if part).strip()
        return Check("tag", "skipped", f"skipped: git ls-remote 失败（{detail}）")

    expected = f"refs/tags/{tag}"
    exists = False
    for line in proc.stdout.splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[1] in (expected, f"{expected}^{{}}"):
            exists = True
            break
    if exists:
        return Check("tag", "ok", f"{tag} 存在于 {remote}")
    return Check(
        "tag",
        "fail",
        f"版本已 bump 但 tag 缺失：检查 Release Please run 与 "
        f"RELEASE_PLEASE_TOKEN，必要时手动补 tag："
        f"git tag {tag} && git push {remote} {tag}",
    )


def check_release(tag: str, *, timeout: float = DEFAULT_TIMEOUT_S) -> Check:
    """The GitHub release for *tag* must exist."""
    try:
        proc = _run_command(["gh", "release", "view", tag, "--json", "tagName"], timeout=timeout)
    except FileNotFoundError:
        return Check("release", "skipped", "skipped: gh CLI 不可用（未安装）")
    except (OSError, subprocess.SubprocessError) as exc:
        return Check("release", "skipped", f"skipped: gh 不可用（{exc}）")

    if proc.returncode != 0:
        detail = " ".join(part for part in (proc.stderr, proc.stdout) if part).strip()
        lowered = detail.lower()
        if _is_release_not_found(lowered) and not _is_unavailable(lowered):
            return Check(
                "release",
                "fail",
                f"tag {tag} 存在但 GitHub release 缺失：检查 release-please run 与 "
                f"RELEASE_PLEASE_TOKEN，必要时 gh release create {tag} --generate-notes",
            )
        return Check("release", "skipped", f"skipped: gh 不可用（{detail}）")

    try:
        payload = json.loads(proc.stdout or "{}")
    except json.JSONDecodeError:
        return Check("release", "fail", f"gh 返回了无法解析的 JSON：{proc.stdout!r}")

    if payload.get("tagName") != tag:
        return Check(
            "release",
            "fail",
            f"gh release view {tag} 返回 tagName={payload.get('tagName')!r}，与期望不一致",
        )
    return Check("release", "ok", f"GitHub release {tag} 存在")


def evaluate(
    manifest_path: Path = DEFAULT_MANIFEST,
    version_file_path: Path = DEFAULT_VERSION_FILE,
    *,
    remote: str = "origin",
    tag_prefix: str = DEFAULT_TAG_PREFIX,
    timeout: float = DEFAULT_TIMEOUT_S,
) -> Report:
    """Read all four sources and return every check (never short-circuits)."""
    checks: list[Check] = []

    manifest_version: str | None = None
    version_file_version: str | None = None

    try:
        manifest_version = read_manifest_version(manifest_path)
    except (OSError, ValueError, json.JSONDecodeError):
        checks.append(Check("manifest", "fail", f"无法读取 manifest：{manifest_path}"))

    try:
        version_file_version = read_version_file(version_file_path)
    except OSError:
        checks.append(Check("version_file", "fail", f"无法读取版本文件：{version_file_path}"))

    if not checks:
        checks.append(check_manifest_vs_version_file(manifest_version, version_file_version))

    tag = f"{tag_prefix}{manifest_version}" if manifest_version else None
    if tag is None:
        checks.append(Check("tag", "fail", "无版本号可用：先修复 manifest 再重跑本检查"))
        checks.append(Check("release", "fail", "无版本号可用：先修复 manifest 再重跑本检查"))
    else:
        checks.append(check_tag(tag, remote=remote, timeout=timeout))
        checks.append(check_release(tag, timeout=timeout))

    return Report(
        manifest_version=manifest_version,
        version_file_version=version_file_version,
        tag=tag,
        checks=checks,
    )


def _print_human(report: Report) -> None:
    print(
        f"release health: manifest={report.manifest_version} "
        f"_version.py={report.version_file_version} tag={report.tag}"
    )
    for check in report.checks:
        print(f"  [{check.status.upper()}] {check.name}: {check.detail}")
    if report.ok:
        print("OK: manifest / _version.py / tag / release 一致")
    else:
        print("FAIL: 发布链不一致（见上面的修复提示）")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=("Read-only release health check: manifest ↔ _version.py ↔ tag ↔ release")
    )
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--version-file", type=Path, default=DEFAULT_VERSION_FILE)
    parser.add_argument("--remote", default="origin")
    parser.add_argument("--tag-prefix", default=DEFAULT_TAG_PREFIX)
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT_S)
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args(argv)

    report = evaluate(
        args.manifest,
        args.version_file,
        remote=args.remote,
        tag_prefix=args.tag_prefix,
        timeout=args.timeout,
    )

    if args.as_json:
        print(json.dumps(report.to_dict(), ensure_ascii=False, indent=2))
    else:
        _print_human(report)

    return 0 if report.ok else 1


if __name__ == "__main__":
    sys.exit(main())
