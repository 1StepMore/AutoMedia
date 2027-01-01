"""Tests for automedia.core.doctor — Doctor dependency checker."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from automedia.core.doctor import Doctor

# ===================================================================
# Fixtures
# ===================================================================


@pytest.fixture
def doctor() -> Doctor:
    return Doctor()


@pytest.fixture(autouse=True)
def _isolate_faster_whisper():
    """Keep legacy CLI-resolution tests independent of installed extras."""
    with patch.object(Doctor, "_check_faster_whisper", return_value=(False, None)):
        yield


# ===================================================================
# Tests
# ===================================================================


class TestDoctorResolvePath:
    """_resolve_path behaviour with shutil.which."""

    def test_returns_path_when_found(self, doctor: Doctor):
        with patch("automedia.core.doctor.shutil.which", return_value="/usr/bin/python3"):
            path = doctor._resolve_path("python")
            assert path == "/usr/bin/python3"

    def test_returns_none_when_missing(self, doctor: Doctor):
        with patch("automedia.core.doctor.shutil.which", return_value=None):
            path = doctor._resolve_path("nonexistent-tool")
            assert path is None

    def test_chrome_tries_candidates(self, doctor: Doctor):
        """Chrome resolution tries google-chrome first, then alternatives."""
        with patch(
            "automedia.core.doctor.shutil.which",
            side_effect=lambda x: f"/usr/bin/{x}" if x == "chromium" else None,
        ):
            path = doctor._resolve_path("chrome")
            assert path == "/usr/bin/chromium"


class TestDoctorGetVersion:
    """_get_version extracts version from subprocess output."""

    def test_returns_first_line_on_success(self, doctor: Doctor):
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = "Python 3.11.4\nsome other text\n"
        mock_result.stderr = ""

        with patch.object(subprocess, "run", return_value=mock_result):
            ver = doctor._get_version(["python3", "--version"])
            assert ver == "Python 3.11.4"

    def test_uses_stderr_fallback(self, doctor: Doctor):
        """Some tools output version to stderr."""
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = ""
        mock_result.stderr = "bun 1.2.3\n"

        with patch.object(subprocess, "run", return_value=mock_result):
            ver = doctor._get_version(["bun", "--version"])
            assert ver == "bun 1.2.3"

    def test_returns_none_on_failure(self, doctor: Doctor):
        mock_result = MagicMock()
        mock_result.returncode = 1
        mock_result.stdout = ""
        mock_result.stderr = "error"

        with patch.object(subprocess, "run", return_value=mock_result):
            ver = doctor._get_version(["bad-cmd"])
            assert ver is None

    def test_returns_none_on_timeout(self, doctor: Doctor):
        with patch.object(
            subprocess, "run", side_effect=subprocess.TimeoutExpired(cmd="x", timeout=1)
        ):
            ver = doctor._get_version(["slow-cmd"])
            assert ver is None


class TestDoctorChromeHeadless:
    """_check_chrome_headless behaviour."""

    def test_headless_success(self, doctor: Doctor):
        """Returncode 0 → (True, None)."""
        with patch.object(subprocess, "run") as m_run:
            m_run.return_value = MagicMock(returncode=0, stdout="<html></html>", stderr="")
            ok, msg = doctor._check_chrome_headless("/usr/bin/google-chrome")
            assert ok is True
            assert msg is None

    def test_headless_failure(self, doctor: Doctor):
        """Returncode 1 → (False, error message)."""
        with patch.object(subprocess, "run") as m_run:
            m_run.return_value = MagicMock(returncode=1, stdout="", stderr="missing libnss3")
            ok, msg = doctor._check_chrome_headless("/usr/bin/google-chrome")
            assert ok is False
            assert msg is not None
            assert "missing libnss3" in msg

    def test_headless_timeout(self, doctor: Doctor):
        """TimeoutExpired → (False, 'timed out')."""
        with patch.object(
            subprocess, "run", side_effect=subprocess.TimeoutExpired(cmd="x", timeout=10)
        ):
            ok, msg = doctor._check_chrome_headless("/usr/bin/google-chrome")
            assert ok is False
            assert msg is not None
            assert "timed out" in msg

    def test_headless_file_not_found(self, doctor: Doctor):
        """FileNotFoundError → (False, 'not found')."""
        with patch.object(subprocess, "run", side_effect=FileNotFoundError):
            ok, msg = doctor._check_chrome_headless("/usr/bin/google-chrome")
            assert ok is False
            assert msg is not None
            assert "not found" in msg


class TestDoctorCheckDependencies:
    """Full check_dependencies integration."""

    @pytest.fixture(autouse=True)
    def _no_hyperframes(self):
        """Isolate chrome resolution: without this, the real hyperframes binary
        (when installed) would win over the mocked ``_resolve_path``."""
        with patch.object(Doctor, "_hyperframes_browser_path", return_value=None):
            yield

    def test_all_installed(self, doctor: Doctor):
        """All tools found — returns installed=True for each."""
        with (
            patch.object(doctor, "_resolve_path", return_value="/usr/bin/ok"),
            patch.object(doctor, "_get_version", return_value="1.0"),
            patch.object(doctor, "_check_comfyui_http", return_value=(True, "ComfyUI reachable")),
            patch.object(
                doctor,
                "_check_comfyui_upscale_model",
                return_value=(True, "upscale model present"),
            ),
            patch.object(doctor, "_check_llm_api", return_value=(True, "API reachable")),
            patch.object(
                doctor, "_check_vision_slot", return_value=(True, "zhipu/glm-4v-flash")
            ),
            patch.object(doctor, "_check_chrome_headless", return_value=(True, None)),
        ):
            results = doctor.check_dependencies()
            for dep in results:
                assert dep["installed"] is True, f"{dep['name']} should be installed"
                if dep["name"] == "comfyui":
                    assert dep["path"] is None
                    assert dep["version"] == "ComfyUI reachable"
                elif dep["name"] == "llm_api":
                    assert dep["path"] is None
                    assert dep["version"] == "API reachable"
                elif dep["name"] == "vision_slot":
                    assert dep["path"] is None
                    assert dep["version"] == "zhipu/glm-4v-flash"
                elif dep["name"] == "chrome":
                    assert dep["path"] == "/usr/bin/ok"
                    assert dep["version"] is None
                    assert dep["headless_ok"] is True
                    assert dep.get("headless_message") is None
                elif dep["name"] == "comfyui_upscale_model":
                    assert dep["path"] is None
                    assert dep["version"] is None
                    assert dep["model_present"] is True
                elif dep["name"] == "env_file":
                    assert dep["installed"] is True
                    assert dep["env_path"]
                else:
                    assert dep["path"] == "/usr/bin/ok"
                    assert dep["version"] == "1.0"

    def test_all_missing(self, doctor: Doctor):
        """No tools found — returns installed=False for each."""
        with (
            patch.object(doctor, "_resolve_path", return_value=None),
            patch.object(doctor, "_check_comfyui_http", return_value=(False, None)),
            patch.object(
                doctor,
                "_check_comfyui_upscale_model",
                return_value=(False, "upscale model missing"),
            ),
            patch.object(doctor, "_check_llm_api", return_value=(False, "no API key")),
            patch.object(doctor, "_check_vision_slot", return_value=(False, None)),
        ):
            results = doctor.check_dependencies()
            for dep in results:
                if dep["name"] == "env_file":
                    # A missing .env is not an error unless HOME is mismatched.
                    continue
                assert dep["installed"] is False
                assert dep["path"] is None
                if dep["name"] == "chrome":
                    assert dep["headless_ok"] is False
                    assert dep.get("headless_message") is None
                if dep["name"] == "comfyui_upscale_model":
                    assert dep["model_present"] is False
                assert dep["version"] is None or dep["name"] == "llm_api"

    def test_partial_installation(self, doctor: Doctor):
        """Only some tools are installed."""
        installed_names = {"python", "bun", "ffmpeg"}

        def mock_resolve(name: str) -> str | None:
            return f"/usr/bin/{name}" if name in installed_names else None

        with (
            patch.object(doctor, "_resolve_path", side_effect=mock_resolve),
            patch.object(doctor, "_get_version", return_value="1.0"),
            patch.object(doctor, "_check_comfyui_http", return_value=(False, None)),
            patch.object(
                doctor,
                "_check_comfyui_upscale_model",
                return_value=(False, "upscale model missing"),
            ),
            patch.object(doctor, "_check_llm_api", return_value=(False, "no API key")),
            patch.object(doctor, "_check_vision_slot", return_value=(False, None)),
        ):
            results = doctor.check_dependencies()

        installed = {r["name"] for r in results if r["installed"]} - {"env_file"}
        missing = {r["name"] for r in results if not r["installed"]}
        assert installed == installed_names
        assert "whisper" in missing
        assert "edge-tts" in missing
        assert "comfyui" in missing
        assert "comfyui_upscale_model" in missing
        assert "chrome" in missing
        assert "llm_api" in missing

    def test_result_structure(self, doctor: Doctor):
        """Each result dict has the required keys."""
        with (
            patch.object(doctor, "_resolve_path", return_value="/usr/bin/python3"),
            patch.object(doctor, "_get_version", return_value="3.11"),
            patch.object(doctor, "_check_comfyui_http", return_value=(True, "ok")),
            patch.object(
                doctor,
                "_check_comfyui_upscale_model",
                return_value=(True, "present"),
            ),
            patch.object(doctor, "_check_llm_api", return_value=(True, "API reachable")),
        ):
            results = doctor.check_dependencies()

        for dep in results:
            assert "name" in dep
            assert "installed" in dep
            assert "version" in dep or dep.get("version") is None
            assert "path" in dep or dep.get("path") is None
            if dep["name"] == "chrome":
                assert "headless_ok" in dep
                assert "headless_message" in dep
            if dep["name"] == "comfyui_upscale_model":
                assert "model_present" in dep
                assert "model_message" in dep
            assert isinstance(dep["installed"], bool)

    def test_get_headless_chrome_instructions(self, doctor: Doctor):
        """Returns platform-specific string or None."""
        instructions = doctor.get_headless_chrome_instructions()
        assert instructions is None or isinstance(instructions, str)


class TestDoctorPythonResolution:
    """Regression: doctor must detect python3 when only python3 is on PATH.

    Many Linux distros ship only ``python3`` (not ``python``). The Doctor's
    dep table lists ``name="python"`` with ``check_cmd=["python3", ...]``,
    so the version-fetch works, but existence-check uses
    ``shutil.which("python")`` which returns None. This test exercises
    the REAL (unmocked) resolver to catch the bug.
    """

    def test_resolve_path_python_finds_python3(self, doctor: Doctor):
        """_resolve_path("python") should also try "python3" as a fallback."""
        # Real call (no mock) — depends on python3 being on PATH.
        path = doctor._resolve_path("python")
        assert path is not None, (
            "doctor._resolve_path('python') returned None even though "
            "python3 is on PATH — the resolver must also try 'python3' "
            "as a fallback for systems that ship only python3."
        )
        assert "python" in path.lower(), f"unexpected path: {path}"

    def test_check_dependencies_reports_python_installed(self, doctor: Doctor):
        """When python3 is on PATH, the 'python' dep must show installed=True."""
        results = doctor.check_dependencies()
        python_dep = next((r for r in results if r["name"] == "python"), None)
        assert python_dep is not None, "no 'python' dep in results"
        assert python_dep["installed"] is True, (
            f"python dep reported installed=False even though python3 is on PATH: {python_dep}"
        )
        assert python_dep["path"] is not None
        assert "python" in python_dep["path"].lower()


class TestDoctorComfyuiUpscaleModel:
    """The ComfyUI upscale model is a hard runtime requirement since the
    built-in workflow generates at native resolution and upscales with it.

    The engine deliberately does NOT degrade silently when the model is
    missing — ComfyUI errors and the pipeline raises. This check exists so
    users learn that up front via ``automedia doctor``.
    """

    @staticmethod
    def _config(models_path=None, model="RealESRGAN_x4plus.pth"):
        return {
            "engines": {
                "image": {"comfyui": {"comfyui_models_path": models_path, "upscale_model": model}}
            }
        }

    def test_reports_present_when_file_exists(self, doctor: Doctor, tmp_path):
        d = tmp_path / "upscale_models"
        d.mkdir()
        (d / "RealESRGAN_x4plus.pth").write_bytes(b"x")
        with patch(
            "automedia.core.config_loader.load_config", return_value=self._config(str(tmp_path))
        ):
            ok, msg = doctor._check_comfyui_upscale_model()
        assert ok is True
        assert "present" in msg

    def test_reports_missing_when_path_set_but_absent(self, doctor: Doctor, tmp_path):
        with patch(
            "automedia.core.config_loader.load_config", return_value=self._config(str(tmp_path))
        ):
            ok, msg = doctor._check_comfyui_upscale_model()
        assert ok is False
        assert "missing" in msg

    def test_unverifiable_when_models_path_unset(self, doctor: Doctor):
        """No configured path must NOT be reported as a failure.

        ComfyUI may run remotely or in Docker, so a guess would produce
        false alarms. Tri-state ``None`` is the only honest answer.
        """
        with patch("automedia.core.config_loader.load_config", return_value=self._config(None)):
            ok, msg = doctor._check_comfyui_upscale_model()
        assert ok is None
        assert "comfyui_models_path" in msg

    def test_unverifiable_is_not_reported_as_broken(self, doctor: Doctor):
        """check_dependencies must not raise a false 'not installed' alarm.

        This is the regression guard: ``installed`` is computed as
        ``ok is not False`` precisely so an unverifiable model stays quiet.
        """
        with (
            patch.object(doctor, "_resolve_path", return_value="/usr/bin/ok"),
            patch.object(doctor, "_get_version", return_value="1.0"),
            patch.object(doctor, "_check_comfyui_http", return_value=(True, "ok")),
            patch.object(doctor, "_check_llm_api", return_value=(True, "ok")),
            patch.object(doctor, "_check_chrome_headless", return_value=(True, None)),
            patch("automedia.core.config_loader.load_config", return_value=self._config(None)),
        ):
            results = doctor.check_dependencies()
        dep = next(r for r in results if r["name"] == "comfyui_upscale_model")
        assert dep["model_present"] is None
        assert dep["installed"] is True

    def test_custom_model_name_respected(self, doctor: Doctor, tmp_path):
        """A user-configured upscale_model must be checked, not the default."""
        d = tmp_path / "upscale_models"
        d.mkdir()
        (d / "custom_x2.pth").write_bytes(b"x")
        cfg = self._config(str(tmp_path), model="custom_x2.pth")
        with patch("automedia.core.config_loader.load_config", return_value=cfg):
            ok, _ = doctor._check_comfyui_upscale_model()
        assert ok is True

    def test_install_instructions_exist(self, doctor: Doctor):
        assert doctor.get_install_instructions("comfyui_upscale_model") is not None


class TestDoctorChromeResolution:
    """Issue #227: chrome is resolved via hyperframes (the render authority)."""

    def test_hyperframes_path_preferred(self, doctor: Doctor):
        with (
            patch.object(
                Doctor,
                "_hyperframes_browser_path",
                return_value="/opt/hf/chrome-headless-shell",
            ),
            patch.object(doctor, "_resolve_path", return_value="/usr/bin/google-chrome"),
        ):
            assert doctor._resolve_chrome() == "/opt/hf/chrome-headless-shell"

    def test_falls_back_to_path_when_hyperframes_missing(self, doctor: Doctor):
        with (
            patch.object(Doctor, "_hyperframes_browser_path", return_value=None),
            patch.object(doctor, "_resolve_path", return_value="/usr/bin/chromium"),
        ):
            assert doctor._resolve_chrome() == "/usr/bin/chromium"

    def test_hyperframes_browser_path_returns_existing_last_line(self, tmp_path):
        binary = tmp_path / "chrome-headless-shell"
        binary.write_text("#!/bin/sh\n", encoding="utf-8")
        result = MagicMock(returncode=0, stdout=f"banner line\n{binary}\n", stderr="")
        with (
            patch("automedia.core.doctor.shutil.which", return_value="/usr/bin/hyperframes"),
            patch("automedia.core.doctor.subprocess.run", return_value=result),
        ):
            assert Doctor._hyperframes_browser_path() == str(binary)

    def test_hyperframes_browser_path_none_when_absent(self):
        with patch("automedia.core.doctor.shutil.which", return_value=None):
            assert Doctor._hyperframes_browser_path() is None

    def test_hyperframes_browser_path_none_on_failure(self):
        result = MagicMock(returncode=1, stdout="", stderr="no browser")
        with (
            patch("automedia.core.doctor.shutil.which", return_value="/usr/bin/hyperframes"),
            patch("automedia.core.doctor.subprocess.run", return_value=result),
        ):
            assert Doctor._hyperframes_browser_path() is None

    def test_hyperframes_browser_path_none_when_reported_path_missing(self):
        result = MagicMock(returncode=0, stdout="/does/not/exist\n", stderr="")
        with (
            patch("automedia.core.doctor.shutil.which", return_value="/usr/bin/hyperframes"),
            patch("automedia.core.doctor.subprocess.run", return_value=result),
        ):
            assert Doctor._hyperframes_browser_path() is None


