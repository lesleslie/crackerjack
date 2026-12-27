"""Unit tests for ``crackerjack.services.ai.embeddings``.

The embedder speaks real HTTP to two legs: OpenAI (direct, ``dimensions``
sent when the fleet width differs from the leg's native width) and a
local llama.cpp server (no ``dimensions`` field, client-side truncation).
Tests stub the module-level ``_client_post`` / ``_client_get`` seams and
never touch the network.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pytest

from crackerjack.models.semantic_models import SemanticConfig
from crackerjack.services.ai import embeddings as embeddings_module
from crackerjack.services.ai.dimensions import (
    FLEET_EMBEDDING_DIM,
    FLEET_EMBEDDING_MODEL,
)
from crackerjack.services.ai.embeddings import EmbeddingService


class FakeResponse:
    def __init__(self, payload: Any, status_code: int = 200) -> None:
        self._payload = payload
        self.status_code = status_code
        self.text = json.dumps(payload)

    def json(self) -> Any:
        return self._payload


def _raise_np_error(*_args: Any, **_kwargs: Any) -> Any:
    raise ValueError("x")


def _embedding_payload(
    count: int, width: int, *, reverse: bool = False
) -> dict[str, Any]:
    items = [
        {"index": index, "embedding": [float(index + 1)] * width}
        for index in range(count)
    ]
    if reverse:
        items.reverse()
    return {"data": items}


@pytest.fixture(autouse=True)
def _isolate_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Keep host credentials and local servers out of unit tests."""
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("LLAMA_SERVER_URL", raising=False)
    monkeypatch.setattr(
        embeddings_module,
        "SECRETS_ENV_PATH",
        Path("/nonexistent/crackerjack-test-secrets.env"),
    )
    monkeypatch.setattr(
        embeddings_module,
        "resolve_openai_leg",
        lambda: ("https://api.openai.com/v1", "OPENAI_API_KEY"),
    )

    def _no_local_get(*_args: Any, **_kwargs: Any) -> Any:
        raise ConnectionError("local embedding leg unavailable in tests")

    def _no_post(*_args: Any, **_kwargs: Any) -> Any:
        raise AssertionError("unexpected embedding HTTP POST")

    monkeypatch.setattr(embeddings_module, "_client_get", _no_local_get)
    monkeypatch.setattr(embeddings_module, "_client_post", _no_post)


@pytest.fixture
def config() -> SemanticConfig:
    return SemanticConfig()


def _service(config: SemanticConfig) -> EmbeddingService:
    return EmbeddingService(config)


def _capture_openai_post(
    monkeypatch: pytest.MonkeyPatch,
    width: int = FLEET_EMBEDDING_DIM,
    *,
    reverse: bool = False,
) -> list[dict[str, Any]]:
    calls: list[dict[str, Any]] = []

    def _post(
        _client: Any,
        url: str,
        *,
        json: dict[str, Any],
        headers: dict[str, str],
    ) -> FakeResponse:
        calls.append({"url": url, "json": json, "headers": headers})
        count = len(json["input"])
        return FakeResponse(_embedding_payload(count, width, reverse=reverse))

    monkeypatch.setattr(embeddings_module, "_client_post", _post)
    return calls


