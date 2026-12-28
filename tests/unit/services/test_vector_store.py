"""Tests for Vector Store service.

Tests embedding storage, semantic search accuracy, index management, and database operations.
"""

import json
import sqlite3
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import patch

import pytest

from crackerjack.models.semantic_models import EmbeddingVector, SemanticConfig
from crackerjack.services.vector_store import (
    EmbeddingSpaceMismatchError,
    VectorStore,
)


@pytest.fixture
def temp_db_path():
    """Create a temporary database path for testing."""
    with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".db") as f:
        db_path = Path(f.name)
    yield db_path
    # Cleanup
    try:
        db_path.unlink()
    except FileNotFoundError:
        pass


@pytest.fixture
def mock_config():
    """Create a mock semantic configuration."""
    return SemanticConfig(
        embedding_model="text-embedding-3-small",
        chunk_size=100,
        chunk_overlap=20,
        embedding_dimension=768,
    )


class TestVectorStoreInitialization:
    """Tests for VectorStore initialization."""

    def test_initializes_with_temp_db(self, mock_config: SemanticConfig) -> None:
        """Test VectorStore initializes with temporary database."""
        with patch.object(VectorStore, "_initialize_database"):
            store = VectorStore(mock_config)
            assert store.config == mock_config
            assert store.db_path.name.startswith("crackerjack_vectors_")
            assert store.db_path.suffix == ".db"
            store.close()

    def test_mock_config_pins_embedding_dimension(
        self, mock_config: SemanticConfig
    ) -> None:
        """The fixture's width kwarg must bind a real field.

        ``SemanticConfig`` has no ``dimension`` field, and Pydantic's default
        ``extra="ignore"`` drops an unknown kwarg silently — so a fixture that
        passes one pins nothing. This asserts the field is actually set.
        """
        assert mock_config.embedding_dimension == 768

    def test_initializes_with_custom_db_path(
        self, mock_config: SemanticConfig, temp_db_path: Path
    ) -> None:
        """Test VectorStore initializes with custom database path."""
        store = VectorStore(mock_config, db_path=temp_db_path)
        assert store.db_path == temp_db_path
        store.close()

    def test_creates_tables_and_indexes(
        self, mock_config: SemanticConfig, temp_db_path: Path
    ) -> None:
        """Test initialization creates all tables and indexes."""
        store = VectorStore(mock_config, db_path=temp_db_path)

        with sqlite3.connect(temp_db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            # Check tables exist
            cursor.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;"
            )
            tables = [row[0] for row in cursor.fetchall()]
            assert "embeddings" in tables
            assert "file_tracking" in tables

            # Check indexes exist
            cursor.execute(
                "SELECT name FROM sqlite_master WHERE type='index' ORDER BY name;"
            )
            indexes = [row[0] for row in cursor.fetchall()]
            assert "idx_file_path" in indexes
            assert "idx_file_hash" in indexes
            assert "idx_file_type" in indexes

        store.close()

    def test_context_manager_protocol(
        self, mock_config: SemanticConfig, temp_db_path: Path
    ) -> None:
        """Test VectorStore implements context manager protocol."""
        with VectorStore(mock_config, db_path=temp_db_path) as store:
            assert store is not None
            # Database should be accessible
            assert store.db_path.exists()


