"""CrackerjackCLI — OneiricCLIBase subclass for the crackerjack CLI entrypoint.

Adopts oneiric 0.19.0's :class:`oneiric.cli.base.OneiricCLIBase` as the
foundation for the crackerjack CLI. Adds REAL ``_doctor_checks()`` and
``_health_probe()`` implementations that call into crackerjack's existing
health surface (``crackerjack.cli.handlers.health``) — not stub returns.

This file deliberately avoids ``logging.Logger.exception(component=...)`` —
``ty`` strict type checker rejects the kwarg. We use ``extra={"component":
self.component_name}`` per project AGENTS.md guidance.
"""

from __future__ import annotations

import contextlib
import logging
import sys
import typing as t
from pathlib import Path
from typing import Any

import typer
from mcp_common.cli import MCPServerCLIFactory
from oneiric.cli.base import OneiricCLIBase

logger = logging.getLogger(__name__)


def _debug_requested() -> bool:
    """Return True when argv carries a debug flag.

    The root callback has no ``--debug`` option - only ``run`` does - so the
    flag is read from argv. Bare ``-d`` is not sniffed: it collides with other
    commands' short options (``audit orphans -d/--days``, pytest's ``-d``).
    ``run`` reconfigures from its parsed ``debug`` flag anyway.
    """
    return any(
        arg in ("--debug", "--ai-debug") or arg.startswith("--debug=")
        for arg in sys.argv[1:]
    )


class CrackerjackCLI(OneiricCLIBase):
    """OneiricCLIBase subclass for the crackerjack CLI.

    Wires in version/doctor/health global commands from :class:`OneiricCLIBase`
    and the legacy MCP server lifecycle commands (start/stop/restart/status)
    from :class:`MCPServerCLIFactory`. Doctor and health checks are real — they
    delegate to ``crackerjack.cli.handlers.health`` instead of stubbing.
    """

    def __init__(
        self,
        *,
        start_handler: t.Callable[[], None] | None = None,
        stop_handler: t.Callable[..., None] | None = None,
        health_probe_handler: t.Callable[[], Any] | None = None,
        help: str | None = "Crackerjack MCP Server CLI",
        **kwargs: Any,
    ) -> None:
        super().__init__(component_name="crackerjack", help=help, **kwargs)
        self._register_lifecycle_commands(
            start_handler=start_handler,
            stop_handler=stop_handler,
            health_probe_handler=health_probe_handler,
        )

    # ------------------------------------------------------------------
    # Lifecycle commands (start/stop/restart/status) inherited from
    # MCPServerCLIFactory. We compose rather than copy the factory so
    # upstream bug fixes flow through automatically.
    # ------------------------------------------------------------------
    def _register_lifecycle_commands(
        self,
        *,
        start_handler: t.Callable[[], None] | None,
        stop_handler: t.Callable[..., None] | None,
        health_probe_handler: t.Callable[[], Any] | None,
    ) -> None:
        factory = MCPServerCLIFactory(
            server_name="crackerjack",
            start_handler=start_handler,
            stop_handler=stop_handler,
            health_probe_handler=health_probe_handler,
        )
        lifecycle_app = factory.create_app()

        # OneiricCLIBase already provides `health` and `doctor` (call our
        # _health_probe and _doctor_checks overrides). Drop the factory's
        # `health` and `doctor` commands to avoid Typer duplicate-command
        # errors and to make the canonical subclasses win.
        for typer_info in getattr(lifecycle_app, "registered_commands", []):
            name = getattr(typer_info, "name", None)
            # Skip factory commands that OneiricCLIBase owns canonically.
            if name in {"health", "doctor"}:
                continue
            self.registered_commands.append(typer_info)

        for typer_info in getattr(lifecycle_app, "registered_groups", []):
            self.registered_groups.append(typer_info)

    # ------------------------------------------------------------------
    # OneiricCLIBase subclass hooks — REAL checks, not stubs.
    # ------------------------------------------------------------------
    def _pre_callback(self, ctx: typer.Context) -> None:
        """Configure crackerjack's logging before any command body runs.

        Importing ``crackerjack`` no longer mutates logging state, so every
        command configures it here, from the CLI entry point: ``run``,
        ``shell``, ``health``, ``mcp start`` and the rest. Logging setup can
        never break CLI startup: a failure here is suppressed, as the removed
        import-time block was.
        """
        super()._pre_callback(ctx)

        from crackerjack.services.logging import configure_cli_logging

        with contextlib.suppress(Exception):
            configure_cli_logging(_debug_requested())

    def _doctor_checks(self) -> dict[str, Any]:
        """Run doctor checks via the existing crackerjack health handlers.

        Returns a non-empty dict with one entry per category
        (adapters/managers/services). Each entry contains a ``status`` and
        ``detail`` field that the global ``doctor`` command renders.
        """
        from crackerjack.cli.handlers.health import (
            _check_adapters,
            _check_managers,
            _check_services,
        )

        pkg_path = Path.cwd()
        checks: dict[str, Any] = {}

        for label, fn in (
            ("adapters", _check_adapters),
            ("managers", _check_managers),
            ("services", _check_services),
        ):
            try:
                health = fn(pkg_path)
            except Exception as exc:
                logger.exception(
                    "doctor-category-failed",
                    extra={"component": self.component_name, "category": label},
                )
                checks[label] = {
                    "status": "unhealthy",
                    "detail": f"{type(exc).__name__}: {exc}",
                }
                continue
            checks[label] = {
                "status": str(health.overall_status.value),
                "detail": (
                    f"total={health.total} healthy={health.healthy} "
                    f"degraded={health.degraded} unhealthy={health.unhealthy}"
                ),
                "total": health.total,
                "healthy": health.healthy,
                "degraded": health.degraded,
                "unhealthy": health.unhealthy,
            }
        return checks

    def _health_probe(self) -> dict[str, Any]:
        """Probe crackerjack runtime health via the existing handler.

        Returns a real snapshot (not the UNAVAILABLE-stub from
        :class:`OneiricCLIBase`). The ``status`` field reflects whether the
        underlying handle_health_check returned a zero exit code.
        """
        from crackerjack.cli.handlers.health import handle_health_check

        pkg_path = Path.cwd()
        try:
            exit_code = handle_health_check(pkg_path=pkg_path, quiet=True)
        except Exception as exc:
            logger.exception(
                "health-probe-failed",
                extra={"component": self.component_name},
            )
            return {
                "status": "unhealthy",
                "component": self.component_name,
                "version": self.component_version,
                "error": f"{type(exc).__name__}: {exc}",
            }
        return {
            "status": "healthy" if exit_code == 0 else "degraded",
            "exit_code": exit_code,
            "component": self.component_name,
            "version": self.component_version,
        }


__all__ = ["CrackerjackCLI"]