class TestConfigContract:
    def test_defaults_use_fleet_model_and_width(self) -> None:
        config = SemanticConfig()
        assert config.embedding_backend == "auto"
        assert config.embedding_model == FLEET_EMBEDDING_MODEL
        assert config.embedding_dimension == FLEET_EMBEDDING_DIM
        assert config.embedding_dimension == 1024

    @pytest.mark.parametrize("dimension", [128, 1024, 1536, 4096])
    def test_dimension_bound_allows_up_to_4096(self, dimension: int) -> None:
        assert SemanticConfig(embedding_dimension=dimension).embedding_dimension == (
            dimension
        )

    @pytest.mark.parametrize("dimension", [127, 4097])
    def test_dimension_bound_rejects_out_of_range(self, dimension: int) -> None:
        with pytest.raises(ValueError, match="embedding_dimension"):
            SemanticConfig(embedding_dimension=dimension)

    def test_embedding_backend_vocabulary(self) -> None:
        for backend in ("auto", "openai", "local"):
            assert SemanticConfig(embedding_backend=backend).embedding_backend == (
                backend
            )
        with pytest.raises(ValueError, match="embedding_backend"):
            SemanticConfig(embedding_backend="onnxruntime")

    def test_eligible_legs_gated_by_backend(self, config: SemanticConfig) -> None:
        service = _service(config)
        assert service.eligible_legs() == ["openai", "local"]
        service = _service(config.model_copy(update={"embedding_backend": "openai"}))
        assert service.eligible_legs() == ["openai"]
        service = _service(config.model_copy(update={"embedding_backend": "local"}))
        assert service.eligible_legs() == ["local"]