class TestDoctorChromeRemediation:
    """Issue #227: WSL must get Linux-Chrome guidance, not irrelevant apt libs."""

    def test_wsl_windows_shim_points_at_linux_chrome(self, tmp_path):
        shim = tmp_path / "google-chrome"
        shim.write_text(
            '#!/bin/bash\nexec "/mnt/c/Program Files/Google/Chrome/Application/chrome.exe" "$@"\n',
            encoding="utf-8",
        )
        dep = {
            "name": "chrome",
            "installed": True,
            "path": str(shim),
            "headless_ok": False,
            "headless_message": "Invalid argument",
        }
        with patch.object(Doctor, "_is_wsl", return_value=True):
            msg = Doctor.chrome_remediation(dep)
        assert msg is not None
        assert "Linux Chrome" in msg
        assert "hyperframes browser ensure" in msg
        assert "libnss3" not in msg

    def test_wsl_no_browser_mentions_linux_chrome(self):
        dep = {
            "name": "chrome",
            "installed": False,
            "path": None,
            "headless_ok": False,
            "headless_message": None,
        }
        with patch.object(Doctor, "_is_wsl", return_value=True):
            msg = Doctor.chrome_remediation(dep)
        assert msg is not None
        assert "Linux Chrome" in msg

    def test_non_wsl_headless_failure_uses_headless_deps(self):
        dep = {
            "name": "chrome",
            "installed": True,
            "path": "/usr/bin/google-chrome",
            "headless_ok": False,
            "headless_message": "missing lib",
        }
        with patch.object(Doctor, "_is_wsl", return_value=False):
            msg = Doctor.chrome_remediation(dep)
        assert msg is not None
        # Assert *content*, not just "equals whatever the helper returns" — a
        # tautology would pass even if the helper itself regressed.  The text is
        # OS-specific (apt/libnss3 on Linux, "out of the box" on Windows), so
        # pin the platform's own marker.
        assert msg == Doctor.get_headless_chrome_instructions()
        if sys.platform == "win32":
            assert "out of the box" in msg
        else:
            assert "libnss3" in msg
        # …and never the WSL "install a Linux Chrome" advice.
        assert "A Windows browser cannot be driven headless" not in msg

    def test_healthy_chrome_has_no_remediation(self):
        dep = {
            "name": "chrome",
            "installed": True,
            "path": "/opt/hf/shell",
            "headless_ok": True,
            "headless_message": None,
        }
        assert Doctor.chrome_remediation(dep) is None

    def test_windows_side_path_detection(self, tmp_path):
        assert Doctor._is_windows_side_chrome(
            "/mnt/c/Program Files/Google/Chrome/Application/chrome.exe"
        )
        assert Doctor._is_windows_side_chrome(r"C:\Program Files\Google\Chrome\chrome.exe")
        shim = tmp_path / "google-chrome"
        shim.write_text('exec "chrome.exe" "$@"\n', encoding="utf-8")
        assert Doctor._is_windows_side_chrome(str(shim))
        assert not Doctor._is_windows_side_chrome("/usr/bin/google-chrome")


