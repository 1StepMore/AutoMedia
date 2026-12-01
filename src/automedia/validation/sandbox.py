"""Per-invocation filesystem isolation for validation runs (#333/#334).

Validation runs are evidence-gathering, not production: they must never write
accounts, brand profiles, or project directories into the user's real
``~/.automedia`` tree or the repository root.  A suite-level sandbox gives every
invocation a private ``config/`` and ``projects/`` directory under one temporary
root, then removes it.

Explicit is honored: a caller who already exported ``AUTOMEDIA_CONFIG_DIR`` or
``AUTOMEDIA_PROJECTS_DIR`` keeps that location; the sandbox only fills in the
missing half.  A caller value may reference other variables (``${VAR}`` is
expanded); a value that still names an unresolved reference after expansion
raises :class:`SandboxEnvError` instead of silently creating literal-named
directories (#566).  ``AUTOMEDIA_VALIDATION_KEEP_SANDBOX=1`` preserves the root
for post-mortem inspection.

The owned ``config/`` is seeded with a minimal ``model_config.yaml`` (the same
template ``automedia init`` writes) because ``automedia run`` refuses to start
without that file even when ``AUTOMEDIA_LLM_*`` is fully exported (#466); a
caller-owned config directory is never seeded.  A scenario that genuinely
needs "no config" behaviour can delete the seed in a step
(``rm -f ${AUTOMEDIA_CONFIG_DIR}/model_config.yaml``) — the scenario-level
switch without product changes.

The sandbox also provisions a scoped ``mcp_allowlist.yaml`` (via
``AUTOMEDIA_MCP_ALLOWLIST_PATH``) covering the sandbox dirs and
``/tmp/automedia/``, so the MCP tools' fail-closed allowlist checks pass for
scenario steps that address sandbox paths — unless the caller already
exported their own allowlist path.
"""

from __future__ import annotations

import logging
import os
import shutil
import tempfile
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

log = logging.getLogger(__name__)

CONFIG_ENV = "AUTOMEDIA_CONFIG_DIR"
PROJECTS_ENV = "AUTOMEDIA_PROJECTS_DIR"
KEEP_ENV = "AUTOMEDIA_VALIDATION_KEEP_SANDBOX"
ALLOWLIST_ENV = "AUTOMEDIA_MCP_ALLOWLIST_PATH"

_TRUTHY = frozenset({"1", "true", "yes"})


class SandboxEnvError(ValueError):
    """A caller-provided sandbox env value is unusable (issue #566).

    A caller value carrying an unexpanded ``${...}`` reference flows into
    ``pathlib`` verbatim: scenario steps' one-pass ``os.path.expandvars``
    substitutes the variable with the poisoned value (whose embedded
    reference stays literal — expandvars never re-scans substituted text),
    and the pipeline's ``env_lookup`` reads it verbatim, so project writes
    land under a literal ``${VAR}/...`` directory relative to the CWD.
    Failing loud beats silently creating literal dirs.
    """


def _normalize_caller_dir(env_name: str, raw: str) -> str:
    """Expand ``${VAR}`` references in a caller dir value; reject leftovers.

    Called on every ``AUTOMEDIA_CONFIG_DIR`` / ``AUTOMEDIA_PROJECTS_DIR``
    value entering the sandbox, in both branches: a resolvable reference is
    expanded (the caller may legitimately reference another variable); a
    value that STILL names an unresolved reference after expansion is a
    caller-environment bug (#566) and raises :class:`SandboxEnvError` with
    the fix spelled out.
    """
    expanded = os.path.expandvars(raw)
    if "${" in expanded:
        raise SandboxEnvError(
            f"{env_name} still contains an unresolved ${{...}} reference after "
            f"expansion ({expanded!r}) — fix the caller environment before "
            "exporting (expand the value), or unset the variable to let the "
            "sandbox own the directory."
        )
    return expanded


#: Seed written into a sandbox-owned ``config/`` so journey/produce scenarios
#: clear ``automedia run``'s model-config precheck (#466).  The template is
#: the same minimal shape ``automedia init`` writes (``init_cmd._init_minimal``:
#: provider/model placeholders with an empty ``api_key``) — credentials keep
#: coming from the ``AUTOMEDIA_LLM_*`` environment layer, which outranks file
#: config.  All four LLM task slots are seeded (#646): with only
#: ``text_generation`` present, an owned config dir is the *only* file-layer
#: config in a validation run, so ``llm.vision`` resolved to nothing and V1
#: silently recorded every scene ``unjudged`` while the gate still read as
#: green.  Callers who export their own ``AUTOMEDIA_CONFIG_DIR`` keep their
#: directory untouched (explicit wins, same as the config/projects vars).
#:
#: The seed only fills slots no other layer resolved (#731): its placeholder
#: model used to clobber a real project-layer model (e.g. ``spark-x2.6``) while
#: keeping that layer's ``base_url``, producing a mixed pair that upstream
#: rejected with ``400 10404 no category route found upstream``.
_MODEL_CONFIG_SEED: dict[str, dict[str, dict[str, str]]] = {
    "llm": {
        "text_generation": {
            "provider": "openai",
            "model": "gpt-4o-mini",
            "api_key": "",
        },
        "vision": {
            "provider": "openai",
            "model": "gpt-4o-mini",
            "api_key": "",
        },
        "subtitle_proofread": {
            "provider": "openai",
            "model": "gpt-4o-mini",
            "api_key": "",
        },
        "translation": {
            "provider": "openai",
            "model": "gpt-4o-mini",
            "api_key": "",
        },
    },
}