class TestOpenAILeg:
    def test_request_sends_model_input_and_dimensions(
        self, config: SemanticConfig, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
        calls = _capture_openai_post(monkeypatch)
        service = _service(config)

        vector = service.generate_embedding("hello world")

        assert len(vector) == 1024
        assert len(calls) == 1
        call = calls[0]
        assert call["url"] == "https://api.openai.com/v1/embeddings"
        assert call["headers"]["Authorization"] == "Bearer sk-test"
        assert call["json"] == {
            "model": "text-embedding-3-large",
            "input": ["hello world"],
            "dimensions": 1024,
        }

    def test_batch_preserves_order_by_index(
        self, config: SemanticConfig, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
        width = config.embedding_dimension
        _capture_openai_post(monkeypatch, width=width, reverse=True)
        service = _service(config)

        vectors = service.generate_embeddings_batch(["first", "second"])

        assert len(vectors) == 2
        assert vectors[0][0] == pytest.approx(1.0)
        assert vectors[1][0] == pytest.approx(2.0)

    def test_wrong_width_response_is_rejected(
        self, config: SemanticConfig, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
        _capture_openai_post(monkeypatch, width=1536)
        service = _service(config)

        with pytest.raises(ValueError, match="width mismatch"):
            service.generate_embedding("hello")

    def test_http_error_is_wrapped(
        self, config: SemanticConfig, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("OPENAI_API_KEY", "sk-test")

        def _post(*_args: Any, **_kwargs: Any) -> FakeResponse:
            return FakeResponse({"error": "boom"}, status_code=500)

        monkeypatch.setattr(embeddings_module, "_client_post", _post)
        service = _service(config)

        with pytest.raises(RuntimeError, match="HTTP 500"):
            service.generate_embedding("hello")

    def test_target_above_native_width_is_rejected(
        self, config: SemanticConfig, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
        _capture_openai_post(monkeypatch)
        service = _service(config.model_copy(update={"embedding_dimension": 4096}))

        with pytest.raises(ValueError, match="native width"):
            service.generate_embedding("hello")

    def test_missing_key_without_local_leg_fails_loudly(
        self, config: SemanticConfig
    ) -> None:
        service = _service(config)
        assert service.is_model_available() is False
        with pytest.raises(RuntimeError, match="No embedding leg available"):
            service.generate_embedding("hello")

    def test_key_fallback_reads_operator_secrets_store(
        self,
        config: SemanticConfig,
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path,
    ) -> None:
        store = tmp_path / "secrets.env"
        store.write_text(
            "# operator store\nexport OPENAI_API_KEY='sk-store'\n",
            encoding="utf-8",
        )
        monkeypatch.setattr(embeddings_module, "SECRETS_ENV_PATH", store)
        calls = _capture_openai_post(monkeypatch)
        service = _service(config)

        service.generate_embedding("hello")

        assert len(calls) == 1
        assert calls[0]["headers"]["Authorization"] == "Bearer sk-store"

    def test_openai_backend_does_not_fall_back_to_local(
        self, config: SemanticConfig, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        def _local_up(*_args: Any, **_kwargs: Any) -> FakeResponse:
            raise AssertionError("local leg must not be probed for openai backend")

        monkeypatch.setattr(embeddings_module, "_client_get", _local_up)
        service = _service(
            config.model_copy(update={"embedding_backend": "openai"}),
        )
        with pytest.raises(RuntimeError, match="No embedding leg available"):
            service.generate_embedding("hello")


class TestLocalLeg:
    def test_local_request_has_no_dimensions_and_truncates_client_side(
        self, config: SemanticConfig, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("LLAMA_SERVER_URL", "http://localhost:8081")

        def _local_up(*_args: Any, **_kwargs: Any) -> FakeResponse:
            return FakeResponse({"data": []}, status_code=200)

        calls: list[dict[str, Any]] = []

        def _post(
            _client: Any,
            url: str,
            *,
            json: dict[str, Any],
            headers: dict[str, str],
        ) -> FakeResponse:
            calls.append({"url": url, "json": json, "headers": headers})
            return FakeResponse(_embedding_payload(len(json["input"]), 1536))

        monkeypatch.setattr(embeddings_module, "_client_get", _local_up)
        monkeypatch.setattr(embeddings_module, "_client_post", _post)
        service = _service(config.model_copy(update={"embedding_backend": "local"}))

        vector = service.generate_embedding("hello")

        assert len(vector) == 1024
        assert calls[0]["url"] == "http://localhost:8081/v1/embeddings"
        assert calls[0]["json"] == {
            "model": FLEET_EMBEDDING_MODEL,
            "input": ["hello"],
        }
        assert "dimensions" not in calls[0]["json"]

    def test_local_narrower_than_target_is_rejected(
        self, config: SemanticConfig, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("LLAMA_SERVER_URL", "http://localhost:8081")

        def _local_up(*_args: Any, **_kwargs: Any) -> FakeResponse:
            return FakeResponse({"data": []}, status_code=200)

        def _post(
            _client: Any,
            _url: str,
            *,
            json: dict[str, Any],
            headers: dict[str, str],
        ) -> FakeResponse:
            return FakeResponse(_embedding_payload(len(json["input"]), 768))

        monkeypatch.setattr(embeddings_module, "_client_get", _local_up)
        monkeypatch.setattr(embeddings_module, "_client_post", _post)
        service = _service(config.model_copy(update={"embedding_backend": "local"}))

        with pytest.raises(ValueError, match="width mismatch"):
            service.generate_embedding("hello")

    def test_auto_uses_local_when_openai_key_absent(
        self, config: SemanticConfig, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("LLAMA_SERVER_URL", "http://localhost:8081")

        def _local_up(*_args: Any, **_kwargs: Any) -> FakeResponse:
            return FakeResponse({"data": []}, status_code=200)

        def _post(
            _client: Any,
            url: str,
            *,
            json: dict[str, Any],
            headers: dict[str, str],
        ) -> FakeResponse:
            assert "/v1/embeddings" in url
            return FakeResponse(_embedding_payload(len(json["input"]), 1024))

        monkeypatch.setattr(embeddings_module, "_client_get", _local_up)
        monkeypatch.setattr(embeddings_module, "_client_post", _post)
        service = _service(config)

        assert service.is_model_available() is True
        assert service.generate_embedding("hello")[0] == pytest.approx(1.0)


class TestModelAvailability:
    def test_info_reports_active_openai_leg(
        self, config: SemanticConfig, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
        info = _service(config).get_model_info()
        assert info["loaded"] is True
        assert info["active_leg"] == "openai"
        assert info["model_name"] == FLEET_EMBEDDING_MODEL
        assert info["embedding_dimension"] == 1024
        assert info["embedding_backend"] == "auto"

    def test_info_reports_unavailable(self, config: SemanticConfig) -> None:
        info = _service(config).get_model_info()
        assert info["loaded"] is False
        assert info["active_leg"] is None
        assert info["error"] == "No embedding leg available"


class TestValidationAndErrors:
    def test_empty_text_raises(self, config: SemanticConfig) -> None:
        service = _service(config)
        with pytest.raises(ValueError, match="empty text"):
            service.generate_embedding("")
        with pytest.raises(ValueError, match="empty text"):
            service.generate_embedding("   \n\t  ")

    def test_empty_batch_raises(self, config: SemanticConfig) -> None:
        service = _service(config)
        with pytest.raises(ValueError, match="empty text list"):
            service.generate_embeddings_batch([])
        with pytest.raises(ValueError, match="All texts are empty"):
            service.generate_embeddings_batch(["", "   ", "\n"])

    def test_mixed_empty_and_valid_keeps_empty_slots(
        self, config: SemanticConfig, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
        _capture_openai_post(monkeypatch)
        service = _service(config)

        result = service.generate_embeddings_batch(["", "valid", "\t", "also"])

        assert len(result) == 4
        assert result[0] == []
        assert result[2] == []
        assert len(result[1]) == 1024
        assert len(result[3]) == 1024

    def test_malformed_response_is_rejected(
        self, config: SemanticConfig, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("OPENAI_API_KEY", "sk-test")

        def _post(*_args: Any, **_kwargs: Any) -> FakeResponse:
            return FakeResponse({"data": [{"index": 0, "embedding": []}]})

        monkeypatch.setattr(embeddings_module, "_client_post", _post)
        service = _service(config)

        with pytest.raises(RuntimeError, match="malformed vector"):
            service.generate_embedding("hello")

    def test_wrong_vector_count_is_rejected(
        self, config: SemanticConfig, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("OPENAI_API_KEY", "sk-test")

        def _post(*_args: Any, **_kwargs: Any) -> FakeResponse:
            return FakeResponse(_embedding_payload(2, 1024))

        monkeypatch.setattr(embeddings_module, "_client_post", _post)
        service = _service(config)

        with pytest.raises(RuntimeError, match="returned 2 vectors"):
            service.generate_embedding("hello")


class TestCalculateSimilarity:
    def test_empty_either_side_raises(self, config: SemanticConfig) -> None:
        service = _service(config)
        with pytest.raises(ValueError, match="empty embeddings"):
            service.calculate_similarity([], [1.0, 2.0])
        with pytest.raises(ValueError, match="empty embeddings"):
            service.calculate_similarity([1.0, 2.0], [])

    def test_dimension_mismatch_raises(self, config: SemanticConfig) -> None:
        service = _service(config)
        with pytest.raises(ValueError, match="dimensions mismatch"):
            service.calculate_similarity([1.0, 2.0], [1.0, 2.0, 3.0])

    def test_identical_vectors_score_one(self, config: SemanticConfig) -> None:
        service = _service(config)
        v = [0.1, 0.2, 0.3, 0.4]
        assert service.calculate_similarity(v, v) == pytest.approx(1.0)

    def test_orthogonal_vectors_score_zero(self, config: SemanticConfig) -> None:
        service = _service(config)
        assert service.calculate_similarity([1.0, 0.0], [0.0, 1.0]) == pytest.approx(
            0.0
        )

    def test_zero_vector_returns_zero(self, config: SemanticConfig) -> None:
        service = _service(config)
        assert service.calculate_similarity([0.0, 0.0], [1.0, 0.0]) == 0.0
        assert service.calculate_similarity([1.0, 0.0], [0.0, 0.0]) == 0.0

    def test_result_clamped_to_unit_range(self, config: SemanticConfig) -> None:
        service = _service(config)
        big = [10.0, 10.0, 10.0]
        result = service.calculate_similarity(big, big)
        assert 0.0 <= result <= 1.0

    def test_internal_exception_is_wrapped(
        self, config: SemanticConfig, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        service = _service(config)
        monkeypatch.setattr(embeddings_module.np, "dot", _raise_np_error)
        with pytest.raises(RuntimeError, match="Similarity calculation failed"):
            service.calculate_similarity([1.0, 2.0], [1.0, 2.0])


class TestCalculateSimilaritiesBatch:
    def test_empty_query_raises(self, config: SemanticConfig) -> None:
        service = _service(config)
        with pytest.raises(ValueError, match="Query embedding cannot be empty"):
            service.calculate_similarities_batch([], [[1.0, 2.0]])

    def test_empty_embeddings_raises(self, config: SemanticConfig) -> None:
        service = _service(config)
        with pytest.raises(ValueError, match="Embeddings list cannot be empty"):
            service.calculate_similarities_batch([1.0, 2.0], [])

    def test_returns_one_score_per_input(self, config: SemanticConfig) -> None:
        service = _service(config)
        query = [1.0, 0.0, 0.0]
        embs = [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.5, 0.5, 0.0]]
        result = service.calculate_similarities_batch(query, embs)
        assert len(result) == 3
        assert result[0] == pytest.approx(1.0)
        assert result[1] == pytest.approx(0.0)

    def test_zero_query_returns_zeros(self, config: SemanticConfig) -> None:
        service = _service(config)
        result = service.calculate_similarities_batch(
            [0.0, 0.0, 0.0], [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]]
        )
        assert result == [0.0, 0.0]

    def test_internal_exception_is_wrapped(
        self, config: SemanticConfig, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        service = _service(config)
        monkeypatch.setattr(embeddings_module.np, "dot", _raise_np_error)
        with pytest.raises(RuntimeError, match="Batch similarity calculation failed"):
            service.calculate_similarities_batch([1.0, 0.0], [[1.0, 0.0]])


class TestHashes:
    def test_get_text_hash_is_sha256(self, config: SemanticConfig) -> None:
        service = _service(config)
        digest = service.get_text_hash("hello")
        assert digest == hashlib.sha256(b"hello").hexdigest()
        assert len(digest) == 64

    def test_get_text_hash_empty(self, config: SemanticConfig) -> None:
        service = _service(config)
        assert service.get_text_hash("") == hashlib.sha256(b"").hexdigest()

    def test_get_file_hash_utf8(self, config: SemanticConfig, tmp_path: Path) -> None:
        service = _service(config)
        p = tmp_path / "a.txt"
        p.write_text("hello", encoding="utf-8")
        assert service.get_file_hash(p) == service.get_text_hash("hello")

    def test_get_file_hash_binary(self, config: SemanticConfig, tmp_path: Path) -> None:
        service = _service(config)
        p = tmp_path / "a.bin"
        p.write_bytes(b"\x00\x01\x02")
        assert service.get_file_hash(p) == hashlib.sha256(b"\x00\x01\x02").hexdigest()


class TestChunkText:
    def test_empty_returns_empty(self, config: SemanticConfig) -> None:
        service = _service(config)
        assert service.chunk_text("") == []
        assert service.chunk_text("   \n  ") == []

    def test_short_text_single_chunk(self, config: SemanticConfig) -> None:
        service = _service(config)
        chunks = service.chunk_text("This is a sentence.")
        assert chunks == ["This is a sentence."]

    def test_multiple_sentences_stay_under_limit(self, config: SemanticConfig) -> None:
        service = _service(config)
        chunks = service.chunk_text("First sentence. Second sentence.")
        assert len(chunks) == 1
        assert "First sentence" in chunks[0]

    def test_chunks_respect_size(self, config: SemanticConfig) -> None:
        cfg = config.model_copy(update={"chunk_size": 20})
        service = _service(cfg)
        text = "First short. Second short. Third short. Fourth short."
        chunks = service.chunk_text(text)
        assert len(chunks) >= 2
        for chunk in chunks:
            assert len(chunk) <= 60

    def test_no_terminator_returns_single_chunk(self, config: SemanticConfig) -> None:
        service = _service(config)
        chunks = service.chunk_text("no terminators here at all")
        assert chunks == ["no terminators here at all"]