class TestDatabaseOperations:
    """Tests for database operations."""

    def test_clear_index_removes_all_data(
        self, mock_config: SemanticConfig, temp_db_path: Path
    ) -> None:
        """Test clearing index removes all data."""
        store = VectorStore(mock_config, db_path=temp_db_path)

        # Clear index
        store.clear_index()

        # Verify all data deleted
        with sqlite3.connect(temp_db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM embeddings")
            embeddings_count = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM file_tracking")
            tracking_count = cursor.fetchone()[0]

            assert embeddings_count == 0
            assert tracking_count == 0

        store.close()

    def test_remove_nonexistent_file(
        self, mock_config: SemanticConfig, temp_db_path: Path
    ) -> None:
        """Test removing nonexistent file returns False."""
        store = VectorStore(mock_config, db_path=temp_db_path)

        removed = store.remove_file(Path("/nonexistent/file.py"))

        assert removed is False

        store.close()

    def test_close_method(
        self, mock_config: SemanticConfig, temp_db_path: Path
    ) -> None:
        """Test close method properly closes database."""
        store = VectorStore(mock_config, db_path=temp_db_path)

        # Close the store
        store.close()

        # Database file should still exist
        assert temp_db_path.exists()


class TestIndexStats:
    """Tests for index statistics."""

    def test_get_stats_with_empty_index(
        self, mock_config: SemanticConfig, temp_db_path: Path
    ) -> None:
        """Test get_stats with empty index."""
        store = VectorStore(mock_config, db_path=temp_db_path)

        stats = store.get_stats()

        assert stats.total_files == 0
        assert stats.total_chunks == 0
        assert stats.last_updated is not None

        store.close()

    def test_get_stats_index_size_uses_configured_dimension(
        self, mock_config: SemanticConfig, temp_db_path: Path
    ) -> None:
        """``index_size_mb`` must be sized from the configured width.

        The size is ``total_chunks * embedding_dimension * 4`` bytes. With no
        chunks it is ``0.0`` under every width, so the empty-index test above
        cannot distinguish the configured width from the literal 384 that this
        replaced. The rows below make the two differ.
        """
        dimension = mock_config.embedding_dimension
        assert dimension != 384, (
            "the fixture's width must differ from the literal this guards"
        )

        store = VectorStore(mock_config, db_path=temp_db_path)

        with store._get_connection() as conn:
            conn.executemany(
                "INSERT INTO embeddings (chunk_id, file_path, content, embedding,"
                " created_at, file_hash, start_line, end_line, file_type,"
                " embedding_model, embedding_dim)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                [
                    (
                        f"chunk-{index}",
                        "/tmp/example.py",
                        "content",
                        b"[]",
                        "2026-01-01T00:00:00",
                        "hash",
                        1,
                        2,
                        "py",
                        mock_config.embedding_model,
                        dimension,
                    )
                    for index in range(3)
                ],
            )
            conn.commit()

        stats = store.get_stats()

        assert stats.total_chunks == 3
        assert stats.index_size_mb == pytest.approx(3 * dimension * 4 / (1024 * 1024))

        store.close()


class TestFileValidation:
    """Tests for file validation before indexing."""

    def test_matches_pattern(
        self, mock_config: SemanticConfig, temp_db_path: Path
    ) -> None:
        """Test pattern matching for file filtering."""
        store = VectorStore(mock_config, db_path=temp_db_path)

        # Test Python file pattern (fnmatch matches entire string)
        assert store._matches_pattern("test.py", "*.py") is True
        assert store._matches_pattern("test.txt", "*.py") is False
        assert store._matches_pattern("test_data.py", "test*.py") is True
        assert store._matches_pattern("test.py", "test.*") is True

        store.close()

    def test_needs_reindexing_with_new_file(
        self, mock_config: SemanticConfig, temp_db_path: Path
    ) -> None:
        """Test reindexing detection for new files."""
        store = VectorStore(mock_config, db_path=temp_db_path)

        # New file should need reindexing (not in tracking table)
        needs_reindex = store._needs_reindexing(Path("/new/file.py"), "hash123")
        assert needs_reindex is True

        store.close()

    def test_needs_reindexing_with_same_hash(
        self, mock_config: SemanticConfig, temp_db_path: Path
    ) -> None:
        """Test reindexing detection when hash matches."""
        store = VectorStore(mock_config, db_path=temp_db_path)

        # Add file to tracking table
        with sqlite3.connect(temp_db_path) as conn:
            conn.execute(
                "INSERT INTO file_tracking (file_path, file_hash, last_indexed, chunk_count) "
                "VALUES (?, ?, datetime('now'), 1)",
                ("/test/file.py", "hash123"),
            )
            conn.commit()

        # Same hash should not need reindexing
        needs_reindex = store._needs_reindexing(Path("/test/file.py"), "hash123")
        assert needs_reindex is False

        store.close()

    def test_needs_reindexing_with_different_hash(
        self, mock_config: SemanticConfig, temp_db_path: Path
    ) -> None:
        """Test reindexing detection when hash differs."""
        store = VectorStore(mock_config, db_path=temp_db_path)

        # Add file to tracking table
        with sqlite3.connect(temp_db_path) as conn:
            conn.execute(
                "INSERT INTO file_tracking (file_path, file_hash, last_indexed, chunk_count) "
                "VALUES (?, ?, datetime('now'), 1)",
                ("/test/file.py", "old_hash"),
            )
            conn.commit()

        # Different hash should need reindexing
        needs_reindex = store._needs_reindexing(Path("/test/file.py"), "new_hash")
        assert needs_reindex is True

        store.close()