_LLM_SEED_SLOTS = ("text_generation", "vision", "subtitle_proofread", "translation")


def _pre_resolved_model_slots(config_dir: Path) -> dict[str, str]:
    """Resolve the layered model config against a still-empty owned dir (#731).

    Runs the real :func:`load_config` layering (built-in defaults → CWD
    ``.automedia/`` → the sandbox-owned user root → ``AUTOMEDIA_*`` env)
    *before* the seed exists, so the seed can only fill slots no other layer
    resolved.  Pointing the user config root at the empty sandbox dir keeps
    the real user layer (``~/.automedia``) out, exactly like the run itself.

    Sandbox setup must never crash here: a resolution failure falls back to
    the previous behaviour (seed every slot) with a warning.
    """
    previous = os.environ.get(CONFIG_ENV)
    os.environ[CONFIG_ENV] = str(config_dir)
    try:
        from automedia.core.config_loader import load_config

        config = load_config()
    except Exception:  # noqa: BLE001 - sandbox setup must not crash the run
        log.warning(
            "Pre-resolving the layered model config failed; seeding every LLM slot",
            exc_info=True,
        )
        return {}
    finally:
        if previous is None:
            os.environ.pop(CONFIG_ENV, None)
        else:
            os.environ[CONFIG_ENV] = previous

    llm = config.get("llm")
    if not isinstance(llm, Mapping):
        return {}
    resolved: dict[str, str] = {}
    for slot in _LLM_SEED_SLOTS:
        slot_cfg = llm.get(slot)
        if not isinstance(slot_cfg, Mapping):
            continue
        model = slot_cfg.get("model")
        if isinstance(model, str) and model.strip():
            resolved[slot] = model
    return resolved


def _seed_model_config(
    config_dir: Path,
    resolved_models: Mapping[str, str] | None = None,
) -> Path:
    """Write the minimal ``model_config.yaml`` seed if the directory lacks one.

    *resolved_models* maps each LLM task slot to the model another config layer
    already resolved; those slots are omitted entirely (no model, no provider)
    so the placeholder seed never clobbers a real model/base_url pair (#731).
    The file itself is always written — ``automedia run``'s precheck requires
    it (#466) — even when every slot was resolved.
    """
    path = config_dir / "model_config.yaml"
    if path.is_file():
        return path
    import yaml

    resolved = resolved_models or {}
    seeded_slots = {
        slot: dict(slot_seed)
        for slot, slot_seed in _MODEL_CONFIG_SEED["llm"].items()
        if slot not in resolved
    }
    payload = {"llm": seeded_slots}
    path.write_text(yaml.safe_dump(payload, allow_unicode=True), encoding="utf-8")
    return path


def _write_sandbox_allowlist(directory: Path, config_dir: Path, projects_dir: Path) -> Path:
    """Write a per-invocation ``mcp_allowlist.yaml`` scoped to the sandbox.

    Scenario steps legitimately pass ``base_dir: ${AUTOMEDIA_PROJECTS_DIR}``
    (the journeys do) and some committed recovery scenarios pin
    ``/tmp/automedia/`` paths.  With fail-closed allowlist enforcement in the
    MCP tools, a validation run must carry its own allowlist or those steps
    would flip to ``ALLOWLIST_DENIED``.  A caller who already exported
    ``AUTOMEDIA_MCP_ALLOWLIST_PATH`` keeps theirs (explicit wins, like the
    config/projects env vars).
    """
    import yaml

    # "/tmp/automedia/" is the committed recovery scenarios' pinned fixture
    # path and a factory allowlist entry (not a secret temp file).
    entries = sorted(
        {
            str(directory),
            str(config_dir),
            str(projects_dir),
            "/tmp/automedia/",  # noqa: S108  # nosec B108
            "./scenarios/",  # committed validation fixtures (partial-pass scenarios)
        }
    )
    payload = {
        "comment": (
            "Generated per-invocation validation allowlist — scoped to the sandbox; do not edit."
        ),
        "allowed_directories": entries,
    }
    path = directory / "mcp_allowlist.yaml"
    path.write_text(yaml.safe_dump(payload, allow_unicode=True), encoding="utf-8")
    return path


