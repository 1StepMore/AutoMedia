"""Sandbox isolation tests (#333/#334)."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from automedia.core.env_overlay import reset_dotenv_overlay_cache
from automedia.validation.adapters import CLIAdapter
from automedia.validation.sandbox import (
    CONFIG_ENV,
    KEEP_ENV,
    PROJECTS_ENV,
    validation_sandbox,
)
from automedia.validation.schema import Step


def _cli(command: str, timeout: float | None = None) -> Step:
    data = {
        "name": "run",
        "kind": "cli",
        "check": "runs",
        "standard": "founder-expectations.F01",
        "command": command,
        "expect": {"success": True},
    }
    if timeout is not None:
        data["timeout_seconds"] = timeout
    return Step.from_dict(data)


class TestSandboxDirectories:
    def test_creates_both_dirs_and_exports_them(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv(CONFIG_ENV, raising=False)
        monkeypatch.delenv(PROJECTS_ENV, raising=False)
        with validation_sandbox() as sandbox:
            assert sandbox.temporary is True
            assert sandbox.config_dir.is_dir()
            assert sandbox.projects_dir.is_dir()
            assert os.environ[CONFIG_ENV] == str(sandbox.config_dir)
            assert os.environ[PROJECTS_ENV] == str(sandbox.projects_dir)
            root = sandbox.root
        assert not root.exists()
        assert CONFIG_ENV not in os.environ
        assert PROJECTS_ENV not in os.environ

    def test_explicit_dirs_are_honoured(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        config = tmp_path / "cfg"
        projects = tmp_path / "proj"
        config.mkdir()
        projects.mkdir()
        monkeypatch.setenv(CONFIG_ENV, str(config))
        monkeypatch.setenv(PROJECTS_ENV, str(projects))
        with validation_sandbox() as sandbox:
            assert sandbox.temporary is False
            assert sandbox.config_dir == config.resolve()
            assert sandbox.projects_dir == projects.resolve()
        assert config.is_dir() and projects.is_dir()

    def test_missing_half_only_fills_that_half(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        config = tmp_path / "cfg"
        config.mkdir()
        monkeypatch.setenv(CONFIG_ENV, str(config))
        monkeypatch.delenv(PROJECTS_ENV, raising=False)
        with validation_sandbox() as sandbox:
            assert sandbox.config_dir == config.resolve()
            assert sandbox.projects_dir == sandbox.root / "projects"

    def test_keep_env_preserves_the_root(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv(CONFIG_ENV, raising=False)
        monkeypatch.delenv(PROJECTS_ENV, raising=False)
        monkeypatch.setenv(KEEP_ENV, "1")
        with validation_sandbox() as sandbox:
            root = sandbox.root
        assert root.is_dir()
        import shutil

        shutil.rmtree(root, ignore_errors=True)


class TestCallerEnvLiteralGuard:
    """Issue #566: caller values with unresolved ${...} must fail loud.

    A caller value carrying a self-referential ``${VAR}`` used to flow into
    pathlib verbatim: scenario steps' one-pass ``os.path.expandvars``
    substitutes the variable with the poisoned value (the embedded reference
    stays literal) and the pipeline's ``env_lookup`` reads it verbatim, so
    project writes landed under a literal ``${AUTOMEDIA_PROJECTS_DIR}/...``
    directory relative to the CWD.  The sandbox now expands what resolves and
    rejects the rest before any directory is touched.
    """

    def test_self_referential_value_raises_instead_of_creating_literal_dirs(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from automedia.validation.sandbox import SandboxEnvError

        monkeypatch.chdir(tmp_path)
        monkeypatch.setenv(CONFIG_ENV, str(tmp_path / "cfg"))
        monkeypatch.setenv(PROJECTS_ENV, "${AUTOMEDIA_PROJECTS_DIR}")
        with pytest.raises(SandboxEnvError) as excinfo:
            validation_sandbox().__enter__()
        assert "${AUTOMEDIA_PROJECTS_DIR}" in str(excinfo.value)
        # No literal-named residue in the CWD.
        assert not list(tmp_path.iterdir()), sorted(p.name for p in tmp_path.iterdir())

    def test_resolvable_reference_is_expanded(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        base = tmp_path / "base"
        base.mkdir()
        monkeypatch.setenv("REPRO_566_BASE", str(base))
        monkeypatch.setenv(CONFIG_ENV, "${REPRO_566_BASE}/cfg")
        monkeypatch.setenv(PROJECTS_ENV, "${REPRO_566_BASE}/proj")
        with validation_sandbox() as sandbox:
            assert sandbox.temporary is False
            assert sandbox.config_dir == (base / "cfg").resolve()
            assert sandbox.projects_dir == (base / "proj").resolve()

    def test_plain_values_pass_through_unchanged(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        config = tmp_path / "cfg"
        config.mkdir()
        monkeypatch.setenv(CONFIG_ENV, str(config))
        monkeypatch.setenv(PROJECTS_ENV, str(tmp_path / "proj"))
        with validation_sandbox() as sandbox:
            assert sandbox.config_dir == config.resolve()
            assert sandbox.projects_dir == (tmp_path / "proj").resolve()

    def test_mixed_branch_rejects_a_literal_projects_value(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The owned-config/caller-projects mix normalizes the caller half too."""
        from automedia.validation.sandbox import SandboxEnvError

        config = tmp_path / "cfg"
        config.mkdir()
        monkeypatch.setenv(CONFIG_ENV, str(config))
        monkeypatch.setenv(PROJECTS_ENV, "${UNSET_VAR_566}/proj")
        with pytest.raises(SandboxEnvError):
            validation_sandbox().__enter__()


