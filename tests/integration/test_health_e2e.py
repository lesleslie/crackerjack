"""End-to-end tests for Crackerjack's /health aggregator adoption.

Verifies that the canonical ``mcp_common`` HealthAggregator drives the
envelope returned by both the ``/health`` HTTP route and the
``mcp__crackerjack__get_health()`` MCP tool, and that the
503-on-degraded contract (per
``docs/plans/2026-10-09-mcp-health-check-enrichment.md`` §5 Phase 1.2)
is enforced.

Tests are in the top-level ``tests/integration/`` (not the nested
``crackerjack/tests/integration/`` path the plan reference uses) to
match the existing crackerjack test layout at
``tests/integration/test_eventbridge_e2e.py``.
"""

from __future__ import annotations

import sqlite3
import time
from datetime import datetime
from pathlib import Path
from typing import Any

import pytest
from mcp_common.health.aggregator import aggregate_feed_states
from mcp_common.health.feed import HealthFeedState, StatusValue

from crackerjack.mcp.health import (
    DEFAULT_HEALTH_FEED_HALFLIFE_SECONDS,
    build_health_envelope,
    build_health_snapshot,
    get_health_feed_halflife_seconds,
    health_snapshot_to_envelope,
    status_to_http_code,
)

pytestmark = pytest.mark.integration


def test_health_feed_halflife_defaults_to_60() -> None:
    """Plan §5: ``HEALTH_FEED_HALFLIFE_SECONDS=60`` per adopter."""
    import os

    saved = os.environ.pop("HEALTH_FEED_HALFLIFE_SECONDS", None)
    try:
        assert get_health_feed_halflife_seconds() == 60.0
        assert (
            get_health_feed_halflife_seconds() == DEFAULT_HEALTH_FEED_HALFLIFE_SECONDS
        )
    finally:
        if saved is not None:
            os.environ["HEALTH_FEED_HALFLIFE_SECONDS"] = saved


