from __future__ import annotations

import json
import logging
import os
import sqlite3
import tempfile
import typing as t
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from crackerjack.models.semantic_models import (
    EmbeddingVector,
    IndexingProgress,
    IndexStats,
    SearchQuery,
    SearchResult,
    SemanticConfig,
)
from crackerjack.services.ai.embeddings import EmbeddingService
from crackerjack.utils.path_redaction import redact_path

logger = logging.getLogger(__name__)

SEMANTIC_INDEX_DB_ENV = "CRACKERJACK_SEMANTIC_INDEX_DB"


class EmbeddingSpaceMismatchError(RuntimeError):
    """Raised when a stored vector's embedding space differs from the active one."""


def resolve_semantic_index_db_path() -> Path:
    """Return the persistent semantic index SQLite path."""
    override = os.getenv(SEMANTIC_INDEX_DB_ENV)
    if override:
        return Path(override).expanduser()
    return Path.cwd() / ".crackerjack" / "semantic_index.db"


class VectorStore:
    def __init__(
        self,
        config: SemanticConfig,
        db_path: Path | None = None,
        embedding_service: EmbeddingService | None = None,
    ) -> None:
        self.config = config
        self.embedding_service = embedding_service or EmbeddingService(config)

        self._temp_db: tempfile._TemporaryFileWrapper[bytes] | None = None
        if db_path is None:
            self._temp_db = tempfile.NamedTemporaryFile(
                suffix=".db",
                delete=False,
                prefix="crackerjack_vectors_",
            )
            self.db_path = Path(self._temp_db.name)
        else:
            self.db_path = db_path

        self._initialize_database()

    def _initialize_database(self) -> None:
        with self._get_connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS embeddings (
                    chunk_id TEXT PRIMARY KEY,
                    file_path TEXT NOT NULL,
                    content TEXT NOT NULL,
                    embedding BLOB NOT NULL,
                    created_at TEXT NOT NULL,
                    file_hash TEXT NOT NULL,
                    start_line INTEGER NOT NULL,
                    end_line INTEGER NOT NULL,
                    file_type TEXT NOT NULL,
                    embedding_model TEXT NOT NULL,
                    embedding_dim INTEGER NOT NULL
                )
            """)

            conn.execute("""
                CREATE TABLE IF NOT EXISTS file_tracking (
                    file_path TEXT PRIMARY KEY,
                    file_hash TEXT NOT NULL,
                    last_indexed TEXT NOT NULL,
                    chunk_count INTEGER NOT NULL DEFAULT 0
                )
            """)

            conn.execute("""
                CREATE TABLE IF NOT EXISTS index_meta (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
            """)

            self._migrate_embeddings_schema(conn)

            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_file_path ON embeddings(file_path)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_file_hash ON embeddings(file_hash)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_file_type ON embeddings(file_type)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_embedding_space
                ON embeddings(embedding_model, embedding_dim)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_embeddings_created_at
                ON embeddings(created_at)
            """)

            self._reconcile_index_contract(conn)
            conn.commit()

    @staticmethod
    def _read_meta(conn: sqlite3.Connection, key: str) -> str | None:
        cursor = conn.execute(
            "SELECT value FROM index_meta WHERE key = ?",
            (key,),
        )
        row = cursor.fetchone()
        return row["value"] if row is not None else None

    @staticmethod
    def _write_meta(conn: sqlite3.Connection, key: str, value: str) -> None:
        conn.execute(
            "INSERT OR REPLACE INTO index_meta (key, value) VALUES (?, ?)",
            (key, value),
        )

    def _migrate_embeddings_schema(self, conn: sqlite3.Connection) -> None:
        """Add per-row embedding space columns to an older embeddings table.

        The space is recorded as the (model, dimension) pair rather than a
        derived space_version so it matches the existing ``index_meta``
        contract and stays queryable directly.

        Legacy rows are only attributed when ``index_meta`` records both the
        model and the width; otherwise they cannot be trusted to belong to a
        space and are dropped for reindex. The table is rebuilt because
        SQLite cannot add NOT NULL columns to a populated table.
        """
        columns = {row["name"] for row in conn.execute("PRAGMA table_info(embeddings)")}
        if {"embedding_model", "embedding_dim"} <= columns:
            return

        stored_model = self._read_meta(conn, "embedding_model")
        stored_dim = self._read_meta(conn, "embedding_dim")
        legacy_count = conn.execute("SELECT COUNT(*) FROM embeddings").fetchone()[0]

        backfill_dim: int | None = None
        if stored_model and stored_dim is not None:
            try:
                parsed_dim = int(stored_dim)
            except TypeError, ValueError:
                parsed_dim = 0
            if parsed_dim > 0:
                backfill_dim = parsed_dim

        if legacy_count and backfill_dim is None:
            logger.warning(
                "Semantic index has %d legacy chunks without a recorded "
                "embedding space; dropping them for reindex",
                legacy_count,
            )
            conn.execute("DELETE FROM embeddings")
            conn.execute("DELETE FROM file_tracking")

        conn.execute("DROP TABLE IF EXISTS embeddings_migrated")
        conn.execute("""
            CREATE TABLE embeddings_migrated (
                chunk_id TEXT PRIMARY KEY,
                file_path TEXT NOT NULL,
                content TEXT NOT NULL,
                embedding BLOB NOT NULL,
                created_at TEXT NOT NULL,
                file_hash TEXT NOT NULL,
                start_line INTEGER NOT NULL,
                end_line INTEGER NOT NULL,
                file_type TEXT NOT NULL,
                embedding_model TEXT NOT NULL,
                embedding_dim INTEGER NOT NULL
            )
        """)
        if backfill_dim is not None:
            conn.execute(
                """
                INSERT INTO embeddings_migrated
                (chunk_id, file_path, content, embedding, created_at,
                 file_hash, start_line, end_line, file_type,
                 embedding_model, embedding_dim)
                SELECT chunk_id, file_path, content, embedding, created_at,
                       file_hash, start_line, end_line, file_type, ?, ?
                FROM embeddings
                """,
                (stored_model, backfill_dim),
            )
        conn.execute("DROP TABLE embeddings")
        conn.execute("ALTER TABLE embeddings_migrated RENAME TO embeddings")

        if legacy_count and backfill_dim is not None:
            logger.info(
                "Migrated %d semantic index chunks to embedding space %s/%d",
                legacy_count,
                stored_model,
                backfill_dim,
            )

    def _reconcile_index_contract(self, conn: sqlite3.Connection) -> None:
        """Record the index width/model and rebuild on mismatch.

        A legacy index carries no recorded contract; its vectors cannot
        be assumed to match the configured width, so it is rebuilt.
        """
        target_dim = str(self.config.embedding_dimension)
        target_model = self.config.embedding_model
        stored_dim = self._read_meta(conn, "embedding_dim")
        stored_model = self._read_meta(conn, "embedding_model")
        row_count = conn.execute("SELECT COUNT(*) FROM embeddings").fetchone()[0]

        mismatch = stored_dim != target_dim or stored_model != target_model
        if mismatch and (row_count or stored_dim is not None):
            logger.warning(
                "Semantic index contract mismatch (stored width=%s model=%s, "
                "configured width=%s model=%s); rebuilding %d indexed chunks",
                stored_dim,
                stored_model,
                target_dim,
                target_model,
                row_count,
            )
            conn.execute("DELETE FROM embeddings")
            conn.execute("DELETE FROM file_tracking")

        if mismatch:
            self._write_meta(conn, "embedding_dim", target_dim)
            self._write_meta(conn, "embedding_model", target_model)

    def _active_space(self) -> tuple[str, int]:
        return self.config.embedding_model, self.config.embedding_dimension

    def _validate_embedding_space(
        self,
        *,
        chunk_id: str,
        file_path: str,
        embedding_model: str | None,
        embedding_dim: int | None,
    ) -> None:
        expected_model, expected_dim = self._active_space()
        try:
            stored_dim = int(embedding_dim) if embedding_dim is not None else None
        except TypeError, ValueError:
            stored_dim = None
        if embedding_model != expected_model or stored_dim != expected_dim:
            msg = (
                f"Embedding space mismatch for chunk {chunk_id!r} "
                f"({file_path}): stored model={embedding_model!r} "
                f"dim={embedding_dim!r}, expected model={expected_model!r} "
                f"dim={expected_dim}. The semantic index must be reindexed."
            )
            raise EmbeddingSpaceMismatchError(msg)

    @contextmanager
    def _get_connection(self) -> t.Generator[sqlite3.Connection]:
        conn = None
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            yield conn
        except Exception as e:
            if conn:
                conn.rollback()
            logger.exception(f"Database error: {e}")
            raise
        finally:
            if conn:
                conn.close()

    def index_file(
        self,
        file_path: Path,
        progress_callback: t.Callable[[IndexingProgress], None] | None = None,
    ) -> list[EmbeddingVector]:
        current_hash = self._prepare_file_for_indexing(file_path)
        if current_hash is None:
            return self._get_existing_embeddings(file_path)

        logger.info(f"Indexing file: {redact_path(file_path)}")

        try:
            chunk_data = self._process_file_content(file_path, current_hash)
            if not chunk_data["chunks"]:
                logger.warning(
                    f"No chunks generated for file: {redact_path(file_path)}"
                )
                return []

            embeddings = self._create_embedding_vectors(
                file_path,
                current_hash,
                chunk_data,
                progress_callback,
            )

            self._store_embeddings(embeddings)
            self._update_file_tracking(file_path, current_hash, len(embeddings))

            logger.info(
                f"Successfully indexed {len(embeddings)} chunks from {redact_path(file_path)}",
            )
            return embeddings

        except Exception as e:
            logger.exception(f"Failed to index file {redact_path(file_path)}: {e}")
            raise

    def _prepare_file_for_indexing(self, file_path: Path) -> str | None:
        self._validate_file_for_indexing(file_path)

        current_hash = self.embedding_service.get_file_hash(file_path)
        if not self._needs_reindexing(file_path, current_hash):
            logger.debug(f"File {redact_path(file_path)} is up to date, skipping")
            return None

        return current_hash

    def _process_file_content(
        self,
        file_path: Path,
        current_hash: str,
    ) -> dict[str, t.Any]:
        content = file_path.read_text(encoding="utf-8")
        chunks = self.embedding_service.chunk_text(content)

        chunk_texts = []
        chunk_metadata = []

        for i, chunk_content in enumerate(chunks):
            chunk_id = f"{file_path.stem}_{current_hash[:8]}_{i}"
            start_line = i * (self.config.chunk_size // 50) + 1
            end_line = start_line + (len(chunk_content.split("\n")) - 1)

            chunk_texts.append(chunk_content)
            chunk_metadata.append(
                {
                    "chunk_id": chunk_id,
                    "start_line": start_line,
                    "end_line": end_line,
                },
            )

        return {
            "chunks": chunks,
            "chunk_texts": chunk_texts,
            "chunk_metadata": chunk_metadata,
        }

    def _create_embedding_vectors(
        self,
        file_path: Path,
        current_hash: str,
        chunk_data: dict[str, t.Any],
        progress_callback: t.Callable[[IndexingProgress], None] | None = None,
    ) -> list[EmbeddingVector]:
        chunk_texts = chunk_data["chunk_texts"]
        chunk_metadata = chunk_data["chunk_metadata"]

        embedding_vectors = self.embedding_service.generate_embeddings_batch(
            chunk_texts,
        )

        embeddings = []
        for i, (embedding_vector, metadata) in enumerate(
            zip(embedding_vectors, chunk_metadata, strict=False),
        ):
            if not embedding_vector:
                continue

            if progress_callback:
                progress = IndexingProgress(
                    current_file=file_path,
                    files_processed=0,
                    total_files=1,
                    chunks_created=i,
                    elapsed_time=0.0,
                )
                progress_callback(progress)

            embedding = EmbeddingVector(
                file_path=file_path,
                chunk_id=metadata["chunk_id"],
                content=chunk_texts[i],
                embedding=embedding_vector,
                created_at=datetime.now(),
                file_hash=current_hash,
                start_line=metadata["start_line"],
                end_line=metadata["end_line"],
                file_type=file_path.suffix,
            )
            embeddings.append(embedding)

        return embeddings

    def _validate_file_for_indexing(self, file_path: Path) -> None:
        if not file_path.exists():
            msg = f"File does not exist: {file_path}"
            raise OSError(msg)

        if not file_path.is_file():
            msg = f"Path is not a file: {file_path}"
            raise ValueError(msg)

        file_size_mb = file_path.stat().st_size / (1024 * 1024)
        if file_size_mb > self.config.max_file_size_mb:
            msg = f"File too large: {file_size_mb:.1f}MB > {self.config.max_file_size_mb}MB"
            raise ValueError(
                msg,
            )

        if (
            self.config.included_extensions
            and file_path.suffix not in self.config.included_extensions
        ):
            msg = f"File extension not included: {file_path.suffix}"
            raise ValueError(msg)

        file_str = str(file_path)
        for pattern in self.config.excluded_patterns:
            if self._matches_pattern(file_str, pattern):
                msg = f"File matches exclusion pattern: {pattern}"
                raise ValueError(msg)

    def _matches_pattern(self, file_path: str | Path, pattern: str) -> bool:
        import fnmatch

        return fnmatch.fnmatch(str(file_path), pattern)

    def _needs_reindexing(self, file_path: Path, current_hash: str) -> bool:
        with self._get_connection() as conn:
            cursor = conn.execute(
                "SELECT file_hash FROM file_tracking WHERE file_path = ?",
                (str(file_path),),
            )
            row = cursor.fetchone()

            if row is None:
                return True

            return row["file_hash"] != current_hash

    def _get_existing_embeddings(self, file_path: Path) -> list[EmbeddingVector]:
        embeddings = []

        with self._get_connection() as conn:
            cursor = conn.execute(
                """SELECT chunk_id, file_path, content, embedding, created_at,
                          file_hash, start_line, end_line, file_type,
                          embedding_model, embedding_dim
                   FROM embeddings WHERE file_path = ?""",
                (str(file_path),),
            )

            for row in cursor.fetchall():
                self._validate_embedding_space(
                    chunk_id=row["chunk_id"],
                    file_path=row["file_path"],
                    embedding_model=row["embedding_model"],
                    embedding_dim=row["embedding_dim"],
                )
                embedding_data = json.loads(row["embedding"])

                embedding = EmbeddingVector(
                    file_path=Path(row["file_path"]),
                    chunk_id=row["chunk_id"],
                    content=row["content"],
                    embedding=embedding_data,
                    created_at=datetime.fromisoformat(row["created_at"]),
                    file_hash=row["file_hash"],
                    start_line=row["start_line"],
                    end_line=row["end_line"],
                    file_type=row["file_type"],
                )
                embeddings.append(embedding)

        return embeddings

    def _store_embeddings(self, embeddings: list[EmbeddingVector]) -> None:
        if not embeddings:
            return

        with self._get_connection() as conn:
            file_paths = {str(emb.file_path) for emb in embeddings}
            for file_path in file_paths:
                conn.execute("DELETE FROM embeddings WHERE file_path = ?", (file_path,))

            embedding_model, embedding_dim = self._active_space()
            for embedding in embeddings:
                conn.execute(
                    """
                    INSERT INTO embeddings
                    (chunk_id, file_path, content, embedding, created_at,
                     file_hash, start_line, end_line, file_type,
                     embedding_model, embedding_dim)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                    (
                        embedding.chunk_id,
                        str(embedding.file_path),
                        embedding.content,
                        json.dumps(embedding.embedding),
                        embedding.created_at.isoformat(),
                        embedding.file_hash,
                        embedding.start_line,
                        embedding.end_line,
                        embedding.file_type,
                        embedding_model,
                        embedding_dim,
                    ),
                )

            conn.commit()

    def _update_file_tracking(
        self,
        file_path: Path,
        file_hash: str,
        chunk_count: int,
    ) -> None:
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO file_tracking
                (file_path, file_hash, last_indexed, chunk_count)
                VALUES (?, ?, ?, ?)
            """,
                (str(file_path), file_hash, datetime.now().isoformat(), chunk_count),
            )
            conn.commit()

    def search(self, query: SearchQuery) -> list[SearchResult]:
        query_embedding = self.embedding_service.generate_embedding(query.query)

        embeddings_data: list[dict[str, t.Any]] = self._get_all_embeddings(
            query.file_types,
        )

        if not embeddings_data:
            return []

        for data in embeddings_data:
            self._validate_embedding_space(
                chunk_id=data["chunk_id"],
                file_path=data["file_path"],
                embedding_model=data.get("embedding_model"),
                embedding_dim=data.get("embedding_dim"),
            )

        similarities = self.embedding_service.calculate_similarities_batch(
            query_embedding,
            [data["embedding"] for data in embeddings_data],
        )

        results = []
        for _i, (data, similarity) in enumerate(
            zip(embeddings_data, similarities, strict=False)
        ):
            if similarity >= query.min_similarity:
                context_lines = []
                if query.include_context:
                    context_lines = self._get_context_lines(
                        Path(data["file_path"]),
                        data["start_line"],
                        data["end_line"],
                        query.context_lines,
                    )

                result = SearchResult(
                    file_path=Path(data["file_path"]),
                    chunk_id=data["chunk_id"],
                    content=data["content"],
                    similarity_score=similarity,
                    start_line=data["start_line"],
                    end_line=data["end_line"],
                    file_type=data["file_type"],
                    context_lines=context_lines,
                )
                results.append(result)

        results.sort(key=lambda x: x.similarity_score, reverse=True)
        return results[: query.max_results]

    @staticmethod
    def _normalize_file_types(file_types: list[str]) -> list[str]:
        """Normalize ``"py"`` and ``".py"`` to the stored dotted suffix."""
        normalized: list[str] = []
        for raw in file_types:
            value = raw.strip().lower()
            if not value:
                continue
            if not value.startswith("."):
                value = f".{value}"
            if value not in normalized:
                normalized.append(value)
        return normalized

    def _get_all_embeddings(
        self,
        file_types: list[str] | None = None,
    ) -> list[dict[str, t.Any]]:
        embeddings_data = []
        normalized_types = self._normalize_file_types(file_types or [])

        with self._get_connection() as conn:
            if normalized_types:
                placeholders = ", ".join("?" * len(normalized_types))

                query_template = (
                    "SELECT chunk_id, file_path, content, embedding, start_line, "
                    "end_line, file_type, embedding_model, embedding_dim "
                    "FROM embeddings WHERE "
                    "(CASE WHEN file_type LIKE '.%' THEN LOWER(file_type) "
                    "ELSE '.' || LOWER(file_type) END) IN ({})"
                )
                query_sql = query_template.format(placeholders)  # nosec B608
                cursor = conn.execute(query_sql, normalized_types)
            else:
                cursor = conn.execute("""
                    SELECT chunk_id, file_path, content, embedding, start_line,
                           end_line, file_type, embedding_model, embedding_dim
                    FROM embeddings
                """)

            for row in cursor.fetchall():
                self._validate_embedding_space(
                    chunk_id=row["chunk_id"],
                    file_path=row["file_path"],
                    embedding_model=row["embedding_model"],
                    embedding_dim=row["embedding_dim"],
                )
                data = {
                    "chunk_id": row["chunk_id"],
                    "file_path": row["file_path"],
                    "content": row["content"],
                    "embedding": json.loads(row["embedding"]),
                    "start_line": row["start_line"],
                    "end_line": row["end_line"],
                    "file_type": row["file_type"],
                    "embedding_model": row["embedding_model"],
                    "embedding_dim": row["embedding_dim"],
                }
                embeddings_data.append(data)

        return embeddings_data

    def _get_context_lines(
        self,
        file_path: Path,
        start_line: int,
        end_line: int,
        context_count: int,
    ) -> list[str]:
        try:
            if not file_path.exists():
                return []

            lines = file_path.read_text(encoding="utf-8").splitlines()

            context_start = max(0, start_line - context_count - 1)
            context_end = min(len(lines), end_line + context_count)

            return lines[context_start:context_end]

        except Exception as e:
            logger.warning(
                f"Failed to get context lines for {redact_path(file_path)}: {e}"
            )
            return []

    def get_stats(self) -> IndexStats:
        with self._get_connection() as conn:
            cursor = conn.execute("SELECT COUNT(*) as total_chunks FROM embeddings")
            total_chunks = cursor.fetchone()["total_chunks"]

            cursor = conn.execute(
                "SELECT COUNT(DISTINCT file_path) as total_files FROM embeddings",
            )
            total_files = cursor.fetchone()["total_files"]

            cursor = conn.execute("""
                SELECT file_type, COUNT(*) as count
                FROM embeddings
                GROUP BY file_type
            """)
            file_types = {row["file_type"]: row["count"] for row in cursor.fetchall()}

            cursor = conn.execute(
                "SELECT MAX(created_at) as last_updated FROM embeddings",
            )
            last_updated_str = cursor.fetchone()["last_updated"]
            last_updated = (
                datetime.fromisoformat(last_updated_str)
                if last_updated_str
                else datetime.now()
            )

            cursor = conn.execute(
                "SELECT AVG(LENGTH(content)) as avg_size FROM embeddings",
            )
            avg_chunk_size = cursor.fetchone()["avg_size"] or 0.0

            index_size_mb = (total_chunks * self.config.embedding_dimension * 4) / (
                1024 * 1024
            )

        return IndexStats(
            total_files=total_files,
            total_chunks=total_chunks,
            index_size_mb=index_size_mb,
            last_updated=last_updated,
            file_types=file_types,
            embedding_model=self.config.embedding_model,
            avg_chunk_size=avg_chunk_size,
        )

    def remove_file(self, file_path: Path) -> bool:
        with self._get_connection() as conn:
            cursor = conn.execute(
                "SELECT COUNT(*) as count FROM embeddings WHERE file_path = ?",
                (str(file_path),),
            )
            count = cursor.fetchone()["count"]

            if count == 0:
                return False

            conn.execute(
                "DELETE FROM embeddings WHERE file_path = ?",
                (str(file_path),),
            )

            conn.execute(
                "DELETE FROM file_tracking WHERE file_path = ?",
                (str(file_path),),
            )

            conn.commit()
            logger.info(
                f"Removed {count} embeddings for file: {redact_path(file_path)}"
            )
            return True

    def clear_index(self) -> None:
        with self._get_connection() as conn:
            conn.execute("DELETE FROM embeddings")
            conn.execute("DELETE FROM file_tracking")
            conn.commit()
            logger.info("Cleared all embeddings from index")

    def close(self) -> None:
        if self._temp_db:
            self._temp_db.close()
            if self.db_path.exists():
                self.db_path.unlink()
            logger.debug("Cleaned up temporary database")

    def __enter__(self) -> t.Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: object,
    ) -> None:
        self.close()
