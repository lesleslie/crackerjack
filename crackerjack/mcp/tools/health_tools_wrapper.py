"""Wrapper for mcp_common ``register_health_tools`` with Crackerjack-specific args.

Kept separate from ``profiles.py`` so the latter can lazy-import this
wrapper without pulling in ``crackerjack.mcp.server_core`` (which would
create a circular import at module load).
"""

from __future__ import annotations

import time
from importlib.metadata import version as pkg_version
from typing import TYPE_CHECKING, Any, Final

from mcp_common.health import DependencyConfig, register_health_tools

if TYPE_CHECKING:
    from mcp_common.fastmcp import FastMCP


_HEALTH_DEPENDENCIES: dict[str, DependencyConfig] = {
    "session_buddy": DependencyConfig(
        host="localhost",
        port=8678,
        required=False,
        timeout_seconds=10,
    ),
    "mahavishnu": DependencyConfig(
        host="localhost",
        port=8680,
        required=False,
        timeout_seconds=10,
    ),
}


SERVICE_START_TIME: Final[float] = time.time()


def _crackerjack_version() -> str:
    try:
        return pkg_version("crackerjack")
    except Exception:
        return "0.0.0-unknown"


def register_crackerjack_health(mcp_app: FastMCP) -> None:
    """Register mcp_common health probes with Crackerjack-specific args.

    Mirrors the wiring previously hard-coded in ``create_mcp_server`` so
    every profile tier (MINIMAL/STANDARD/FULL) exposes the same health
    probes (``get_liveness``, ``get_readiness``, ``health_check_service``,
    ``health_check_all``, ``wait_for_dependency``, ``wait_for_all_dependencies``).

    Also registers :func:`get_health` — the MCP-tool
    counterpart of the ``/health`` HTTP route. Both surfaces route
    through :func:`crackerjack.mcp.health.acollect_health_envelope`
    so they agree on the same feed-state, including the
    ``tool_annotations`` feed (REQ-HC-003 in
    ``docs/plans/2026-10-09-mcp-health-check-enrichment.md``).

    ``get_health`` is a fleet-wide shared name (it returns the canonical
    HealthSnapshot envelope on akosha, mahavishnu and session-buddy
    too), so it stays bare rather than taking the component prefix.
    """
    register_health_tools(
        mcp_app,
        server_name="crackerjack",
        version=_crackerjack_version(),
        start_time=SERVICE_START_TIME,
        dependencies=_HEALTH_DEPENDENCIES,
    )

    @mcp_app.tool()
    async def get_health() -> dict[str, Any]:
        """Return the canonical HealthSnapshot envelope for Crackerjack.

        Wire-shape matches the ``/health`` HTTP route on the same
        server. Operators can call this MCP tool to get the same
        feed-state the HTTP route returns without needing a separate
        HTTP client.

        The status field is one of ``healthy`` / ``warming_up`` /
        ``degraded`` / ``failed``; ``degraded_feeds`` lists the
        per-feed names where ``healthy=False`` (per plan §1
        acceptance gate).
        """
        from prometheus_client import REGISTRY

        from crackerjack.mcp.health import (
            HEALTH_METRICS_REPO,
            acollect_health_envelope,
        )

        # Off the event loop: the feed-state read touches SQLite and must
        # not block other MCP requests on the same server. The
        # ``tool_annotations`` measurement runs against ``mcp_app`` so
        # this tool and the HTTP route report the same coverage.
        envelope = await acollect_health_envelope(
            mcp_app,
            registry=REGISTRY,
            repo=HEALTH_METRICS_REPO,
        )
        if envelope is None:
            # Pre-init warm-up window. The HTTP route translates this
            # to a 503; the MCP tool can't return a status code, so
            # it returns a degraded envelope in the body and lets
            # callers branch on ``status``.
            return {
                "status": "degraded",
                "checks": {
                    "skills_signer": {
                        "status": "degraded",
                        "healthy": False,
                        "reason_codes": ["not_initialized"],
                        "entities_count": 0,
                        "last_updated_timestamp": None,
                        "cycles_total": 0,
                        "errors_total": 0,
                    },
                },
                "reason_codes": ["not_initialized"],
                "degraded_feeds": ["skills_signer"],
            }
        return envelope


__all__ = ["register_crackerjack_health"]
