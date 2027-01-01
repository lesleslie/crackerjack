"""Guard: importing crackerjack must not configure logging.

Fulfils REQ-LOGSTD-004. Only an entry point configures logging
(``CrackerjackCLI._pre_callback`` and ``__main__._configure_logging``, both
through ``crackerjack.services.logging.configure_cli_logging``), so a fresh
interpreter that imports ``crackerjack`` has to leave structlog's whole
configuration untouched (compared as a repr snapshot), the ``oneiric``
stdlib logger at NOTSET with propagation on, and the root logger with no
handler added by the import. The probe also pins that the ``crackerjack``
it imported is this checkout's.

The same holds for ``crackerjack.services.logging`` itself: its module-level
``get_logger`` calls are configure-free, so importing the module must not
call ``structlog.configure``.
"""

from __future__ import annotations

import json
import logging
import subprocess
import sys
from pathlib import Path
from typing import Any

import structlog

REPO_ROOT = Path(__file__).resolve().parents[1]
_TIMEOUT_SECONDS = 120

# Runs in a fresh interpreter: the parent test process has already had
# structlog configured by other tests, so only a subprocess starts from
# structlog's defaults. ``sys.argv[1]`` names the module to import, and the
# ``*_before`` values - including the repr of structlog's whole configuration
# - are the pristine baseline the import must not move.
_PROBE = """
import importlib
import json
import logging
import structlog
import sys

config_before = repr(structlog.get_config())
wrapper_before = structlog.get_config()["wrapper_class"].__name__
handlers_before = len(logging.getLogger().handlers)

importlib.import_module(sys.argv[1])

oneiric = logging.getLogger("oneiric")
print(json.dumps({
    "structlog_config": repr(structlog.get_config()),
    "structlog_config_before": config_before,
    "wrapper_class": structlog.get_config()["wrapper_class"].__name__,
    "wrapper_class_before": wrapper_before,
    "oneiric_level": oneiric.level,
    "oneiric_propagate": oneiric.propagate,
    "root_handlers": len(logging.getLogger().handlers),
    "root_handlers_before": handlers_before,
    "crackerjack_file": sys.modules["crackerjack"].__file__,
}))
"""


def _probe(module: str) -> dict[str, Any]:
    """Import ``module`` in a fresh interpreter and report logging state."""
    result = subprocess.run(
        [sys.executable, "-c", _PROBE, module],
        check=False,
        capture_output=True,
        text=True,
        # The source tree under test: ``python -c`` puts the working
        # directory first on ``sys.path``, so the guard cannot pass against
        # an unrelated installed copy of crackerjack.
        cwd=REPO_ROOT,
        timeout=_TIMEOUT_SECONDS,
    )
    assert result.returncode == 0, (
        f"importing {module} failed in a fresh interpreter:\n{result.stderr}"
    )
    # The import may write to stdout before the probe's own line; the
    # probe's JSON is the last one.
    return json.loads(result.stdout.strip().splitlines()[-1])


def _assert_logging_unconfigured(module: str) -> None:
    state = _probe(module)

    warning_wrapper = structlog.make_filtering_bound_logger(logging.WARNING)
    assert state["structlog_config"] == state["structlog_config_before"], (
        f"importing {module} changed structlog's configuration:\n"
        f"before: {state['structlog_config_before']}\n"
        f"after: {state['structlog_config']}"
    )
    assert state["wrapper_class"] == state["wrapper_class_before"], (
        f"importing {module} replaced structlog's default wrapper class "
        f"{state['wrapper_class_before']} with {state['wrapper_class']}"
    )
    assert state["wrapper_class"] != warning_wrapper.__name__, (
        f"importing {module} configured structlog to filter at WARNING"
    )
    assert state["oneiric_level"] == logging.NOTSET, (
        f"importing {module} set the oneiric logger level to {state['oneiric_level']}"
    )
    assert state["oneiric_propagate"] is True, (
        f"importing {module} stopped the oneiric logger propagating"
    )
    assert state["root_handlers"] == state["root_handlers_before"], (
        f"importing {module} added "
        f"{state['root_handlers'] - state['root_handlers_before']} "
        f"handler(s) to the root logger"
    )

    crackerjack_file = Path(state["crackerjack_file"]).resolve()
    assert crackerjack_file.is_relative_to(REPO_ROOT), (
        f"probe imported {crackerjack_file}, not this checkout's crackerjack"
    )


def test_importing_crackerjack_leaves_logging_unconfigured() -> None:
    """``import crackerjack`` configures neither structlog nor stdlib logging."""
    _assert_logging_unconfigured("crackerjack")


def test_importing_services_logging_leaves_logging_unconfigured() -> None:
    """Importing the logging module must not call ``structlog.configure``."""
    _assert_logging_unconfigured("crackerjack.services.logging")
