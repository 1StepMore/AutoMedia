"""Structured logging configuration using structlog.

Provides :func:`configure_structlog` for one-time setup,
:func:`get_logger` as a convenience wrapper around
``structlog.get_logger``, and :func:`bind_correlation_id` for
distributed tracing.

``structlog`` is imported lazily (on first real use) so that merely
importing this module — as the CLI does for ``--help`` — does not pay for
the full renderer stack (``structlog.dev`` pulls in ``rich.pretty`` and
friends).

When ``AUTOMEDIA_LOG_FORMAT`` is set to ``"json"``, logs are rendered
as single-line JSON (suitable for production / log aggregators).
Otherwise the human-friendly console renderer is used (suitable for
local development).
"""

from __future__ import annotations

import contextlib
import logging
import sys
import uuid
from importlib.abc import Loader, MetaPathFinder
from importlib.machinery import ModuleSpec
from types import ModuleType
from typing import TYPE_CHECKING, Any

from automedia.core.env_overlay import env_lookup

if TYPE_CHECKING:
    import structlog

_structlog: Any = None
_CONFIGURED = False


def install_lazy_configure() -> None:
    """Install a one-shot import hook that configures structlog on first import.

    Cheap (no structlog import). Safe to call from ``automedia.__init__``.
    This preserves "import automedia.cli.app does not load structlog" while
    ensuring direct ``from structlog import get_logger`` callers still get
    our configured renderer/processors before their first log line.
    """
    if _CONFIGURED:
        return
    if "structlog" in sys.modules:
        configure_structlog()
        return
    if any(isinstance(f, _StructlogImportHook) for f in sys.meta_path):
        return
    sys.meta_path.insert(0, _StructlogImportHook())


class _StructlogImportHook(MetaPathFinder):
    """Meta-path finder that configures structlog right after it loads."""

    def find_spec(
        self,
        fullname: str,
        path: object = None,
        target: object = None,
    ) -> ModuleSpec | None:
        if fullname != "structlog":
            return None
        if _CONFIGURED:
            sys.meta_path[:] = [f for f in sys.meta_path if not isinstance(f, _StructlogImportHook)]
            return None
        # Delegate to the real finders, then wrap the loader so we can
        # configure structlog immediately after it finishes loading.
        for finder in sys.meta_path:
            if finder is self:
                continue
            find_spec = getattr(finder, "find_spec", None)
            if find_spec is None:
                continue
            spec = find_spec(fullname, path, target)
            if spec is not None and spec.loader is not None:
                spec.loader = _ConfiguringLoader(spec.loader)
                # One-shot: remove ourselves.
                sys.meta_path[:] = [
                    f for f in sys.meta_path if not isinstance(f, _StructlogImportHook)
                ]
                return spec
        return None


class _ConfiguringLoader(Loader):
    """Loader wrapper that runs ``configure_structlog()`` after module exec."""

    def __init__(self, real: Loader) -> None:
        self._real = real

    def create_module(self, spec: ModuleSpec) -> ModuleType | None:
        create = getattr(self._real, "create_module", None)
        if create is not None:
            return create(spec)
        return None

    def exec_module(self, module: ModuleType) -> None:
        self._real.exec_module(module)
        global _structlog
        if _structlog is None:
            _structlog = module
        if not _CONFIGURED:
            # Never break structlog import because of our hook.
            with contextlib.suppress(Exception):
                configure_structlog()

    def __getattr__(self, name: str) -> object:
        return getattr(self._real, name)


def _get_structlog() -> Any:  # noqa: ANN401 — the lazily imported module handle
    """Import ``structlog`` on first use.

    Keeping the import out of module scope is the whole point: a CLI that
    only prints ``--help`` should never load the logging renderer stack.
    """
    global _structlog
    if _structlog is None:
        import structlog

        _structlog = structlog
    return _structlog


def configure_structlog() -> None:
    """Configure structlog with sensible defaults.

    Safe to call multiple times — the first call wins; subsequent
    calls are no-ops.

    The renderer is selected by the ``AUTOMEDIA_LOG_FORMAT``
    environment variable (or the ``.env`` overlay):

    * ``"json"`` → :class:`structlog.processors.JSONRenderer`
    * anything else (default) → :class:`structlog.dev.ConsoleRenderer`
    """
    global _CONFIGURED
    if _CONFIGURED:
        return
    _CONFIGURED = True

    structlog = _get_structlog()

    fmt = env_lookup("AUTOMEDIA_LOG_FORMAT", "console").lower()

    shared_processors: list[Any] = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.UnicodeDecoder(),
    ]

    renderer: Any
    if fmt == "json":
        renderer = structlog.processors.JSONRenderer()
    else:
        renderer = structlog.dev.ConsoleRenderer(colors=False)

    structlog.configure(
        processors=[
            *shared_processors,
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

    formatter = structlog.stdlib.ProcessorFormatter(
        processors=[
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            renderer,
        ],
        foreign_pre_chain=shared_processors,
    )

    # Attach to the root stdlib handler so structlog-wrapped loggers
    # and plain ``logging.getLogger()`` calls both produce output.
    handler = logging.StreamHandler()
    handler.setFormatter(formatter)
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(logging.INFO)


def bind_correlation_id(correlation_id: str | None = None) -> str:
    """Generate a short hex correlation ID and bind it to the structlog context.

    Uses ``uuid.uuid4().hex[:12]`` for compact, readable trace IDs.
    When *correlation_id* is provided it is used as-is (for resuming an
    existing trace across sub-pipelines or retries).

    Returns the correlation ID so callers can store or forward it.
    """
    if correlation_id is None:
        correlation_id = uuid.uuid4().hex[:12]
    _get_structlog().contextvars.bind_contextvars(correlation_id=correlation_id)
    return correlation_id


def get_correlation_id() -> str | None:
    """Return the correlation ID currently bound to the structlog context.

    Reads the same contextvar that :func:`bind_correlation_id` writes to.
    Returns ``None`` when no non-empty identifier is bound, so callers can
    distinguish "no trace in progress" from an empty string.
    """
    value = _get_structlog().contextvars.get_contextvars().get("correlation_id")
    if isinstance(value, str) and value.strip():
        return value
    return None


def get_logger(name: str | None = None) -> structlog.stdlib.BoundLogger:
    """Return a structlog logger bound to *name*.

    A thin convenience wrapper — equivalent to
    ``structlog.get_logger(name)`` but ensures the module is
    importable without a direct ``structlog`` dependency at call sites.

    This is the first real logging touch point, so it also performs the
    one-time configuration that used to happen eagerly at package import.
    """
    configure_structlog()
    return _get_structlog().get_logger(name)