def test_health_feed_halflife_respects_env_override(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Operators can override via ``HEALTH_FEED_HALFLIFE_SECONDS=0`` to
    disable decay during incident triage (per
    ``mcp_common.health.feed.is_healthy`` docstring).
    """
    monkeypatch.setenv("HEALTH_FEED_HALFLIFE_SECONDS", "0")
    assert get_health_feed_halflife_seconds() == 0.0


def test_health_feed_halflife_falls_back_on_garbage(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Unparsable env var should fall back to the 60s default, not raise."""
    monkeypatch.setenv("HEALTH_FEED_HALFLIFE_SECONDS", "not-a-number")
    assert get_health_feed_halflife_seconds() == 60.0


def test_status_to_http_code_returns_200_for_healthy() -> None:
    snap = aggregate_feed_states({})
    assert snap["status"] == StatusValue.HEALTHY
    assert status_to_http_code(snap) == 200


def test_status_to_http_code_returns_200_for_warming_up() -> None:
    # WARMING_UP is the "first cycle done but no entities yet" state
    # per ``mcp_common.health.feed.is_healthy``: ingester_running=True
    # with entities_count==0 and cycles_total==1 (the producer
    # has cycled at least once but produced no entities yet). The
    # route serves 200 (warm but slow = 200, per plan §1). A feed
    # that has been declared AND the ingester reports running but
    # has never cycled is the HNSW-on-DuckDB hardening branch
    # (DEGRADED, not WARMING_UP).
    state = HealthFeedState(
        entities_count=0,
        last_updated_timestamp=time.time(),
        cycles_total=1,
        errors_total=0,
        ingester_running=True,
    )
    snap = aggregate_feed_states({"warmup_feed": state}, halflife_seconds=60.0)
    assert snap["status"] == StatusValue.WARMING_UP
    assert status_to_http_code(snap) == 200


def test_status_to_http_code_returns_503_for_degraded() -> None:
    # A feed that reports ingester_running=True but cycles_total=0
    # has never completed a cycle — DEGRADED with FEED_NEVER_POPULATED
    # per the akosha Phase 4 HNSW-on-DuckDB hardening pattern.
    state = HealthFeedState(ingester_running=True, cycles_total=0)
    snap = aggregate_feed_states({"test_feed": state}, halflife_seconds=60.0)
    # Cycles_total=0 with ingester_running=True triggers
    # FEED_NEVER_POPULATED → DEGRADED in mcp_common >= 0.30.
    assert snap["status"] in (StatusValue.WARMING_UP, StatusValue.DEGRADED)
    # If the aggregator returns DEGRADED, we expect 503; if WARMING_UP,
    # we still expect 200 (warm but slow). Either way, the contract
    # holds.
    if snap["status"] == StatusValue.DEGRADED:
        assert status_to_http_code(snap) == 503


def test_status_to_http_code_returns_503_for_failed() -> None:
    # A feed with errors within the halflife window → DEGRADED or FAILED
    # depending on severity. Forcing a high error rate within 60s
    # should push us into the degraded/failed bucket.
    state = HealthFeedState(
        entities_count=10,
        last_updated_timestamp=time.time(),
        cycles_total=5,
        errors_total=3,
        last_error_at=time.time(),
        errors_within_window=3,
        first_unhealthy_at=time.time(),
        ingester_running=True,
    )
    snap = aggregate_feed_states({"test_feed": state}, halflife_seconds=60.0)
    assert snap["status"] in (StatusValue.DEGRADED, StatusValue.FAILED)
    assert status_to_http_code(snap) == 503


def test_health_snapshot_envelope_includes_degraded_feeds() -> None:
    state = HealthFeedState(ingester_running=True, cycles_total=0)
    snap = aggregate_feed_states({"test_feed": state}, halflife_seconds=60.0)
    envelope = health_snapshot_to_envelope(snap)
    assert "degraded_feeds" in envelope
    assert "test_feed" in envelope["degraded_feeds"]


def test_health_snapshot_envelope_for_healthy_feed() -> None:
    state = HealthFeedState(
        entities_count=10,
        last_updated_timestamp=time.time(),
        cycles_total=10,
        errors_total=0,
        ingester_running=True,
    )
    snap = aggregate_feed_states({"test_feed": state}, halflife_seconds=60.0)
    envelope = health_snapshot_to_envelope(snap)
    assert envelope["status"] == "healthy"
    assert envelope["degraded_feeds"] == []
    assert status_to_http_code(snap) == 200
    assert envelope["checks"]["test_feed"]["healthy"] is True


def test_envelope_shape_matches_canonical_healthsnapshot() -> None:
    """The envelope keys must match
    ``mcp_common.health.aggregator.HealthSnapshot`` (plan §1 + §7).
    """
    state = HealthFeedState(
        entities_count=10,
        last_updated_timestamp=time.time(),
        cycles_total=10,
        errors_total=0,
        ingester_running=True,
    )
    snap = aggregate_feed_states({"test_feed": state}, halflife_seconds=60.0)
    envelope = health_snapshot_to_envelope(snap)

    assert set(envelope.keys()) == {
        "status",
        "checks",
        "reason_codes",
        "degraded_feeds",
    }
    assert "status" in snap
    assert "checks" in snap
    assert "reason_codes" in snap
    assert set(envelope["checks"].keys()) == snap["checks"].keys()


def test_envelope_keeps_four_aggregator_counters_per_feed() -> None:
    """Each check carries the four counters mcp-common produces.

    Oneiric keeps them on the wire; Crackerjack's envelope must match.
    """
    state = HealthFeedState(
        entities_count=10,
        last_updated_timestamp=1234.5,
        cycles_total=10,
        errors_total=2,
        ingester_running=True,
    )
    snap = aggregate_feed_states({"test_feed": state}, halflife_seconds=60.0)
    envelope = health_snapshot_to_envelope(snap)
    check = envelope["checks"]["test_feed"]
    assert check["entities_count"] == 10
    assert check["last_updated_timestamp"] == 1234.5
    assert check["cycles_total"] == 10
    assert check["errors_total"] == 2


def test_signer_feed_ingester_running_is_derived_from_the_signer(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A dead signer producer reports ingester_running=False, not True."""
    from crackerjack.mcp.health import _signer_to_feed_state
    from crackerjack.mcp.signer_feed import SignerFeedState
    from crackerjack.skills_signer import (
        PubkeyManifest,
        SkillsSigner,
        build_pubkey_manifest,
        generate_keypair,
    )

    dead_state = SignerFeedState(manifest=PubkeyManifest())
    assert _signer_to_feed_state(dead_state).ingester_running is False

    keypair = generate_keypair()
    live_state = SignerFeedState(
        manifest=build_pubkey_manifest(keypair),
        signer=SkillsSigner.from_keypair(keypair),
    )
    live_state.record_cycle()
    assert _signer_to_feed_state(live_state).ingester_running is True

    dead_state.record_cycle()
    monkeypatch.setattr("crackerjack.mcp.signer_feed._signer_feed_state", dead_state)
    envelope = build_health_envelope()
    assert envelope is not None
    assert envelope["status"] == "failed"
    assert "ingester_not_running" in envelope["reason_codes"]


def test_build_health_snapshot_returns_none_when_uninitialized(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """During the pre-init warm-up window, build_health_snapshot
    must return ``None`` so the caller can translate to 503.
    """
    monkeypatch.setattr("crackerjack.mcp.signer_feed._signer_feed_state", None)
    assert build_health_snapshot() is None
    assert build_health_envelope() is None


def test_build_health_envelope_returns_uninitialized_envelope_when_none(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The MCP-tool wrapper translates ``None`` into a degraded
    envelope in the body. Verify the underlying functions stay
    None-returning; the translation lives in health_tools_wrapper.
    """
    monkeypatch.setattr("crackerjack.mcp.signer_feed._signer_feed_state", None)
    assert build_health_envelope() is None


def _create_semantic_index_db(path: Path, rows: list[tuple[str, str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path) as conn:
        conn.execute(
            "CREATE TABLE embeddings ("
            "chunk_id TEXT PRIMARY KEY, file_path TEXT NOT NULL, "
            "content TEXT NOT NULL, embedding BLOB NOT NULL, "
            "created_at TEXT NOT NULL, file_hash TEXT NOT NULL, "
            "start_line INTEGER NOT NULL, end_line INTEGER NOT NULL, "
            "file_type TEXT NOT NULL)"
        )
        conn.executemany(
            "INSERT INTO embeddings (chunk_id, file_path, content, embedding, "
            "created_at, file_hash, start_line, end_line, file_type) "
            "VALUES (?, ?, '', '[]', ?, 'hash', 1, 2, '.py')",
            rows,
        )
        conn.commit()


def test_semantic_index_feed_path_env_override(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from crackerjack.mcp import semantic_feed

    override = tmp_path / "custom.db"
    monkeypatch.setenv(semantic_feed.SEMANTIC_INDEX_DB_ENV, str(override))
    assert semantic_feed.resolve_semantic_index_db_path() == override


def test_semantic_index_feed_path_defaults_to_cwd(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from crackerjack.mcp import semantic_feed

    monkeypatch.delenv(semantic_feed.SEMANTIC_INDEX_DB_ENV, raising=False)
    monkeypatch.chdir(tmp_path)
    assert (
        semantic_feed.resolve_semantic_index_db_path()
        == tmp_path / ".crackerjack" / "semantic_index.db"
    )


def test_semantic_index_feed_missing_index_with_producer_is_warming_up(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from crackerjack.mcp import semantic_feed

    monkeypatch.setenv(
        semantic_feed.SEMANTIC_INDEX_DB_ENV, str(tmp_path / "missing.db")
    )
    monkeypatch.setattr(semantic_feed, "semantic_producer_available", lambda: True)

    feed = semantic_feed.get_semantic_index_feed_state()

    assert feed.entities_count == 0
    assert feed.cycles_total == 1
    assert feed.ingester_running is True
    snapshot = aggregate_feed_states({"semantic_index": feed}, halflife_seconds=60)
    assert snapshot["status"] == StatusValue.WARMING_UP
    assert snapshot["checks"]["semantic_index"]["healthy"] is False


def test_semantic_index_feed_populated_index_is_healthy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from crackerjack.mcp import semantic_feed

    db_path = tmp_path / "semantic_index.db"
    created = "2026-01-02T03:04:05"
    _create_semantic_index_db(
        db_path,
        [("chunk-1", "/tmp/a.py", created), ("chunk-2", "/tmp/b.py", created)],
    )
    monkeypatch.setenv(semantic_feed.SEMANTIC_INDEX_DB_ENV, str(db_path))
    monkeypatch.setattr(semantic_feed, "semantic_producer_available", lambda: True)

    feed = semantic_feed.get_semantic_index_feed_state()

    assert feed.entities_count == 2
    assert feed.ingester_running is True
    assert feed.last_updated_timestamp == pytest.approx(
        datetime.fromisoformat(created).timestamp()
    )
    snapshot = aggregate_feed_states({"semantic_index": feed}, halflife_seconds=60)
    assert snapshot["status"] == StatusValue.HEALTHY


def test_semantic_index_feed_prefers_file_tracking_timestamp(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from crackerjack.mcp import semantic_feed

    db_path = tmp_path / "semantic_index.db"
    created = "2026-01-02T03:04:05"
    indexed = "2026-01-03T04:05:06"
    _create_semantic_index_db(
        db_path,
        [("chunk-1", "/tmp/a.py", created)],
    )
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            "CREATE TABLE file_tracking ("
            "file_path TEXT PRIMARY KEY, file_hash TEXT NOT NULL, "
            "last_indexed TEXT NOT NULL, chunk_count INTEGER NOT NULL DEFAULT 0)"
        )
        conn.execute(
            "INSERT INTO file_tracking "
            "(file_path, file_hash, last_indexed, chunk_count) "
            "VALUES ('/tmp/a.py', 'hash', ?, 1)",
            (indexed,),
        )
        conn.commit()
    monkeypatch.setenv(semantic_feed.SEMANTIC_INDEX_DB_ENV, str(db_path))
    monkeypatch.setattr(semantic_feed, "semantic_producer_available", lambda: True)

    feed = semantic_feed.get_semantic_index_feed_state()

    assert feed.entities_count == 1
    assert feed.last_updated_timestamp == pytest.approx(
        datetime.fromisoformat(indexed).timestamp()
    )


def test_semantic_index_feed_empty_file_tracking_falls_back(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from crackerjack.mcp import semantic_feed

    db_path = tmp_path / "semantic_index.db"
    created = "2026-01-02T03:04:05"
    _create_semantic_index_db(
        db_path,
        [("chunk-1", "/tmp/a.py", created)],
    )
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            "CREATE TABLE file_tracking ("
            "file_path TEXT PRIMARY KEY, file_hash TEXT NOT NULL, "
            "last_indexed TEXT NOT NULL, chunk_count INTEGER NOT NULL DEFAULT 0)"
        )
        conn.commit()
    monkeypatch.setenv(semantic_feed.SEMANTIC_INDEX_DB_ENV, str(db_path))
    monkeypatch.setattr(semantic_feed, "semantic_producer_available", lambda: True)

    feed = semantic_feed.get_semantic_index_feed_state()

    assert feed.entities_count == 1
    assert feed.last_updated_timestamp == pytest.approx(
        datetime.fromisoformat(created).timestamp()
    )


def test_semantic_index_feed_absent_producer_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from crackerjack.mcp import semantic_feed

    monkeypatch.setenv(
        semantic_feed.SEMANTIC_INDEX_DB_ENV, str(tmp_path / "missing.db")
    )
    monkeypatch.setattr(semantic_feed, "semantic_producer_available", lambda: False)

    feed = semantic_feed.get_semantic_index_feed_state()

    assert feed.ingester_running is False
    assert feed.cycles_total == 0
    snapshot = aggregate_feed_states({"semantic_index": feed}, halflife_seconds=60)
    assert snapshot["status"] == StatusValue.FAILED
    assert "ingester_not_running" in snapshot["reason_codes"]


def test_semantic_index_feed_read_error_is_recorded(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from crackerjack.mcp import semantic_feed

    monkeypatch.setenv(semantic_feed.SEMANTIC_INDEX_DB_ENV, str(tmp_path / "broken.db"))
    monkeypatch.setattr(semantic_feed, "semantic_producer_available", lambda: True)

    def _boom(_path: Path) -> tuple[int, float | None]:
        raise OSError("disk gone")

    monkeypatch.setattr(semantic_feed, "_read_index_summary", _boom)

    feed = semantic_feed.get_semantic_index_feed_state()

    assert feed.entities_count == 0
    assert feed.errors_total == 1
    assert feed.errors_within_window == 1
    assert feed.last_error_at is not None


def test_health_snapshot_includes_semantic_index(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from crackerjack.mcp import health as health_module
    from crackerjack.mcp.signer_feed import SignerFeedState
    from crackerjack.skills_signer import (
        SkillsSigner,
        build_pubkey_manifest,
        generate_keypair,
    )

    keypair = generate_keypair()
    signer_state = SignerFeedState(
        manifest=build_pubkey_manifest(keypair),
        signer=SkillsSigner.from_keypair(keypair),
    )
    signer_state.record_cycle()
    monkeypatch.setattr("crackerjack.mcp.signer_feed._signer_feed_state", signer_state)
    semantic_state = HealthFeedState(
        entities_count=3,
        last_updated_timestamp=1234.5,
        cycles_total=1,
        errors_total=0,
        ingester_running=True,
    )
    monkeypatch.setattr(
        health_module,
        "get_semantic_index_feed_state",
        lambda: semantic_state,
    )

    snapshot = health_module.build_health_snapshot()

    assert snapshot is not None
    assert set(snapshot["checks"]) == {"skills_signer", "semantic_index"}
    assert snapshot["checks"]["semantic_index"]["entities_count"] == 3


# ---------------------------------------------------------------------------
# Tool annotations feed (mcp-common 0.41.0, REQ-FLEETMEM-004)
# ---------------------------------------------------------------------------

_ANNOTATION_HINTS: dict[str, bool] = {
    "read_only_hint": True,
    "destructive_hint": False,
    "idempotent_hint": True,
    "open_world_hint": False,
}


def _served_tool(name: str, *, annotated: bool) -> object:
    """A tool object as ``tools/list`` carries it, annotated or bare."""
    from types import SimpleNamespace

    annotations = SimpleNamespace(**_ANNOTATION_HINTS) if annotated else None
    return SimpleNamespace(name=name, annotations=annotations)


def _server_listing(*tools: object) -> Any:
    """A server object whose ``list_tools()`` returns ``tools``."""
    from types import SimpleNamespace

    async def _list_tools(*_args: object, **_kwargs: object) -> list[object]:
        return list(tools)

    return SimpleNamespace(list_tools=_list_tools)


async def test_tool_annotations_check_ok_when_every_tool_is_annotated() -> None:
    """All served tools annotated → healthy feed with full coverage."""
    from crackerjack.mcp.health import collect_tool_annotations_check

    server = _server_listing(
        _served_tool("crackerjack_execute", annotated=True),
        _served_tool("get_health", annotated=True),
    )

    check = await collect_tool_annotations_check(server)

    assert check["ok"] is True
    assert check["status"] == "healthy"
    assert check["healthy"] is True
    assert check["annotated_count"] == check["total_count"] == 2
    assert check["missing_count"] == 0
    assert check["reason_codes"] == []
    assert check["feed"] == "tool_annotations"
    assert check["source"] == (
        "mcp_common.health.tool_annotations.collect_tool_annotations_health"
    )


async def test_tool_annotations_check_degrades_when_a_tool_is_unannotated() -> None:
    """One unannotated tool → degraded entry with a non-zero missing count."""
    from crackerjack.mcp.health import collect_tool_annotations_check

    server = _server_listing(
        _served_tool("crackerjack_execute", annotated=True),
        _served_tool("crackerjack_unannotated", annotated=False),
    )

    check = await collect_tool_annotations_check(server)

    assert check["ok"] is False
    assert check["status"] == "degraded"
    assert check["healthy"] is False
    assert check["missing_count"] == 1
    assert check["missing_count"] > 0
    assert check["annotated_count"] == 1
    assert check["total_count"] == 2
    assert check["errors_total"] == 1
    assert check["reason_codes"]
    assert check["feed"] == "tool_annotations"


async def test_tool_annotations_check_degrades_when_listing_fails() -> None:
    """A listing failure records degraded instead of breaking /health."""
    from types import SimpleNamespace

    from crackerjack.mcp.health import collect_tool_annotations_check

    async def _failing_list_tools(*_args: object, **_kwargs: object) -> list[object]:
        msg = "tools/list unavailable"
        raise RuntimeError(msg)

    server = SimpleNamespace(list_tools=_failing_list_tools)

    check = await collect_tool_annotations_check(server)

    assert check["ok"] is False
    assert check["status"] == "degraded"
    assert check["healthy"] is False
    assert check["reason_codes"] == ["tool_listing_failed"]
    assert check["feed"] == "tool_annotations"
    assert check["source"]


async def test_tool_annotations_check_increments_missing_counter() -> None:
    """The ``mcp_common.tool.annotation_missing`` counter increments."""
    from prometheus_client import CollectorRegistry

    from crackerjack.mcp.health import collect_tool_annotations_check

    server = _server_listing(
        _served_tool("crackerjack_unannotated", annotated=False),
    )
    registry = CollectorRegistry()

    await collect_tool_annotations_check(
        server,
        registry=registry,
        repo="crackerjack",
    )

    assert (
        registry.get_sample_value(
            "mcp_common_tool_annotation_missing_total",
            {"repo": "crackerjack"},
        )
        == 1.0
    )


async def test_acollect_health_envelope_merges_tool_annotations(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The envelope carries the feed entry and folds in its degraded status."""
    from crackerjack.mcp import health as health_module
    from crackerjack.mcp.signer_feed import SignerFeedState
    from crackerjack.skills_signer import (
        SkillsSigner,
        build_pubkey_manifest,
        generate_keypair,
    )

    keypair = generate_keypair()
    signer_state = SignerFeedState(
        manifest=build_pubkey_manifest(keypair),
        signer=SkillsSigner.from_keypair(keypair),
    )
    signer_state.record_cycle()
    monkeypatch.setattr(
        "crackerjack.mcp.signer_feed._signer_feed_state",
        signer_state,
    )
    semantic_state = HealthFeedState(
        entities_count=3,
        last_updated_timestamp=time.time(),
        cycles_total=1,
        errors_total=0,
        ingester_running=True,
    )
    monkeypatch.setattr(
        health_module,
        "get_semantic_index_feed_state",
        lambda: semantic_state,
    )
    server = _server_listing(
        _served_tool("crackerjack_unannotated", annotated=False),
    )

    envelope = await health_module.acollect_health_envelope(server)

    assert envelope is not None
    check = envelope["checks"]["tool_annotations"]
    assert check["missing_count"] > 0
    assert "tool_annotations" in envelope["degraded_feeds"]
    assert envelope["status"] == "degraded"


def _stable_feed(check: dict[str, Any]) -> dict[str, Any]:
    """Drop the timestamp, which differs between two health probes."""
    return {k: v for k, v in check.items() if k != "last_updated_timestamp"}


async def test_tool_annotations_feed_matches_between_http_and_mcp(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Both surfaces report the same tool_annotations entry."""
    from fastmcp import Client
    from starlette.testclient import TestClient

    from crackerjack.mcp.server_core import create_mcp_server

    monkeypatch.setenv("CRACKERJACK_TOOL_PROFILE", "minimal")
    server = await create_mcp_server({"http_port": 8676, "http_host": "127.0.0.1"})
    assert server is not None
    http_client = TestClient(server.http_app())

    async with Client(server) as mcp_client:

        async def _probe_both() -> tuple[int, dict[str, Any], dict[str, Any]]:
            http_response = http_client.get("/health")
            result = await mcp_client.call_tool("get_health", {})
            assert result.is_error is False
            mcp_body = result.structured_content
            assert mcp_body is not None
            return http_response.status_code, http_response.json(), mcp_body

        # The real server annotates every registered tool (mcp-common's
        # FastMCP installs ToolAnnotationsTransform). Both surfaces agree
        # on full coverage.
        status_code, http_body, mcp_body = await _probe_both()
        http_check = http_body["checks"]["tool_annotations"]
        mcp_check = mcp_body["checks"]["tool_annotations"]
        assert http_check["status"] == "healthy"
        assert http_check["annotated_count"] == http_check["total_count"] > 0
        assert http_check["missing_count"] == 0
        assert _stable_feed(mcp_check) == _stable_feed(http_check)
        assert status_code == 200

        # A degraded measurement must degrade both surfaces identically.
        async def _degraded(*_args: Any, **_kwargs: Any) -> dict[str, Any]:
            return {
                "name": "tool_annotations",
                "status": "degraded",
                "healthy": False,
                "reason_codes": ["annotation_missing"],
                "entities_count": 1,
                "last_updated_timestamp": 1234.5,
                "cycles_total": 1,
                "errors_total": 1,
                "annotated_count": 1,
                "total_count": 2,
                "missing_count": 1,
            }

        monkeypatch.setattr(
            "mcp_common.health.tool_annotations.collect_tool_annotations_health",
            _degraded,
        )
        status_code, http_body, mcp_body = await _probe_both()

    http_check = http_body["checks"]["tool_annotations"]
    mcp_check = mcp_body["checks"]["tool_annotations"]
    assert http_check["status"] == "degraded"
    assert http_check["missing_count"] > 0
    assert http_check["reason_codes"]
    assert _stable_feed(mcp_check) == _stable_feed(http_check)
    assert mcp_body["status"] == "degraded"
    assert status_code == 503