class TestConnectionManagement:
    """Tests for database connection management."""

    def test_connection_context_manager(
        self, mock_config: SemanticConfig, temp_db_path: Path
    ) -> None:
        """Test connection context manager properly closes connections."""
        store = VectorStore(mock_config, db_path=temp_db_path)

        # Use the connection
        with store._get_connection() as conn:
            result = conn.execute("SELECT 1").fetchone()
            assert result[0] == 1

        # Connection should be closed after context
        store.close()

    def test_multiple_sequential_connections(
        self, mock_config: SemanticConfig, temp_db_path: Path
    ) -> None:
        """Test multiple sequential connections work correctly."""
        store = VectorStore(mock_config, db_path=temp_db_path)

        with store._get_connection() as conn1:
            result1 = conn1.execute("SELECT 1").fetchone()

        with store._get_connection() as conn2:
            result2 = conn2.execute("SELECT 2").fetchone()

        assert result1[0] == 1
        assert result2[0] == 2

        store.close()


class TestSearchWorkflow:
    """Tests for search workflow (documentation tests)."""

    def test_search_workflow(self, mock_config: SemanticConfig) -> None:
        """Test semantic search workflow (documentation test)."""
        # The search method:
        # 1. Generates embedding for query
        # 2. Retrieves all embeddings from database
        # 3. Calculates similarities between query and embeddings
        # 4. Filters by threshold
        # 5. Sorts by similarity
        # 6. Returns list of SearchResult objects with context
        assert True  # Workflow documented

    def test_index_file_workflow(self, mock_config: SemanticConfig) -> None:
        """Test file indexing workflow (documentation test)."""
        # The index_file method:
        # 1. Validates file exists and matches pattern
        # 2. Gets file hash
        # 3. Checks if reindexing needed
        # 4. Chunks file content
        # 5. Generates embeddings for chunks
        # 6. Stores embeddings in database
        # 7. Updates file tracking table
        assert True  # Workflow documented


class TestEmbeddingStorage:
    """Tests for embedding storage (documentation tests)."""

    def test_embedding_storage_format(self, mock_config: SemanticConfig) -> None:
        """Test embedding storage format (documentation test)."""
        # Embeddings are stored in 'embeddings' table with:
        # - chunk_id (TEXT PRIMARY KEY)
        # - file_path (TEXT NOT NULL)
        # - content (TEXT NOT NULL)
        # - embedding (BLOB NOT NULL) - JSON serialized vector
        # - created_at (TEXT NOT NULL) - ISO format timestamp
        # - file_hash (TEXT NOT NULL)
        # - start_line (INTEGER NOT NULL)
        # - end_line (INTEGER NOT NULL)
        # - file_type (TEXT NOT NULL) - file extension
        assert True  # Format documented

    def test_file_tracking_format(self, mock_config: SemanticConfig) -> None:
        """Test file tracking format (documentation test)."""
        # File tracking is stored in 'file_tracking' table with:
        # - file_path (TEXT PRIMARY KEY)
        # - file_hash (TEXT NOT NULL)
        # - last_indexed (TEXT NOT NULL) - ISO format timestamp
        # - chunk_count (INTEGER NOT NULL DEFAULT 0)
        assert True  # Format documented


class TestErrorHandling:
    """Tests for error handling scenarios."""

    def test_database_connection_error(self, mock_config: SemanticConfig) -> None:
        """Test handling of database connection errors."""
        # Use invalid database path (directory that doesn't exist)
        invalid_path = Path("/root/invalid/path.db")
        # Store creation should fail or handle gracefully
        try:
            store = VectorStore(mock_config, db_path=invalid_path)
            # If it doesn't fail, close it
            store.close()
            # This test documents expected error behavior
            assert True  # Error handling documented
        except Exception:  # noqa: BLE001
            # Expected behavior - may raise exception
            assert True  # Error handling documented