class TestDoctorEnvFile:
    """Issue #542: doctor reports the resolved .env source."""

    def test_env_file_dependency_reported(
        self, doctor: Doctor, tmp_path, monkeypatch: pytest.MonkeyPatch
    ):
        from automedia.core.env_overlay import reset_dotenv_overlay_cache

        env_file = tmp_path / ".env"
        env_file.write_text("FOO_542=bar\n", encoding="utf-8")
        monkeypatch.setenv("AUTOMEDIA_DOTENV_PATH", str(env_file))
        reset_dotenv_overlay_cache()

        with (
            patch.object(Doctor, "_hyperframes_browser_path", return_value=None),
            patch.object(doctor, "_resolve_path", return_value="/usr/bin/ok"),
            patch.object(doctor, "_get_version", return_value="1.0"),
            patch.object(doctor, "_check_comfyui_http", return_value=(True, "ok")),
            patch.object(doctor, "_check_comfyui_upscale_model", return_value=(True, "present")),
            patch.object(doctor, "_check_llm_api", return_value=(True, "ok")),
            patch.object(doctor, "_check_chrome_headless", return_value=(True, None)),
        ):
            results = doctor.check_dependencies()

        dep = next(r for r in results if r["name"] == "env_file")
        assert dep["env_path"]
        assert dep["env_exists"] is Path(dep["env_path"]).is_file()
        assert dep["env_source"] == "AUTOMEDIA_DOTENV_PATH"
        assert dep["installed"] is True
        assert dep["path"] == str(env_file)