class TestSandboxAllowlistProvisioning:
    """The sandbox provisions a scoped allowlist (T2-2 pairing).

    The MCP tools gate caller-supplied paths fail-closed; committed
    scenarios address sandbox paths (``base_dir: ${AUTOMEDIA_PROJECTS_DIR}``,
    ``/tmp/automedia/`` recovery paths), so the sandbox must carry its own
    allowlist or those steps would flip to ALLOWLIST_DENIED.
    """

    def test_owned_sandbox_provisions_scoped_allowlist(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from automedia.mcp.allowlist import check_path_allowed

        monkeypatch.delenv("AUTOMEDIA_MCP_ALLOWLIST_PATH", raising=False)
        with validation_sandbox() as sandbox:
            allowlist_path = os.environ["AUTOMEDIA_MCP_ALLOWLIST_PATH"]
            assert allowlist_path
            assert sandbox.env.get("AUTOMEDIA_MCP_ALLOWLIST_PATH") == allowlist_path
            assert check_path_allowed(str(sandbox.projects_dir)) is True
            assert check_path_allowed(str(sandbox.config_dir)) is True
            # Recovery scenarios pin /tmp/automedia/ paths.
            assert check_path_allowed("/tmp/automedia/recovery-x") is True
            assert check_path_allowed(str(sandbox.root.parent / "elsewhere")) is False

        assert "AUTOMEDIA_MCP_ALLOWLIST_PATH" not in os.environ
        # Cache reset on exit: the tmp dirs are no longer allowed.
        assert check_path_allowed(str(sandbox.projects_dir)) is False

    def test_sandbox_allowlist_grants_committed_scenarios(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Partial-pass scenarios extract ``scenarios/fixtures/`` through MCP.

        The sandbox overrides ``AUTOMEDIA_MCP_ALLOWLIST_PATH``, so it must
        carry ``./scenarios/`` itself or the shipped allowlist is bypassed and
        ``extract_brief`` flips the scenario to ``failed``.
        """
        from automedia.mcp.allowlist import check_path_allowed

        monkeypatch.delenv("AUTOMEDIA_MCP_ALLOWLIST_PATH", raising=False)
        monkeypatch.delenv(CONFIG_ENV, raising=False)
        monkeypatch.delenv(PROJECTS_ENV, raising=False)
        monkeypatch.chdir(Path(__file__).resolve().parents[2])

        with validation_sandbox():
            fixture = Path.cwd() / "scenarios" / "fixtures" / "sample-draft.md"
            assert check_path_allowed(str(fixture)) is True

    def test_explicit_dirs_branch_also_provisions(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from automedia.mcp.allowlist import check_path_allowed

        config = tmp_path / "cfg"
        projects = tmp_path / "proj"
        config.mkdir()
        projects.mkdir()
        monkeypatch.setenv(CONFIG_ENV, str(config))
        monkeypatch.setenv(PROJECTS_ENV, str(projects))
        monkeypatch.delenv("AUTOMEDIA_MCP_ALLOWLIST_PATH", raising=False)

        with validation_sandbox() as sandbox:
            assert sandbox.temporary is False
            assert os.environ["AUTOMEDIA_MCP_ALLOWLIST_PATH"]
            assert check_path_allowed(str(projects)) is True
            assert check_path_allowed(str(tmp_path / "denied")) is False

    def test_caller_allowlist_path_is_honoured(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        custom = tmp_path / "custom.yaml"
        custom.write_text(f"allowed_directories:\n  - {tmp_path}\n", encoding="utf-8")
        monkeypatch.setenv("AUTOMEDIA_MCP_ALLOWLIST_PATH", str(custom))
        monkeypatch.delenv(CONFIG_ENV, raising=False)
        monkeypatch.delenv(PROJECTS_ENV, raising=False)

        with validation_sandbox():
            assert os.environ["AUTOMEDIA_MCP_ALLOWLIST_PATH"] == str(custom)


class TestIdempotency:
    def test_each_invocation_starts_from_a_clean_config(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.delenv(CONFIG_ENV, raising=False)
        monkeypatch.delenv(PROJECTS_ENV, raising=False)
        with validation_sandbox() as first:
            first_config = first.config_dir
            (first_config / "accounts").mkdir()
            assert (first_config / "accounts").is_dir()
        with validation_sandbox() as second:
            assert second.config_dir != first_config
            assert not (second.config_dir / "accounts").exists()


class TestModelConfigSeeding:
    """Owned config dirs are seeded so ``automedia run`` clears its precheck (#466)."""

    def _isolate_env(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
        _isolate_ambient_llm_env(monkeypatch, tmp_path)

    def test_owned_sandbox_seeds_minimal_model_config(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import yaml

        fixture_root = tmp_path / "project"
        fixture_root.mkdir(parents=True)
        monkeypatch.chdir(fixture_root)
        self._isolate_env(monkeypatch, tmp_path)
        with validation_sandbox() as sandbox:
            seed_path = sandbox.config_dir / "model_config.yaml"
            assert seed_path.is_file()
            data = yaml.safe_load(seed_path.read_text(encoding="utf-8"))
        # #731: slots that already resolve (e.g. text_generation via
        # manifests/defaults.yaml) are NOT re-seeded.  Seeded slots keep the
        # ``automedia init`` minimal skeleton (openai / gpt-4o-mini / "").
        assert "vision" in data["llm"]
        slot = data["llm"]["vision"]
        assert slot["provider"] == "openai"
        assert slot["model"] == "gpt-4o-mini"
        assert slot["api_key"] == ""

    def test_seed_covers_all_llm_slots(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """#646 / #731: 干净沙箱里四个 LLM task slot 解析后都有非空 model。

        #646 的不变量在解析层成立（防止 V1 每场 unjudged 却整门读绿）。
        #731 之后种子文件只覆盖 defaults.yaml 解析不到的 slot，因此本测试
        断言 ``load_config()`` 的解析结果，而不是种子文件的内容。
        """
        from automedia.core.config_loader import load_config

        fixture_root = tmp_path / "project"
        fixture_root.mkdir(parents=True)
        monkeypatch.chdir(fixture_root)
        self._isolate_env(monkeypatch, tmp_path)
        with validation_sandbox():
            cfg = load_config()
        slots = cfg["llm"]
        for name in ("text_generation", "vision", "subtitle_proofread", "translation"):
            assert slots[name]["model"], name

    def test_caller_config_dir_untouched(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """#646 回归保护：显式 export ``AUTOMEDIA_CONFIG_DIR`` 时目录零变化。

        seed 扩容只对 sandbox **owned** 的 config dir 生效；调用方自己的目录
        里的每个文件（内容与字节）在 sandbox 进出后都必须原样。
        """
        config_dir = tmp_path / "config"
        projects_dir = tmp_path / "projects"
        config_dir.mkdir()
        projects_dir.mkdir()
        (config_dir / "model_config.yaml").write_text(
            "llm:\n  text_generation:\n    provider: glm\n", encoding="utf-8"
        )
        (config_dir / "brand.yaml").write_text("brand:\n  tone: mine\n", encoding="utf-8")
        before = {p.name: p.read_bytes() for p in config_dir.iterdir()}

        monkeypatch.setenv(CONFIG_ENV, str(config_dir))
        monkeypatch.setenv(PROJECTS_ENV, str(projects_dir))
        with validation_sandbox():
            pass

        after = {p.name: p.read_bytes() for p in config_dir.iterdir()}
        assert after == before
        assert (config_dir / "model_config.yaml").read_text(encoding="utf-8") == (
            "llm:\n  text_generation:\n    provider: glm\n"
        )

    def test_seed_is_removed_with_the_sandbox(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv(CONFIG_ENV, raising=False)
        monkeypatch.delenv(PROJECTS_ENV, raising=False)
        with validation_sandbox() as sandbox:
            seed_path = sandbox.config_dir / "model_config.yaml"
            root = sandbox.root
            assert seed_path.is_file()
        assert not root.exists()
        assert not seed_path.exists()

    def test_explicit_config_dir_is_never_seeded(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        config_dir = tmp_path / "config"
        projects_dir = tmp_path / "projects"
        config_dir.mkdir()
        projects_dir.mkdir()
        monkeypatch.setenv(CONFIG_ENV, str(config_dir))
        monkeypatch.setenv(PROJECTS_ENV, str(projects_dir))
        with validation_sandbox():
            pass
        assert not (config_dir / "model_config.yaml").exists()

    def test_seed_helper_never_clobbers_an_existing_file(self, tmp_path: Path) -> None:
        from automedia.validation.sandbox import _seed_model_config

        existing = tmp_path / "model_config.yaml"
        existing.write_text("llm:\n  text_generation:\n    provider: glm\n", encoding="utf-8")
        assert _seed_model_config(tmp_path) == existing
        assert "provider: glm" in existing.read_text(encoding="utf-8")


_AMBIENT_LLM_ENV = (
    "AUTOMEDIA_LLM_PROVIDER",
    "AUTOMEDIA_LLM_MODEL",
    "AUTOMEDIA_LLM_BASE_URL",
    "AUTOMEDIA_LLM_API_KEY",
    "AUTOMEDIA_LLM_VISION_PROVIDER",
    "AUTOMEDIA_LLM_VISION_MODEL",
    "AUTOMEDIA_LLM_VISION_BASE_URL",
    "AUTOMEDIA_LLM_VISION_API_KEY",
    "AUTOMEDIA_LLM_PROOFREAD_PROVIDER",
    "AUTOMEDIA_LLM_PROOFREAD_MODEL",
    "AUTOMEDIA_LLM_PROOFREAD_BASE_URL",
    "AUTOMEDIA_LLM_PROOFREAD_API_KEY",
    "AUTOMEDIA_LLM_TRANSLATION_PROVIDER",
    "AUTOMEDIA_LLM_TRANSLATION_MODEL",
    "AUTOMEDIA_LLM_TRANSLATION_BASE_URL",
    "AUTOMEDIA_LLM_TRANSLATION_API_KEY",
)


def _isolate_ambient_llm_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    # The ambient machine must not leak its own LLM layer into the test.
    for name in _AMBIENT_LLM_ENV:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.delenv(CONFIG_ENV, raising=False)
    monkeypatch.delenv(PROJECTS_ENV, raising=False)
    # #731: the machine-local ~/.automedia/.env overlay is its own config
    # layer (env_lookup falls back to it when os.environ is unset).  Point it
    # at an absent file so resolution inside the test is hermetic.  The
    # overlay parses once per process and is cached, so drop the cache and
    # restore it after the test (pytest's MonkeyPatch has no ``finalize``;
    # ``setattr`` records the post-reset value and puts it back at teardown).
    monkeypatch.setenv("AUTOMEDIA_DOTENV_PATH", str(tmp_path / "absent.env"))
    reset_dotenv_overlay_cache()
    monkeypatch.setattr("automedia.core.env_overlay._overlay_cache", None)
    monkeypatch.setenv("AUTOMEDIA_LLM_API_KEY", "fixture-key")


class TestSeedDoesNotOverrideResolvedModels:
    """#731: the placeholder seed must not clobber other layers' models.

    The seed is still required (``automedia run``'s precheck #466 and the
    four-slot contract #646), but it may only fill slots no other layer
    resolved — otherwise its ``gpt-4o-mini`` pairs with the project layer's
    real ``base_url`` and upstream rejects the request
    (``400 10404 no category route found upstream``).
    """

    def _isolate_env(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
        _isolate_ambient_llm_env(monkeypatch, tmp_path)

    def test_project_layer_model_and_base_url_survive_the_seed(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import yaml

        from automedia.core.config_loader import load_config

        fixture_root = tmp_path / "project"
        project_config = fixture_root / ".automedia"
        project_config.mkdir(parents=True)
        (project_config / "config.yaml").write_text(
            yaml.safe_dump(
                {
                    "llm": {
                        "text_generation": {
                            "provider": "openai",
                            "model": "fixture-model",
                            "base_url": "http://fixture.invalid/v1",
                        }
                    }
                }
            ),
            encoding="utf-8",
        )
        monkeypatch.chdir(fixture_root)
        self._isolate_env(monkeypatch, tmp_path)

        with validation_sandbox(environ={"AUTOMEDIA_LLM_API_KEY": "fixture-key"}) as sandbox:
            assert (sandbox.config_dir / "model_config.yaml").is_file()
            cfg = load_config()

        text_generation = cfg["llm"]["text_generation"]
        assert text_generation["model"] == "fixture-model"
        assert text_generation["model"] != "gpt-4o-mini"
        assert text_generation["base_url"] == "http://fixture.invalid/v1"

    def test_clean_sandbox_still_seeds_the_unresolved_slots(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from automedia.core.config_loader import load_config

        monkeypatch.chdir(tmp_path)  # no .automedia/ project layer
        self._isolate_env(monkeypatch, tmp_path)

        with validation_sandbox(environ={"AUTOMEDIA_LLM_API_KEY": "fixture-key"}) as sandbox:
            seed_path = sandbox.config_dir / "model_config.yaml"
            assert seed_path.is_file()
            cfg = load_config()

        text_generation = cfg["llm"]["text_generation"]
        assert text_generation["model"]  # precheck shape preserved
        assert text_generation["provider"]
        for slot in ("vision", "subtitle_proofread", "translation"):
            assert cfg["llm"][slot]["model"], slot


class TestCliAdapterExpansion:
    def test_expands_env_vars_in_commands(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("AUTOMEDIA_TEST_DIR", "/tmp/automedia-expand")
        result = CLIAdapter().run(_cli("echo ${AUTOMEDIA_TEST_DIR}"))
        assert result.ok is True
        assert "/tmp/automedia-expand" in result.output["stdout"]

    def test_tool_arguments_expand_env_vars(self, monkeypatch: pytest.MonkeyPatch) -> None:
        captured: dict[str, object] = {}

        class _Server:
            async def call_tool(self, name: str, arguments: dict[str, object]) -> object:
                captured.update(arguments)
                return {"success": True}

        from automedia.validation.adapters import ToolAdapter

        monkeypatch.setenv("AUTOMEDIA_TEST_DIR", "/tmp/automedia-expand")
        step = Step.from_dict(
            {
                "name": "call",
                "kind": "tool",
                "check": "runs",
                "standard": "tool.contract",
                "tool": "health_check",
                "arguments": {
                    "base_dir": "${AUTOMEDIA_TEST_DIR}",
                    "nested": ["${AUTOMEDIA_TEST_DIR}"],
                },
                "expect": {"success": True},
            }
        )
        import asyncio

        asyncio.run(ToolAdapter(_Server()).run_async(step))
        assert captured["base_dir"] == "/tmp/automedia-expand"
        assert captured["nested"] == ["/tmp/automedia-expand"]

    def test_file_step_expands_env_vars(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        target = tmp_path / "artifact.txt"
        target.write_text("ok", encoding="utf-8")
        monkeypatch.setenv("AUTOMEDIA_TEST_FILE", str(target))
        from automedia.validation.adapters import FileAdapter

        step = Step.from_dict(
            {
                "name": "inspect",
                "kind": "file",
                "check": "exists",
                "standard": "founder-expectations.F01",
                "command": "${AUTOMEDIA_TEST_FILE}",
                "expect": {"artifact_exists": "${AUTOMEDIA_TEST_FILE}"},
            }
        )
        result = FileAdapter().run(step)
        assert result.ok is True
        assert result.output["exists"] is True