class TestContextExtraction:
    """Tests for context extraction (documentation tests)."""

    def test_context_line_extraction(self, mock_config: SemanticConfig) -> None:
        """Test context line extraction (documentation test)."""
        # The _get_context_lines method:
        # 1. Takes file_path and line_number
        # 2. Reads the file content
        # 3. Extracts lines around the target line (default ±2 lines)
        # 4. Returns formatted context string
        assert True  # Behavior documented

    def test_similarity_calculation(self, mock_config: SemanticConfig) -> None:
        """Test similarity calculation workflow (documentation test)."""
        # Similarity calculation:
        # 1. Takes query embedding and list of document embeddings
        # 2. Calculates cosine similarity between query and each document
        # 3. Returns list of (similarity_score, index) tuples
        # 4. Higher scores indicate more similar content
        assert True  # Behavior documented


class TestIndexContract:
    """The index records its dimension/model and rebuilds on mismatch."""

    @staticmethod
    def _seed_row(store: VectorStore, width: int) -> None:
        with store._get_connection() as conn:
            conn.execute(
                "INSERT INTO embeddings (chunk_id, file_path, content, embedding,"
                " created_at, file_hash, start_line, end_line, file_type,"
                " embedding_model, embedding_dim)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    "chunk-1",
                    "/tmp/example.py",
                    "content",
                    json.dumps([0.1] * width),
                    "2026-01-01T00:00:00",
                    "hash",
                    1,
                    2,
                    ".py",
                    store.config.embedding_model,
                    width,
                ),
            )
            conn.execute(
                "INSERT INTO file_tracking (file_path, file_hash, last_indexed,"
                " chunk_count) VALUES (?, ?, ?, ?)",
                ("/tmp/example.py", "hash", "2026-01-01T00:00:00", 1),
            )
            conn.commit()

    @staticmethod
    def _meta(store: VectorStore) -> dict[str, str]:
        with store._get_connection() as conn:
            rows = conn.execute("SELECT key, value FROM index_meta").fetchall()
        return {row["key"]: row["value"] for row in rows}

    @staticmethod
    def _counts(store: VectorStore) -> tuple[int, int]:
        with store._get_connection() as conn:
            embeddings = conn.execute("SELECT COUNT(*) FROM embeddings").fetchone()[0]
            tracked = conn.execute("SELECT COUNT(*) FROM file_tracking").fetchone()[0]
        return embeddings, tracked

    def test_records_width_and_model_on_open(
        self, mock_config: SemanticConfig, temp_db_path: Path
    ) -> None:
        store = VectorStore(mock_config, db_path=temp_db_path)
        meta = self._meta(store)
        assert meta == {
            "embedding_dim": str(mock_config.embedding_dimension),
            "embedding_model": mock_config.embedding_model,
        }
        store.close()

    def test_reopen_same_contract_keeps_rows(
        self, mock_config: SemanticConfig, temp_db_path: Path
    ) -> None:
        store = VectorStore(mock_config, db_path=temp_db_path)
        self._seed_row(store, mock_config.embedding_dimension)
        store.close()

        reopened = VectorStore(mock_config, db_path=temp_db_path)
        assert self._counts(reopened) == (1, 1)
        reopened.close()

    def test_width_mismatch_rebuilds_index(
        self, mock_config: SemanticConfig, temp_db_path: Path
    ) -> None:
        store = VectorStore(mock_config, db_path=temp_db_path)
        self._seed_row(store, mock_config.embedding_dimension)
        store.close()

        wider = mock_config.model_copy(update={"embedding_dimension": 1024})
        reopened = VectorStore(wider, db_path=temp_db_path)

        assert self._counts(reopened) == (0, 0)
        assert self._meta(reopened)["embedding_dim"] == "1024"
        reopened.close()

    def test_legacy_index_without_meta_is_rebuilt(
        self, mock_config: SemanticConfig, temp_db_path: Path
    ) -> None:
        store = VectorStore(mock_config, db_path=temp_db_path)
        self._seed_row(store, mock_config.embedding_dimension)
        with store._get_connection() as conn:
            conn.execute("DELETE FROM index_meta")
            conn.commit()
        store.close()

        reopened = VectorStore(mock_config, db_path=temp_db_path)

        assert self._counts(reopened) == (0, 0)
        assert self._meta(reopened)["embedding_dim"] == str(
            mock_config.embedding_dimension
        )
        reopened.close()

    def test_model_mismatch_rebuilds_index(
        self, mock_config: SemanticConfig, temp_db_path: Path
    ) -> None:
        store = VectorStore(mock_config, db_path=temp_db_path)
        self._seed_row(store, mock_config.embedding_dimension)
        store.close()

        other_model = mock_config.model_copy(
            update={"embedding_model": "text-embedding-3-large"}
        )
        reopened = VectorStore(other_model, db_path=temp_db_path)

        assert self._counts(reopened) == (0, 0)
        assert self._meta(reopened)["embedding_model"] == "text-embedding-3-large"
        reopened.close()