class TestDoctorVisionSlot:
    """Issue #638 follow-up: doctor must flag a vision slot pointed at a
    text-only model.

    ``llm_api`` probes ``text_generation`` only, so a ``llm.vision.model``
    pointed at a plain text model passed ``automedia doctor`` silently while
    V1 recorded every frame as unjudged. ``_check_vision_slot`` is a purely
    static check — no network, fast, offline-safe.
    """

    def test_vision_slot_missing_config_fails(self, doctor: Doctor):
        """No ``llm.vision`` section at all → fail with actionable message."""
        ok, msg = Doctor._check_vision_slot({"llm": {"text_generation": {"model": "gpt-4o-mini"}}})
        assert ok is False
        assert msg is not None
        assert "no vision model" in msg

    def test_vision_slot_empty_model_fails(self, doctor: Doctor):
        """``vision.model == ''`` → fail (same as missing)."""
        ok, msg = Doctor._check_vision_slot(
            {"llm": {"vision": {"model": ""}, "text_generation": {"model": "gpt-4o-mini"}}}
        )
        assert ok is False
        assert msg is not None
        assert "no vision model" in msg

    def test_vision_slot_same_model_as_text_fails(self, doctor: Doctor):
        """vision.model == text_generation.model → fail, name the model."""
        ok, msg = Doctor._check_vision_slot(
            {
                "llm": {
                    "vision": {"provider": "spark", "model": "spark-x2.6"},
                    "text_generation": {"provider": "spark", "model": "spark-x2.6"},
                }
            }
        )
        assert ok is False
        assert msg is not None
        assert "spark-x2.6" in msg
        assert "multimodal" in msg

    def test_vision_slot_distinct_model_passes(self, doctor: Doctor):
        """A distinct multimodal vision model → pass with provider/model."""
        ok, msg = Doctor._check_vision_slot(
            {
                "llm": {
                    "vision": {"provider": "zhipu", "model": "glm-4v-flash"},
                    "text_generation": {"provider": "spark", "model": "spark-x2.6"},
                }
            }
        )
        assert ok is True
        assert msg == "zhipu/glm-4v-flash"

    def test_check_dependencies_includes_vision_slot(self, doctor: Doctor):
        """check_dependencies() must report a ``vision_slot`` entry."""
        with (
            patch.object(doctor, "_resolve_path", return_value="/usr/bin/ok"),
            patch.object(doctor, "_get_version", return_value="1.0"),
            patch.object(doctor, "_check_comfyui_http", return_value=(True, "ok")),
            patch.object(doctor, "_check_comfyui_upscale_model", return_value=(True, "present")),
            patch.object(doctor, "_check_llm_api", return_value=(True, "ok")),
            patch.object(doctor, "_check_chrome_headless", return_value=(True, None)),
            patch(
                "automedia.core.config_loader.load_config",
                return_value={"llm": {"vision": {"provider": "zhipu", "model": "glm-4v-flash"}}},
            ),
        ):
            results = doctor.check_dependencies()
        dep = next(r for r in results if r["name"] == "vision_slot")
        assert dep["installed"] is True
        assert dep["version"] == "zhipu/glm-4v-flash"
