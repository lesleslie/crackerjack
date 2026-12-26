"""Health feed for Crackerjack's semantic index.

The semantic index is populated on demand through the CLI and MCP
indexing tools; there is no background ingester. This feed reports the
indexed chunk count and whether an embedding producer is available, so
``/health`` no longer stays ``healthy`` while the index is empty or the
vector path has no real embedding leg.
"""

from __future__ import annotations

import logging
import sqlite3
import time
from datetime import datetime
from pathlib import Path

from mcp_common.health.feed import HealthFeedState

from crackerjack.models.semantic_models import SemanticConfig
from crackerjack.services.ai.embeddings import EmbeddingService
from crackerjack.services.vector_store import (
    SEMANTIC_INDEX_DB_ENV,
    resolve_semantic_index_db_path,
)

logger = logging.getLogger(__name__)


def semantic_producer_available() -> bool:
    """True when an embedding leg can produce real index vectors."""
    return EmbeddingService(SemanticConfig()).is_model_available()


def _read_index_summary(db_path: Path) -> tuple[int, float | None]:
    """Return ``(chunk_count, last_updated_timestamp)`` from the index."""
    if not db_path.is_file():
        return 0, None
    conn = sqlite3.connect(db_path)
    try:
        conn.row_factory = sqlite3.Row
        row = conn.execute(
            "SELECT COUNT(*) AS total_chunks, MAX(created_at) AS last_updated "
            "FROM embeddings",
        ).fetchone()
    finally:
        conn.close()
    if row is None:
        return 0, None
    total = int(row["total_chunks"] or 0)
    last_raw = row["last_updated"]
    if not last_raw:
        return total, None
    try:
        return total, datetime.fromisoformat(last_raw).timestamp()
    except ValueError:
        return total, None


def get_semantic_index_feed_state() -> HealthFeedState:
    """Build the semantic-index feed state for ``mcp_common``.

    ``entities_count`` is the indexed chunk count; ``ingester_running``
    reports whether an embedding producer exists for the on-demand
    indexer.
    """
    db_path = resolve_semantic_index_db_path()
    producer = semantic_producer_available()
    try:
        chunks, last_updated = _read_index_summary(db_path)
    except Exception as exc:
        logger.exception("Failed to read semantic index feed: %s", exc)
        return HealthFeedState(
            entities_count=0,
            last_updated_timestamp=time.time(),
            cycles_total=1,
            errors_total=1,
            last_error_at=time.time(),
            errors_within_window=1,
            ingester_running=producer,
        )
    return HealthFeedState(
        entities_count=chunks,
        last_updated_timestamp=last_updated,
        cycles_total=1 if producer else 0,
        errors_total=0,
        ingester_running=producer,
    )


__all__ = [
    "SEMANTIC_INDEX_DB_ENV",
    "get_semantic_index_feed_state",
    "resolve_semantic_index_db_path",
    "semantic_producer_available",
]
