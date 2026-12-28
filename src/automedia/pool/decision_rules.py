"""Runtime loader for pool decision rules (single source of truth).

Each subjective clause lives as a YAML registry file under ``pool/rules/`` so
changing a clause parameter never requires touching Python code.  The
directory can be overridden via ``AUTOMEDIA_DECISION_RULES_DIR`` (tests /
experiments).
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml

_RULES_DIR = Path(__file__).parent / "rules"
_CACHE: dict[tuple[str, str], dict] = {}


def _rules_dir() -> Path:
    override = os.environ.get("AUTOMEDIA_DECISION_RULES_DIR")
    if override:
        return Path(override)
    return _RULES_DIR


def load_rule(rule_id: str) -> dict:
    """Load a decision rule registry entry by *rule_id*.

    Raises ``KeyError`` when the registry file does not exist.
    """
    directory = _rules_dir()
    cache_key = (str(directory), rule_id)
    cached = _CACHE.get(cache_key)
    if cached is not None:
        return cached

    path = directory / f"{rule_id}.yaml"
    if not path.is_file():
        raise KeyError(f"unknown decision rule: {rule_id} (expected {path})")

    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"decision rule {rule_id} must be a mapping")

    _CACHE[cache_key] = data
    return data


def rule_param(rule_id: str, key: str) -> Any:
    """Return ``params.<key>`` from a rule, failing fast when missing."""
    rule = load_rule(rule_id)
    params = rule.get("params")
    if not isinstance(params, dict) or key not in params:
        raise ValueError(f"decision rule {rule_id} missing params.{key}")
    return params[key]


def clear_cache() -> None:
    """Clear the in-process rule cache."""
    _CACHE.clear()
