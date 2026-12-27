from __future__ import annotations

import hashlib
import logging
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx2 as httpx
import numpy as np

from crackerjack.models.semantic_models import SemanticConfig

logger = logging.getLogger(__name__)

DEFAULT_OPENAI_API_KEY_ENV = "OPENAI_API_KEY"
SECRETS_ENV_PATH = Path.home() / ".config" / "secrets.env"
_SECRET_ASSIGNMENT = re.compile(r"^(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)=(.*)$")
LOCAL_BASE_URL_ENV = "LLAMA_SERVER_URL"
LOCAL_PROVIDER_NAME = "llama_server"
EMBEDDING_TIMEOUT_SECONDS = 60.0
LOCAL_PROBE_TIMEOUT_SECONDS = 2.0
OPENAI_BATCH_SIZE = 64
# text-embedding-3-large is natively 3072-wide; reaching the fleet width
# requires the ``dimensions`` field on every request.
OPENAI_NATIVE_WIDTH = 3072

# Module-level seams for tests, mirroring
# ``crackerjack.skills.github_client``. Production calls the bound
# helpers; tests override them with ``httpx2.Response``-shaped stubs.
_client_post: Any = None
_client_get: Any = None


def _install_default_seams() -> None:
    global _client_post, _client_get
    if _client_post is None:
        _client_post = httpx.Client.post
    if _client_get is None:
        _client_get = httpx.Client.get


_install_default_seams()


@dataclass(frozen=True)
class LegCapability:
    """How a leg reaches the configured width.

    The client decides whether to send the width field from this
    declaration, never from the model's name.
    """

    name: str
    native_width: int | None
    supports_server_truncation: bool
    dimension_field: str | None = None


OPENAI_LEG = LegCapability(
    name="openai",
    native_width=OPENAI_NATIVE_WIDTH,
    supports_server_truncation=True,
    dimension_field="dimensions",
)
LOCAL_LEG = LegCapability(
    name="local",
    native_width=None,
    supports_server_truncation=False,
)


def resolve_openai_leg() -> tuple[str, str]:
    """Resolve the OpenAI leg's ``(base_url, api_key_env)``.

    The provider catalogue is Oneiric's packaged ``settings/providers.yaml``
    (via ``oneiric.routing.catalogue.load_catalogue``), not the retired
    Bifrost gateway resolver.
    """
    try:
        from oneiric.routing.catalogue import load_catalogue

        catalogue = load_catalogue()
    except Exception as exc:
        logger.warning(
            "Could not load Oneiric provider catalogue (%s); OpenAI leg unavailable",
            exc,
        )
        return "", DEFAULT_OPENAI_API_KEY_ENV

    for provider in catalogue.providers:
        if provider.name == "openai":
            base_url = (provider.base_url or "").rstrip("/")
            api_key_env = provider.api_key_env or DEFAULT_OPENAI_API_KEY_ENV
            return base_url, api_key_env

    logger.warning(
        "Oneiric provider catalogue has no 'openai' provider; OpenAI leg unavailable",
    )
    return "", DEFAULT_OPENAI_API_KEY_ENV


def local_leg_base_url() -> str:
    """Return the local llama.cpp base URL (bare root, no ``/v1``)."""
    override = os.getenv(LOCAL_BASE_URL_ENV, "").strip()
    if override:
        return override.rstrip("/")
    try:
        from oneiric.routing.catalogue import load_catalogue

        for provider in load_catalogue().providers:
            if provider.name == LOCAL_PROVIDER_NAME and provider.base_url:
                return str(provider.base_url).rstrip("/")
    except Exception as exc:
        logger.warning(
            "Could not load Oneiric provider catalogue for local embedding leg (%s)",
            exc,
        )
    return ""


def _secret_from_store(name: str) -> str | None:
    """Read one named key from the operator's ``~/.config/secrets.env``.

    A launchd-spawned MCP server inherits no interactive environment, so
    the credential has to come from the operator store when it is not
    already in the process environment. Only the named key is read.
    """
    try:
        lines = SECRETS_ENV_PATH.read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        match = _SECRET_ASSIGNMENT.match(stripped)
        if match is None or match.group(1) != name:
            continue
        value = match.group(2).strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        return value or None
    return None


