"""Adopt mcp_common HealthAggregator for Crackerjack's /health surface.

Per ``docs/plans/2026-10-09-mcp-health-check-enrichment.md`` Phase 1.2,
both the HTTP ``/health`` route and ``mcp__crackerjack__get_health()``
MCP tool must route through the canonical
``mcp_common.health.aggregator.HealthAggregator`` so the two surfaces
agree on the same feed-state (REQ-HC-003) and return 503 when any
feed is degraded (REQ-HC-002).

This module is the single source of truth for the canonical
``HealthSnapshot`` envelope and the per-adopter halflife config.
``crackerjack.mcp.server_core.create_mcp_server`` and
``crackerjack.mcp.tools.health_tools_wrapper`` both call into it;
no other code path should construct per-feed health state.
"""

from __future__ import annotations

import asyncio
import logging
import os
from typing import TYPE_CHECKING, Any, Final

from mcp_common.health.aggregator import HealthSnapshot, aggregate_feed_states
from mcp_common.health.feed import HealthFeedState, StatusValue

from crackerjack.mcp.semantic_feed import get_semantic_index_feed_state
from crackerjack.mcp.signer_feed import SignerFeedState, get_signer_feed_state

if TYPE_CHECKING:
    from prometheus_client import CollectorRegistry

logger = logging.getLogger(__name__)

# Plan §5 Phase 1.2: ``HEALTH_FEED_HALFLIFE_SECONDS=60`` per adopter
# (default in mcp-common is 300s). The 60s window keeps warm-up brief
# so a fresh server doesn't sit in 503 for a full interval.
DEFAULT_HEALTH_FEED_HALFLIFE_SECONDS: float = 60.0

#: Feed name mcp-common uses for the ToolAnnotations coverage entry.
TOOL_ANNOTATIONS_FEED: Final[str] = "tool_annotations"

#: Producer behind the ``tool_annotations`` feed, carried as its ``source``.
TOOL_ANNOTATIONS_SOURCE: Final[str] = (
    "mcp_common.health.tool_annotations.collect_tool_annotations_health"
)

#: Stable repo label for the ``mcp_common.tool.annotation_missing`` counter.
HEALTH_METRICS_REPO: Final[str] = "crackerjack"

#: Severity order for the canonical status enum, used to fold the
#: ``tool_annotations`` verdict into the envelope's overall status.
_STATUS_SEVERITY: dict[str, int] = {
    StatusValue.HEALTHY.value: 0,
    StatusValue.WARMING_UP.value: 1,
    StatusValue.DEGRADED.value: 2,
    StatusValue.FAILED.value: 3,
}


def get_health_feed_halflife_seconds() -> float:
    """Return the per-adopter health-feed halflife override.

    Reads ``HEALTH_FEED_HALFLIFE_SECONDS`` from the environment; falls
    back to :data:`DEFAULT_HEALTH_FEED_HALFLIFE_SECONDS` (60s) when
    the var is unset or unparsable.
    """
    raw = os.getenv("HEALTH_FEED_HALFLIFE_SECONDS")
    if raw is None:
        return DEFAULT_HEALTH_FEED_HALFLIFE_SECONDS
    try:
        return float(raw)
    except ValueError:
        return DEFAULT_HEALTH_FEED_HALFLIFE_SECONDS


def _signer_to_feed_state(state: SignerFeedState) -> HealthFeedState:
    """Translate the lifespan-owned :class:`SignerFeedState` into the
    canonical :class:`HealthFeedState` expected by ``mcp_common``.

    The four mandatory signals (``entities_count``,
    ``last_updated_timestamp``, ``cycles_total``, ``errors_total``)
    come straight from the signer state. ``ingester_running`` is the
    signer's real availability, not a constant: a state without a
    signer is a dead producer and must yield FAILED rather than
    WARMING_UP. The remaining fields are ``None``/``0`` because
    ``SignerFeedState`` doesn't model those transitions (its error
    counter is a lifetime count, not a windowed burn rate).
    """
    manifest_dict = state.manifest.as_dict()
    return HealthFeedState(
        entities_count=int(manifest_dict.get("key_count", 0)),
        last_updated_timestamp=state.last_updated_timestamp,
        cycles_total=state.cycles_total,
        errors_total=state.errors_total,
        last_error_at=None,
        errors_within_window=0,
        first_unhealthy_at=None,
        ingester_running=state.is_running(),
    )