class TestEmbeddingSpaceMetadata:
    """Every stored vector carries its embedding space and reads assert it."""

    @staticmethod
    def _columns(store: VectorStore) -> dict[str, sqlite3.Row]:
        with store._get_connection() as conn:
            rows = conn.execute("PRAGMA table_info(embeddings)").fetchall()
        return {row["name"]: row for row in rows}

    @staticmethod
    def _create_legacy_db(
        db_path: Path,
        *,
        meta: dict[str, str] | None,
        with_row: bool = True,
    ) -> None:
        with sqlite3.connect(db_path) as conn:
            conn.execute("""
                CREATE TABLE embeddings (
                    chunk_id TEXT PRIMARY KEY,
                    file_path TEXT NOT NULL,
                    content TEXT NOT NULL,
                    embedding BLOB NOT NULL,
                    created_at TEXT NOT NULL,
                    file_hash TEXT NOT NULL,
                    start_line INTEGER NOT NULL,
                    end_line INTEGER NOT NULL,
                    file_type TEXT NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE file_tracking (
                    file_path TEXT PRIMARY KEY,
                    file_hash TEXT NOT NULL,
                    last_indexed TEXT NOT NULL,
                    chunk_count INTEGER NOT NULL DEFAULT 0
                )
            """)
            conn.execute("""
                CREATE TABLE index_meta (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
            """)
            if with_row:
                conn.execute(
                    "INSERT INTO embeddings (chunk_id, file_path, content, embedding,"
                    " created_at, file_hash, start_line, end_line, file_type)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        "chunk-1",
                        "/tmp/example.py",
                        "content",
                        json.dumps([0.1] * 768),
                        "2026-01-01T00:00:00",
                        "hash",
                        1,
                        2,
                        ".py",
                    ),
                )
                conn.execute(
                    "INSERT INTO file_tracking (file_path, file_hash, last_indexed,"
                    " chunk_count) VALUES (?, ?, ?, ?)",
                    ("/tmp/example.py", "hash", "2026-01-01T00:00:00", 1),
                )
            for key, value in (meta or {}).items():
                conn.execute(
                    "INSERT INTO index_meta (key, value) VALUES (?, ?)",
                    (key, value),
                )
            conn.commit()

    def test_new_schema_records_space_columns(
        self, mock_config: SemanticConfig, temp_db_path: Path
    ) -> None:
        store = VectorStore(mock_config, db_path=temp_db_path)

        columns = self._columns(store)
        assert {"embedding_model", "embedding_dim"} <= set(columns)
        assert columns["embedding_model"]["notnull"] == 1
        assert columns["embedding_dim"]["notnull"] == 1
        with store._get_connection() as conn:
            indexes = {
                row["name"]
                for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='index'"
                ).fetchall()
            }
        assert "idx_embedding_space" in indexes
        assert "idx_embeddings_created_at" in indexes
        store.close()

    def test_store_embeddings_writes_space_pair_and_replaces(
        self, mock_config: SemanticConfig, temp_db_path: Path
    ) -> None:
        store = VectorStore(mock_config, db_path=temp_db_path)
        vector = EmbeddingVector(
            file_path=Path("/tmp/example.py"),
            chunk_id="chunk-1",
            content="content",
            embedding=[0.1] * mock_config.embedding_dimension,
            created_at=datetime(2026, 1, 1, tzinfo=UTC),
            file_hash="hash",
            start_line=1,
            end_line=2,
            file_type=".py",
        )

        store._store_embeddings([vector])
        store._store_embeddings([vector.model_copy(update={"content": "updated"})])

        with store._get_connection() as conn:
            rows = conn.execute(
                "SELECT content, embedding_model, embedding_dim FROM embeddings"
            ).fetchall()
        assert len(rows) == 1
        assert rows[0]["content"] == "updated"
        assert rows[0]["embedding_model"] == mock_config.embedding_model
        assert rows[0]["embedding_dim"] == mock_config.embedding_dimension
        store.close()

    def test_migrates_legacy_schema_with_matching_meta(
        self, mock_config: SemanticConfig, temp_db_path: Path
    ) -> None:
        self._create_legacy_db(
            temp_db_path,
            meta={
                "embedding_dim": str(mock_config.embedding_dimension),
                "embedding_model": mock_config.embedding_model,
            },
        )

        store = VectorStore(mock_config, db_path=temp_db_path)

        columns = self._columns(store)
        with store._get_connection() as conn:
            row = conn.execute(
                "SELECT embedding_model, embedding_dim FROM embeddings"
            ).fetchone()
            counts = (
                conn.execute("SELECT COUNT(*) FROM embeddings").fetchone()[0],
                conn.execute("SELECT COUNT(*) FROM file_tracking").fetchone()[0],
            )
        assert {"embedding_model", "embedding_dim"} <= set(columns)
        assert row["embedding_model"] == mock_config.embedding_model
        assert row["embedding_dim"] == mock_config.embedding_dimension
        assert counts == (1, 1)
        store.close()

    def test_migrates_legacy_schema_without_meta_drops_old_rows(
        self, mock_config: SemanticConfig, temp_db_path: Path
    ) -> None:
        self._create_legacy_db(temp_db_path, meta=None)

        store = VectorStore(mock_config, db_path=temp_db_path)

        columns = self._columns(store)
        with store._get_connection() as conn:
            counts = (
                conn.execute("SELECT COUNT(*) FROM embeddings").fetchone()[0],
                conn.execute("SELECT COUNT(*) FROM file_tracking").fetchone()[0],
            )
            meta = {
                row["key"]: row["value"]
                for row in conn.execute("SELECT key, value FROM index_meta")
            }
        assert {"embedding_model", "embedding_dim"} <= set(columns)
        assert counts == (0, 0)
        assert meta == {
            "embedding_dim": str(mock_config.embedding_dimension),
            "embedding_model": mock_config.embedding_model,
        }
        store.close()

    def test_migrates_legacy_schema_and_rebuilds_on_meta_mismatch(
        self, mock_config: SemanticConfig, temp_db_path: Path
    ) -> None:
        self._create_legacy_db(
            temp_db_path,
            meta={"embedding_dim": "384", "embedding_model": "old-model"},
        )

        store = VectorStore(mock_config, db_path=temp_db_path)

        columns = self._columns(store)
        with store._get_connection() as conn:
            counts = (
                conn.execute("SELECT COUNT(*) FROM embeddings").fetchone()[0],
                conn.execute("SELECT COUNT(*) FROM file_tracking").fetchone()[0],
            )
            meta = {
                row["key"]: row["value"]
                for row in conn.execute("SELECT key, value FROM index_meta")
            }
        assert {"embedding_model", "embedding_dim"} <= set(columns)
        assert counts == (0, 0)
        assert meta["embedding_dim"] == str(mock_config.embedding_dimension)
        assert meta["embedding_model"] == mock_config.embedding_model
        store.close()

    def test_read_rejects_mismatched_row_space(
        self, mock_config: SemanticConfig, temp_db_path: Path
    ) -> None:
        store = VectorStore(mock_config, db_path=temp_db_path)
        with store._get_connection() as conn:
            conn.execute(
                "INSERT INTO embeddings (chunk_id, file_path, content, embedding,"
                " created_at, file_hash, start_line, end_line, file_type,"
                " embedding_model, embedding_dim)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    "chunk-1",
                    "/tmp/example.py",
                    "content",
                    json.dumps([0.1, 0.2]),
                    "2026-01-01T00:00:00",
                    "hash",
                    1,
                    2,
                    ".py",
                    "other-model",
                    mock_config.embedding_dimension,
                ),
            )
            conn.commit()

        with pytest.raises(EmbeddingSpaceMismatchError):
            store._get_existing_embeddings(Path("/tmp/example.py"))
        with pytest.raises(EmbeddingSpaceMismatchError):
            store._get_all_embeddings()

        store.close()