def resolve_openai_api_key(api_key_env: str) -> str:
    """Return the configured key: process environment first, then the store."""
    value = os.getenv(api_key_env, "").strip()
    if value:
        return value
    return (_secret_from_store(api_key_env) or "").strip()


class EmbeddingService:
    def __init__(self, config: SemanticConfig) -> None:
        self.config = config
        self._active_leg: str | None = None

    def eligible_legs(self) -> list[str]:
        """Return the legs ``embedding_backend`` allows, in chain order."""
        backend = self.config.embedding_backend
        if backend == "openai":
            return ["openai"]
        if backend == "local":
            return ["local"]
        return ["openai", "local"]

    def _openai_credentials(self) -> tuple[str, str] | None:
        base_url, api_key_env = resolve_openai_leg()
        api_key = resolve_openai_api_key(api_key_env)
        if not base_url or not api_key:
            return None
        return base_url, api_key

    def _local_available(self) -> bool:
        base_url = local_leg_base_url()
        if not base_url:
            return False
        try:
            with httpx.Client(timeout=LOCAL_PROBE_TIMEOUT_SECONDS) as client:
                response = _client_get(client, f"{base_url}/v1/models")
        except Exception:
            logger.debug("Local embedding leg unreachable at %s", base_url)
            return False
        return getattr(response, "status_code", 0) == 200

    def _select_leg(self) -> str | None:
        for leg in self.eligible_legs():
            if leg == "openai" and self._openai_credentials() is not None:
                return leg
            if leg == "local" and self._local_available():
                return leg
        return None

    def is_model_available(self) -> bool:
        return self._select_leg() is not None

    def get_model_info(self) -> dict[str, Any]:
        active_leg = self._select_leg()
        base_url, api_key_env = resolve_openai_leg()
        info: dict[str, Any] = {
            "model_name": self.config.embedding_model,
            "loaded": active_leg is not None,
            "embedding_dimension": self.config.embedding_dimension,
            "embedding_backend": self.config.embedding_backend,
            "active_leg": active_leg,
            "eligible_legs": self.eligible_legs(),
            "openai_base_url": base_url,
            "openai_api_key_env": api_key_env,
            "local_base_url": local_leg_base_url(),
        }
        if active_leg is None:
            info["error"] = "No embedding leg available"
        return info

    def generate_embedding(self, text: str) -> list[float]:
        if not text.strip():
            msg = "Cannot generate embedding for empty text"
            raise ValueError(msg)

        try:
            return self._embed_texts([text])[0]
        except ValueError:
            raise
        except Exception as e:
            logger.exception(f"Failed to generate embedding for text: {e}")
            msg = f"Embedding generation failed: {e}"
            raise RuntimeError(msg) from e

    def generate_embeddings_batch(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            msg = "Cannot generate embeddings for empty text list"
            raise ValueError(msg)

        valid_texts: list[str] = []
        valid_indices: list[int] = []

        for i, text in enumerate(texts):
            if text.strip():
                valid_texts.append(text)
                valid_indices.append(i)

        if not valid_texts:
            msg = "All texts are empty - cannot generate embeddings"
            raise ValueError(msg)

        try:
            logger.debug(f"Generating embeddings for {len(valid_texts)} texts")
            vectors = self._embed_texts(valid_texts)
        except ValueError:
            raise
        except Exception as e:
            logger.exception(f"Failed to generate batch embeddings: {e}")
            msg = f"Batch embedding generation failed: {e}"
            raise RuntimeError(msg) from e

        result: list[list[float]] = [[] for _ in texts]
        for index, vector in zip(valid_indices, vectors, strict=True):
            result[index] = vector
        return result

    def _embed_texts(self, texts: list[str]) -> list[list[float]]:
        leg = self._select_leg()
        if leg is None:
            msg = (
                f"No embedding leg available for backend "
                f"{self.config.embedding_backend!r}: set "
                f"{resolve_openai_leg()[1]} for the OpenAI leg or "
                f"{LOCAL_BASE_URL_ENV} for the local llama.cpp leg"
            )
            raise RuntimeError(msg)

        if leg == "openai":
            vectors = self._embed_openai(texts)
        else:
            vectors = self._embed_local(texts)

        self._active_leg = leg
        return self._enforce_width(vectors, leg)

    def _embed_openai(self, texts: list[str]) -> list[list[float]]:
        credentials = self._openai_credentials()
        if credentials is None:
            msg = "OpenAI API key is not configured"
            raise RuntimeError(msg)
        base_url, api_key = credentials
        target = self.config.embedding_dimension
        if OPENAI_LEG.native_width is not None and target > OPENAI_LEG.native_width:
            msg = (
                f"embedding_dimension={target} exceeds the OpenAI leg's "
                f"native width {OPENAI_LEG.native_width}"
            )
            raise ValueError(msg)

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        url = f"{base_url}/embeddings"
        vectors: list[list[float]] = []
        for start in range(0, len(texts), OPENAI_BATCH_SIZE):
            batch = texts[start : start + OPENAI_BATCH_SIZE]
            payload: dict[str, Any] = {
                "model": self.config.embedding_model,
                "input": batch,
            }
            if (
                OPENAI_LEG.supports_server_truncation
                and OPENAI_LEG.dimension_field is not None
                and target != OPENAI_LEG.native_width
            ):
                payload[OPENAI_LEG.dimension_field] = target
            vectors.extend(
                self._post_embeddings(
                    url,
                    payload,
                    headers,
                    expected=len(batch),
                    leg=OPENAI_LEG.name,
                ),
            )
        return vectors

    def _embed_local(self, texts: list[str]) -> list[list[float]]:
        base_url = local_leg_base_url()
        if not base_url:
            msg = (
                "Local embedding leg is not configured: set "
                f"{LOCAL_BASE_URL_ENV} or declare a {LOCAL_PROVIDER_NAME} provider"
            )
            raise RuntimeError(msg)
        url = f"{base_url}/v1/embeddings"
        payload: dict[str, Any] = {
            "model": self.config.embedding_model,
            "input": texts,
        }
        return self._post_embeddings(
            url,
            payload,
            {},
            expected=len(texts),
            leg=LOCAL_LEG.name,
        )

    def _post_embeddings(
        self,
        url: str,
        payload: dict[str, Any],
        headers: dict[str, str],
        *,
        expected: int,
        leg: str,
    ) -> list[list[float]]:
        timeout = httpx.Timeout(EMBEDDING_TIMEOUT_SECONDS)
        with httpx.Client(timeout=timeout) as client:
            response = _client_post(client, url, json=payload, headers=headers)
        status = getattr(response, "status_code", 0)
        if status >= 400:
            text = getattr(response, "text", "") or ""
            msg = f"{leg} embedding request failed with HTTP {status}: {text[:200]}"
            raise RuntimeError(msg)
        try:
            body = response.json()
        except Exception as exc:
            msg = f"{leg} embedding response was not valid JSON: {exc}"
            raise RuntimeError(msg) from exc
        return _parse_embedding_response(body, expected, leg)

    def _enforce_width(
        self,
        vectors: list[list[float]],
        leg: str,
    ) -> list[list[float]]:
        target = self.config.embedding_dimension
        if leg == LOCAL_LEG.name:
            # llama.cpp rejects the ``dimensions`` field, so truncate
            # client-side when the model is wider than the target.
            enforced: list[list[float]] = []
            for vector in vectors:
                if len(vector) < target:
                    msg = (
                        f"Embedding width mismatch from {leg} leg: model "
                        f"returned {len(vector)} dimensions, configured {target}"
                    )
                    raise ValueError(msg)
                enforced.append(vector[:target])
            return enforced

        for vector in vectors:
            if len(vector) != target:
                msg = (
                    f"Embedding width mismatch from {leg} leg: expected "
                    f"{target}, got {len(vector)}"
                )
                raise ValueError(msg)
        return vectors

    def calculate_similarity(
        self,
        embedding1: list[float],
        embedding2: list[float],
    ) -> float:
        if not embedding1 or not embedding2:
            msg = "Cannot calculate similarity for empty embeddings"
            raise ValueError(msg)

        if len(embedding1) != len(embedding2):
            msg = (
                f"Embedding dimensions mismatch: {len(embedding1)} vs {len(embedding2)}"
            )
            raise ValueError(msg)

        try:
            vec1 = np.array(embedding1, dtype=np.float32)
            vec2 = np.array(embedding2, dtype=np.float32)

            dot_product = np.dot(vec1, vec2)
            norm1 = np.linalg.norm(vec1)
            norm2 = np.linalg.norm(vec2)

            if 0 in (norm1, norm2):
                return 0.0

            similarity = dot_product / (norm1 * norm2)

            return max(0.0, min(1.0, float(similarity)))

        except Exception as e:
            logger.exception(f"Failed to calculate similarity: {e}")
            msg = f"Similarity calculation failed: {e}"
            raise RuntimeError(msg) from e

    def calculate_similarities_batch(
        self,
        query_embedding: list[float],
        embeddings: list[list[float]],
    ) -> list[float]:
        if not query_embedding:
            msg = "Query embedding cannot be empty"
            raise ValueError(msg)

        if not embeddings:
            msg = "Embeddings list cannot be empty"
            raise ValueError(msg)

        try:
            query_vec = np.array(query_embedding, dtype=np.float32)
            embedding_matrix = np.array(embeddings, dtype=np.float32)

            dot_products = np.dot(embedding_matrix, query_vec)
            query_norm = np.linalg.norm(query_vec)
            embedding_norms = np.linalg.norm(embedding_matrix, axis=1)

            if query_norm == 0:
                return [0.0] * len(embeddings)

            similarities = dot_products / (query_norm * embedding_norms)

            similarities = np.nan_to_num(similarities, nan=0.0)
            similarities = np.clip(similarities, 0.0, 1.0)

            return similarities.tolist()

        except Exception as e:
            logger.exception(f"Failed to calculate batch similarities: {e}")
            msg = f"Batch similarity calculation failed: {e}"
            raise RuntimeError(msg) from e

    def get_text_hash(self, text: str) -> str:
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    def get_file_hash(self, file_path: Path) -> str:
        try:
            content = file_path.read_text(encoding="utf-8")
            return self.get_text_hash(content)
        except UnicodeDecodeError:
            content_bytes = file_path.read_bytes()
            return hashlib.sha256(content_bytes).hexdigest()

    def chunk_text(self, text: str) -> list[str]:
        if not text.strip():
            return []

        sentences = self._split_into_sentences(text)
        chunks = []

        current_chunk = ""
        overlap_sentences: list[str] = []

        for sentence in sentences:
            potential_chunk = current_chunk + sentence

            if len(potential_chunk) <= self.config.chunk_size:
                current_chunk = potential_chunk
            else:
                if current_chunk.strip():
                    chunks.append(current_chunk.strip())

                overlap_text = (
                    "".join(overlap_sentences[-2:]) if overlap_sentences else ""
                )
                current_chunk = overlap_text + sentence

            overlap_sentences.append(sentence)

        if current_chunk.strip():
            chunks.append(current_chunk.strip())

        return chunks

    def _split_into_sentences(self, text: str) -> list[str]:
        sentences = []
        current_sentence = ""

        for char in text:
            current_sentence += char
            if char in ".!?" and len(current_sentence.strip()) > 1:
                sentences.append(current_sentence.strip())
                current_sentence = ""

        if current_sentence.strip():
            sentences.append(current_sentence.strip())

        return sentences or [text]


def _parse_embedding_response(
    body: Any,
    expected: int,
    leg: str,
) -> list[list[float]]:
    items = body.get("data") if isinstance(body, dict) else None
    if not isinstance(items, list) or len(items) != expected:
        returned = len(items) if isinstance(items, list) else "no"
        msg = (
            f"{leg} embedding response returned {returned} vectors, expected {expected}"
        )
        raise RuntimeError(msg)

    ordered = sorted(items, key=lambda item: item.get("index", 0))
    vectors: list[list[float]] = []
    for item in ordered:
        embedding = item.get("embedding") if isinstance(item, dict) else None
        if not isinstance(embedding, list) or not embedding:
            msg = f"{leg} embedding response contained a malformed vector"
            raise RuntimeError(msg)
        vectors.append([float(value) for value in embedding])
    return vectors