def build_health_snapshot() -> HealthSnapshot | None:
    """Return the canonical :class:`HealthSnapshot` for Crackerjack.

    Returns ``None`` only during the pre-init warm-up window
    (``create_mcp_server`` has not yet called
    :func:`crackerjack.mcp.signer_feed.init_signer_feed_state`).
    Callers must translate ``None`` into a 503 (per the plan §10.3.2
    warm-up contract).
    """
    state = get_signer_feed_state()
    if state is None:
        return None

    feed_state = _signer_to_feed_state(state)
    semantic_index_feed = get_semantic_index_feed_state()
    halflife = get_health_feed_halflife_seconds()
    return aggregate_feed_states(
        {
            "skills_signer": feed_state,
            "semantic_index": semantic_index_feed,
        },
        halflife,
    )


def build_health_envelope() -> dict[str, Any] | None:
    """Return the operator-facing envelope, or ``None`` if uninitialized.

    Translates the :class:`HealthSnapshot` into a JSON-safe dict and
    appends the derived ``degraded_feeds`` key (per plan §1) listing
    feed names where ``healthy=False`` so operators can spot the
    silent-degraded case at a glance.
    """
    snap = build_health_snapshot()
    if snap is None:
        return None
    return health_snapshot_to_envelope(snap)


def health_snapshot_to_envelope(snap: HealthSnapshot) -> dict[str, Any]:
    """Convert a :class:`HealthSnapshot` into the operator-facing envelope.

    Adds a derived ``degraded_feeds`` key (per plan §1 acceptance
    gate) listing the feed names where ``healthy=False``.

    Each per-feed entry keeps the four counters the mcp-common
    aggregator produces (``entities_count``, ``last_updated_timestamp``,
    ``cycles_total``, ``errors_total``) so Crackerjack's envelope has the
    same shape as Oneiric's and Akosha's.
    """
    degraded_feeds = [
        feed_name
        for feed_name, verdict in snap["checks"].items()
        if not verdict["healthy"]
    ]
    return {
        "status": snap["status"].value,
        "checks": {
            feed_name: {
                "status": verdict["status"].value,
                "healthy": verdict["healthy"],
                "reason_codes": [code.value for code in verdict["reason_codes"]],
                "entities_count": verdict["entities_count"],
                "last_updated_timestamp": verdict["last_updated_timestamp"],
                "cycles_total": verdict["cycles_total"],
                "errors_total": verdict["errors_total"],
            }
            for feed_name, verdict in snap["checks"].items()
        },
        "reason_codes": [code.value for code in snap["reason_codes"]],
        "degraded_feeds": degraded_feeds,
    }


def status_to_http_code(snap: HealthSnapshot) -> int:
    """Map a :class:`HealthSnapshot`'s status to the HTTP code for /health.

    :data:`StatusValue.HEALTHY` and :data:`StatusValue.WARMING_UP` both
    return 200 (warm but slow = serving 200); :data:`StatusValue.DEGRADED`
    and :data:`StatusValue.FAILED` return 503. This is the canonical
    503-on-degraded contract from ``mcp-backend-wiring-discipline.md``.
    """
    return health_status_to_http_code(snap["status"].value)


def health_status_to_http_code(status: str) -> int:
    """Map a canonical status string to the HTTP code for /health.

    ``healthy`` and ``warming_up`` return 200; ``degraded`` and
    ``failed`` return 503. Works on the envelope's string status so the
    route can apply the same contract after merging the
    ``tool_annotations`` feed entry.
    """
    if status in (StatusValue.HEALTHY.value, StatusValue.WARMING_UP.value):
        return 200
    return 503


