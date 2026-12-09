"""日志模块惰性化回归锁：CLI import 不应拖进 structlog。"""

from __future__ import annotations

import subprocess
import sys

from automedia.core.logging import get_logger


def test_cli_import_does_not_load_structlog() -> None:
    out = subprocess.run(
        [
            sys.executable,
            "-c",
            "import automedia.cli.app,sys;print('structlog' in sys.modules)",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    assert out.stdout.strip() == "False", "structlog eagerly imported at CLI import"


def test_logger_still_works() -> None:
    log = get_logger("test")
    log.info("lazy logging works")  # 不抛异常即可


def test_direct_structlog_import_gets_our_config() -> None:
    """Direct structlog users must still get our configured format."""
    code = (
        "import automedia\n"
        "from structlog import get_logger\n"
        "log = get_logger('direct')\n"
        "log.info('hello', x=1)\n"
    )
    out = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        check=True,
    )
    # Configured renderer emits logger name and structured key=value.
    # structlog stdlib handler writes to stderr by default.
    text = out.stdout + out.stderr
    assert "[direct]" in text
    assert "x=1" in text
    assert "[info" in text
