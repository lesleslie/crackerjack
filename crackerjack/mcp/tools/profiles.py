"""Tool profile registration groups for Crackerjack MCP server.

Maps ToolProfile levels to specific register_*() call lists, controlling
which tools are exposed at startup based on the CRACKERJACK_TOOL_PROFILE
environment variable.

Profile tiers:
    MINIMAL:  Health probes only (always-on via mandatory_groups).
    STANDARD: Adds core, execution, utility, and doc tools.
    FULL:     All groups including eventbridge, progress, semantic, monitoring,
              otel, pycharm, proactive.

The dispatch surface (PROFILE_REGISTRATIONS + REGISTRATION_MAP +
CRACKERJACK_MANDATORY_GROUPS) is consumed by
``mcp_common.tools.dispatch._apply_tool_profile`` when called from
``crackerjack.mcp.server_core.create_mcp_server``.

W2a migration: replaces the legacy discover_tools helper module (236
lines) with the W0 helper. Health probes are mandatory at every profile
tier so load balancers / orchestrators can always reach them. The
``crackerjack_discovery`` discovery_fn override preserves the historical
query filter behavior (case-insensitive substring on name + description).

Phase 3: ``agent_registry`` is added to CRACKERJACK_MANDATORY_GROUPS so
the ``crackerjack_list_agents`` / ``crackerjack_get_agent`` tools are
reachable at every profile tier (matching the Phase 1 wiring where
``skill_registry`` is in STANDARD_REGISTRATIONS but the agent
registry's discovery surface is required for the Phase 3 installer
even when the operator runs in MINIMAL profile).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from mcp_common.tools import ToolProfile
from mcp_common.tools.dispatch import ALL_TOOLS

# The dispatch protocol in ``mcp_common.tools.dispatch`` types the server as
# the upstream ``fastmcp.FastMCP``; the ``mcp_common.fastmcp.FastMCP`` wrapper
# is a subclass of it, so annotating against the base class keeps these
# registration callables assignable to ``RegisterFn``.
if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

    from fastmcp import FastMCP


# MCP Tool Tier Assignment (per spec MCP F1, dd9d9c05).
#
# FULL_REGISTRATIONS: all tools available when MAHAVISHNU_TOOL_PROFILE=full.
#                     Mutation tools (bump_*, release_*) belong here.
# STANDARD_REGISTRATIONS: tools available when profile=standard. Read tools
#                     typically live here; mutation tools do NOT.
# MINIMAL_REGISTRATIONS: health probes only (profile=minimal). All
#                     language-specific tool groups belong here ONLY
#                     when their tools are non-mutating diagnostics.
#
# Adding a new group: edit the appropriate set below AND ensure the
# group name appears in _build_registration_map() in server_core.py.
# Test by calling `mahavishnu mcp start` and `mahavishnu mcp status`.

MINIMAL_REGISTRATIONS: list[str | Callable[[FastMCP], Awaitable[None] | None]] = []

STANDARD_REGISTRATIONS: list[str | Callable[[FastMCP], Awaitable[None] | None]] = [
    "core_tools",
    "execution_tools",
    "utility_tools",
    "doc_tools",
    "skill_registry",
    "async_task_tools",
]

FULL_REGISTRATIONS: list[str | Callable[[FastMCP], Awaitable[None] | None]] = [
    *STANDARD_REGISTRATIONS,
    "eventbridge_tools",
    "language_tools",  # NEW (Phase 2) — Swift lifecycle + hooks + detect
    "monitoring_tools",
    "otel_tools",
    "progress_tools",
    "proactive_tools",
    "pycharm_tools",
    "semantic_tools",
]

PROFILE_REGISTRATIONS: dict[
    ToolProfile,
    list[str | Callable[[FastMCP], Awaitable[None] | None]] | type[ALL_TOOLS],
] = {
    ToolProfile.MINIMAL: MINIMAL_REGISTRATIONS,
    ToolProfile.STANDARD: STANDARD_REGISTRATIONS,
    ToolProfile.FULL: FULL_REGISTRATIONS,
}


# ---------------------------------------------------------------------------
# W0 apply_tool_profile dispatch surface.
#
# REGISTRATION_MAP routes each group key from PROFILE_REGISTRATIONS to a
# per-group registration callable (taking the FastMCP app). Lazy import keeps
# this module importable without all per-group register modules being
# resolved at module load (avoids circular imports).
# CRACKERJACK_MANDATORY_GROUPS is a set of registration_map keys whose
# registrars run AFTER per-profile dispatch at every profile (always-on).
# The W0 helper raises if a mandatory key is missing from the map.
# ---------------------------------------------------------------------------
def _build_registration_map() -> dict[str, Callable[[FastMCP], Awaitable[None] | None]]:
    """Build the {group_key: register_fn(app)} map.

    Local import keeps ``crackerjack.mcp.tools.profiles`` importable without
    forcing every per-group register module to load at import time.
    """
    from crackerjack.mcp.tools.agent_registry import register_agent_registry
    from crackerjack.mcp.tools.async_task_tools import register_async_task_tools
    from crackerjack.mcp.tools.core_tools import register_core_tools
    from crackerjack.mcp.tools.doc_tools import register_doc_tools
    from crackerjack.mcp.tools.eventbridge_tools_wrapper import (
        register_crackerjack_eventbridge,
    )
    from crackerjack.mcp.tools.execution_tools import register_execution_tools
    from crackerjack.mcp.tools.health_tools_wrapper import (
        register_crackerjack_health,
    )
    from crackerjack.mcp.tools.language_tools import register_language_tools
    from crackerjack.mcp.tools.monitoring_tools import register_monitoring_tools
    from crackerjack.mcp.tools.otel_tools import register_otel_tools
    from crackerjack.mcp.tools.proactive_tools import register_proactive_tools
    from crackerjack.mcp.tools.progress_tools import register_progress_tools
    from crackerjack.mcp.tools.pycharm_tools import register_pycharm_tools
    from crackerjack.mcp.tools.semantic_tools import register_semantic_tools
    from crackerjack.mcp.tools.skill_registry import register_skill_registry
    from crackerjack.mcp.tools.utility_tools import register_utility_tools

    return {
        "agent_registry": register_agent_registry,
        "async_task_tools": register_async_task_tools,
        "core_tools": register_core_tools,
        "doc_tools": register_doc_tools,
        "eventbridge_tools": register_crackerjack_eventbridge,
        "execution_tools": register_execution_tools,
        "health_tools": register_crackerjack_health,
        "language_tools": register_language_tools,
        "monitoring_tools": register_monitoring_tools,
        "otel_tools": register_otel_tools,
        "proactive_tools": register_proactive_tools,
        "progress_tools": register_progress_tools,
        "pycharm_tools": register_pycharm_tools,
        "semantic_tools": register_semantic_tools,
        "skill_registry": register_skill_registry,
        "utility_tools": register_utility_tools,
    }


REGISTRATION_MAP: dict[str, Callable[[FastMCP], Awaitable[None] | None]] = (
    _build_registration_map()
)


# Always-on groups: registered at every profile level in addition to the
# per-profile list. Health checks must be reachable from any profile tier
# (load balancers / orchestrators depend on them). Phase 3 also pins
# ``agent_registry`` here so the Phase 3 installer can fetch agents
# regardless of profile tier.
CRACKERJACK_MANDATORY_GROUPS: set[str] = {"health_tools", "agent_registry"}


def register_all_tool_groups(server: FastMCP) -> None:
    """Bulk register every Crackerjack tool group (called at FULL profile).

    Used as ``register_all_fn`` for the W0 helper. Iterates the values of
    REGISTRATION_MAP so adding a new group in ``_build_registration_map``
    is enough — no separate edit here.
    """
    for register_fn in REGISTRATION_MAP.values():
        register_fn(server)


__all__ = [
    "CRACKERJACK_MANDATORY_GROUPS",
    "FULL_REGISTRATIONS",
    "MINIMAL_REGISTRATIONS",
    "PROFILE_REGISTRATIONS",
    "REGISTRATION_MAP",
    "STANDARD_REGISTRATIONS",
    "register_all_tool_groups",
]