def _reset_mcp_allowlist_cache() -> None:
    """Drop the allowlist module's cached entries after an env change."""
    from automedia.mcp.allowlist import _reset_allowlist_cache

    _reset_allowlist_cache()


@dataclass(frozen=True)
class Sandbox:
    """The directories one validation invocation is allowed to write."""

    root: Path
    config_dir: Path
    projects_dir: Path
    env: dict[str, str]
    temporary: bool

    def describe(self) -> dict[str, object]:
        """Run-record metadata proving where the invocation was isolated."""
        return {
            "root": str(self.root),
            "config_dir": str(self.config_dir),
            "projects_dir": str(self.projects_dir),
            "temporary": self.temporary,
        }


@contextmanager
def validation_sandbox(environ: Mapping[str, str] | None = None) -> Iterator[Sandbox]:
    """Isolate user config and project state for one validation invocation.

    The sandbox is installed in ``os.environ`` for in-process tool steps and
    handed to CLI steps as an explicit mapping, so subprocesses see the same
    directories.  The previous environment is restored and the temporary root
    removed on exit.
    """
    source = os.environ if environ is None else environ
    existing_config = _normalize_caller_dir(CONFIG_ENV, source.get(CONFIG_ENV, ""))
    existing_projects = _normalize_caller_dir(PROJECTS_ENV, source.get(PROJECTS_ENV, ""))
    caller_allowlist = source.get(ALLOWLIST_ENV, "")

    if existing_config and existing_projects:
        config_dir = Path(existing_config).expanduser().resolve()
        projects_dir = Path(existing_projects).expanduser().resolve()
        extra_env: dict[str, str] = {}
        allowlist_home: Path | None = None
        if not caller_allowlist:
            allowlist_home = Path(tempfile.mkdtemp(prefix="automedia-validation-allowlist-"))
            extra_env[ALLOWLIST_ENV] = str(
                _write_sandbox_allowlist(allowlist_home, config_dir, projects_dir)
            )
        previous = {name: os.environ.get(name) for name in extra_env}
        os.environ.update(extra_env)
        _reset_mcp_allowlist_cache()
        try:
            yield Sandbox(
                root=config_dir.parent,
                config_dir=config_dir,
                projects_dir=projects_dir,
                env=extra_env,
                temporary=False,
            )
        finally:
            for name, value in previous.items():
                if value is None:
                    os.environ.pop(name, None)
                else:
                    os.environ[name] = value
            _reset_mcp_allowlist_cache()
            if allowlist_home is not None:
                shutil.rmtree(allowlist_home, ignore_errors=True)
        return

    root = Path(tempfile.mkdtemp(prefix="automedia-validation-"))
    owned_config = root / "config"
    owned_projects = root / "projects"
    owned_config.mkdir()
    owned_projects.mkdir()
    # Journey/produce scenarios call ``automedia run``, whose CLI precheck
    # requires model_config.yaml to exist (#466) — seed the owned config dir
    # so the 15 journey/produce scenarios stop failing at step 1.  The seed
    # lives inside the sandbox root and is removed with it (no residue).
    # Resolve the real layering first (#731): the seed must only fill slots
    # nothing else configured, or its placeholder model pairs with another
    # layer's base_url and upstream rejects the request.
    resolved_models = _pre_resolved_model_slots(owned_config)
    _seed_model_config(owned_config, resolved_models)

    env: dict[str, str] = {}
    if not existing_config:
        env[CONFIG_ENV] = str(owned_config)
    if not existing_projects:
        env[PROJECTS_ENV] = str(owned_projects)
    config_dir = Path(env.get(CONFIG_ENV, existing_config)).expanduser().resolve()
    projects_dir = Path(env.get(PROJECTS_ENV, existing_projects)).expanduser().resolve()
    if not caller_allowlist:
        env[ALLOWLIST_ENV] = str(_write_sandbox_allowlist(root, config_dir, projects_dir))

    previous = {name: os.environ.get(name) for name in env}
    os.environ.update(env)
    _reset_mcp_allowlist_cache()
    try:
        yield Sandbox(
            root=root,
            config_dir=config_dir,
            projects_dir=projects_dir,
            env=env,
            temporary=True,
        )
    finally:
        for name, value in previous.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value
        _reset_mcp_allowlist_cache()
        if source.get(KEEP_ENV, "").strip().lower() not in _TRUTHY:
            shutil.rmtree(root, ignore_errors=True)