async def collect_tool_annotations_check(
    server: object,
    *,
    registry: CollectorRegistry | None = None,
    repo: str = HEALTH_METRICS_REPO,
) -> dict[str, Any]:
    """Measure the served ``tools/list`` for ToolAnnotations coverage.

    Phase 4 of the fleet memory retrieval quality plan (REQ-FLEETMEM-004):
    every served tool should carry the four ``ToolAnnotations`` hints.
    The entry reports ``annotated_count`` / ``total_count`` /
    ``missing_count`` plus the four mandatory feed fields.

    A listing failure must not break ``/health``: it records a degraded
    entry with a reason code instead of raising. When ``registry`` is
    supplied, mcp-common increments the ``mcp_common.tool.annotation_missing``
    counter on it, labelled ``repo``.
    """
    from mcp_common.health.tool_annotations import (
        collect_tool_annotations_health,
    )

    # The measurement runs against the underlying FastMCP server (not a
    # wrapper) so its ``ToolAnnotationsTransform`` has applied.
    target = getattr(server, "server", server)
    try:
        entry = await collect_tool_annotations_health(
            target,
            registry=registry,
            repo=repo,
        )
    except Exception:  # health_probe: a probe must answer, not raise
        logger.exception("tool_annotations health measurement failed")
        return {
            "feed": TOOL_ANNOTATIONS_FEED,
            "source": TOOL_ANNOTATIONS_SOURCE,
            "status": StatusValue.DEGRADED.value,
            "healthy": False,
            "ok": False,
            "reason_codes": ["tool_listing_failed"],
            "entities_count": 0,
            "last_updated_timestamp": None,
            "cycles_total": 0,
            "errors_total": 1,
            "annotated_count": 0,
            "total_count": 0,
            "missing_count": 0,
        }
    status = str(entry.get("status", ""))
    return {
        **entry,
        # warming_up (an empty, not-yet-populated listing) is operational
        # on /health, matching the other MCP-local feeds.
        "ok": bool(entry.get("healthy")) or status == StatusValue.WARMING_UP.value,
        "feed": TOOL_ANNOTATIONS_FEED,
        "source": TOOL_ANNOTATIONS_SOURCE,
    }


def merge_tool_annotations_entry(
    envelope: dict[str, Any],
    entry: dict[str, Any],
) -> dict[str, Any]:
    """Fold the ``tool_annotations`` feed entry into a /health envelope.

    The top-level status, ``reason_codes`` and ``degraded_feeds`` are
    recomputed so both the HTTP ``/health`` route and the MCP
    ``get_health`` tool return the same body for the same server.
    """
    checks = {**envelope["checks"], TOOL_ANNOTATIONS_FEED: entry}
    degraded_feeds = [
        name for name, verdict in checks.items() if not verdict.get("healthy")
    ]
    envelope_status = str(envelope["status"])
    entry_status = str(entry.get("status", StatusValue.HEALTHY.value))
    envelope_rank = _STATUS_SEVERITY.get(envelope_status, 0)
    entry_rank = _STATUS_SEVERITY.get(entry_status, 0)
    status = envelope_status
    reason_codes = list(envelope.get("reason_codes", []))
    if entry_rank > envelope_rank:
        status = entry_status
        reason_codes = list(entry.get("reason_codes", []))
    elif entry_rank == envelope_rank:
        for code in entry.get("reason_codes", []):
            if code not in reason_codes:
                reason_codes.append(code)
    return {
        **envelope,
        "status": status,
        "checks": checks,
        "reason_codes": reason_codes,
        "degraded_feeds": degraded_feeds,
    }


async def acollect_health_envelope(
    server: object,
    *,
    registry: CollectorRegistry | None = None,
    repo: str = HEALTH_METRICS_REPO,
) -> dict[str, Any] | None:
    """Build the health envelope including the ``tool_annotations`` feed.

    Shared by the HTTP ``/health`` route and the MCP ``get_health`` tool.
    SQLite feed reads run off the event loop. Returns ``None`` during the
    pre-init warm-up window, matching :func:`build_health_envelope`.
    """
    envelope = await asyncio.to_thread(build_health_envelope)
    if envelope is None:
        return None
    entry = await collect_tool_annotations_check(
        server,
        registry=registry,
        repo=repo,
    )
    return merge_tool_annotations_entry(envelope, entry)


__all__ = [
    "DEFAULT_HEALTH_FEED_HALFLIFE_SECONDS",
    "HEALTH_METRICS_REPO",
    "TOOL_ANNOTATIONS_FEED",
    "TOOL_ANNOTATIONS_SOURCE",
    "acollect_health_envelope",
    "build_health_envelope",
    "build_health_snapshot",
    "collect_tool_annotations_check",
    "get_health_feed_halflife_seconds",
    "health_snapshot_to_envelope",
    "health_status_to_http_code",
    "merge_tool_annotations_entry",
    "status_to_http_code",
]
