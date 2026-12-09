"""Optional local semantic reranking for ICSE ExamMate tutor retrieval.

FastEmbed runs on the local backend machine. It does not send document text to
an external embedding API. The model is loaded lazily only when the feature is
enabled in backend settings.
"""

from __future__ import annotations

import hashlib
import logging
import math
import threading
from collections import OrderedDict
from typing import Any

from app.database.connection import settings

logger = logging.getLogger(__name__)

_MODEL: Any | None = None
_MODEL_ERROR: str | None = None
_MODEL_LOCK = threading.RLock()
_CACHE_LOCK = threading.RLock()
_VECTOR_CACHE: OrderedDict[str, tuple[float, ...]] = OrderedDict()


def _get_model():
    global _MODEL, _MODEL_ERROR

    with _MODEL_LOCK:
        if _MODEL is not None:
            return _MODEL
        if _MODEL_ERROR is not None:
            raise RuntimeError(_MODEL_ERROR)

        try:
            from fastembed import TextEmbedding
        except ImportError as exc:
            _MODEL_ERROR = "FastEmbed is not installed. Install backend/requirements-semantic.txt."
            raise RuntimeError(_MODEL_ERROR) from exc

        try:
            _MODEL = TextEmbedding(model_name=settings.TUTOR_SEMANTIC_MODEL)
            return _MODEL
        except Exception as exc:  # model download/cache/runtime errors should fall back safely
            _MODEL_ERROR = f"The local embedding model could not be loaded: {type(exc).__name__}."
            logger.exception("Could not initialize local tutor embedding model")
            raise RuntimeError(_MODEL_ERROR) from exc


def _cache_key(text: str, prefix: str) -> str:
    raw = f"{settings.TUTOR_SEMANTIC_MODEL}\0{prefix}\0{text}".encode("utf-8", errors="replace")
    return hashlib.sha256(raw).hexdigest()


def _remember_vector(key: str, vector: tuple[float, ...]) -> None:
    max_items = max(100, min(int(settings.TUTOR_SEMANTIC_CACHE_SIZE), 10000))
    with _CACHE_LOCK:
        _VECTOR_CACHE[key] = vector
        _VECTOR_CACHE.move_to_end(key)
        while len(_VECTOR_CACHE) > max_items:
            _VECTOR_CACHE.popitem(last=False)


def _get_or_create_vectors(model, texts: list[str], prefix: str) -> list[tuple[float, ...]]:
    """Embed strings with an in-process LRU cache keyed by content hash."""
    keys = [_cache_key(text, prefix) for text in texts]
    output: list[tuple[float, ...] | None] = [None] * len(texts)
    missing_positions: list[int] = []

    with _CACHE_LOCK:
        for index, key in enumerate(keys):
            cached = _VECTOR_CACHE.get(key)
            if cached is not None:
                _VECTOR_CACHE.move_to_end(key)
                output[index] = cached
            else:
                missing_positions.append(index)

    if missing_positions:
        model_inputs = [f"{prefix}: {texts[index][:3500]}" for index in missing_positions]
        # Serialize inference with model initialization: FastEmbed/ONNX sessions
        # are shared across FastAPI requests in this process.
        with _MODEL_LOCK:
            generated = list(model.embed(model_inputs, batch_size=64))

        if len(generated) != len(missing_positions):
            raise RuntimeError("Embedding model returned an unexpected vector count.")

        for index, raw_vector in zip(missing_positions, generated):
            vector = tuple(float(value) for value in raw_vector)
            output[index] = vector
            _remember_vector(keys[index], vector)

    return [vector for vector in output if vector is not None]


def _cosine(left: tuple[float, ...], right: tuple[float, ...]) -> float:
    if len(left) != len(right) or not left:
        return 0.0
    dot = sum(a * b for a, b in zip(left, right))
    left_norm = math.sqrt(sum(value * value for value in left))
    right_norm = math.sqrt(sum(value * value for value in right))
    if left_norm == 0 or right_norm == 0:
        return 0.0
    return dot / (left_norm * right_norm)


def semantic_search_candidates(
    query: str,
    candidates: list[dict],
) -> tuple[list[tuple[float, dict]], str, str | None]:
    """Return ranked semantic candidates and a diagnostic status.

    Candidate dictionaries must contain `embedding_text` and `result`. The
    caller is responsible for student scoping and active-run filtering before
    calling this function.
    """
    if not settings.TUTOR_SEMANTIC_SEARCH_ENABLED:
        return [], "disabled", None
    if not candidates:
        return [], "enabled", None

    try:
        model = _get_model()
        query_vector = _get_or_create_vectors(model, [query], "query")[0]
        candidate_texts = [str(item.get("embedding_text") or "") for item in candidates]
        passage_vectors = _get_or_create_vectors(model, candidate_texts, "passage")
    except RuntimeError as exc:
        note = str(exc)
        if "not installed" in note.lower():
            return [], "dependency_missing", note
        return [], "model_unavailable", note
    except Exception as exc:
        logger.exception("Local tutor semantic retrieval failed; keyword retrieval will be used")
        return [], "model_unavailable", f"Local semantic retrieval failed ({type(exc).__name__}); keyword retrieval was used instead."

    min_score = max(-1.0, min(float(settings.TUTOR_SEMANTIC_MIN_SCORE), 1.0))
    ranked: list[tuple[float, dict]] = []
    for candidate, vector in zip(candidates, passage_vectors):
        score = _cosine(query_vector, vector)
        if score >= min_score:
            result = dict(candidate["result"])
            result["semantic_score"] = round(score, 4)
            ranked.append((score, result))

    ranked.sort(key=lambda item: item[0], reverse=True)
    return ranked, "enabled", None


def clear_semantic_cache() -> None:
    """Test/support helper; does not touch uploaded files or database records."""
    with _CACHE_LOCK:
        _VECTOR_CACHE.clear()


def embed_passages_locally(texts: list[str]) -> tuple[list[tuple[float, ...]], str, str | None]:
    """Embed a bounded list of passages locally for cross-paper comparisons.

    This helper never sends text to a hosted provider. It uses the same lazy
    FastEmbed model and LRU cache as tutor retrieval, and degrades cleanly when
    the optional model is disabled or unavailable.
    """
    if not settings.TUTOR_SEMANTIC_SEARCH_ENABLED:
        return [], "disabled", None
    if not texts:
        return [], "enabled", None
    try:
        model = _get_model()
        vectors = _get_or_create_vectors(model, texts, "passage")
        if len(vectors) != len(texts):
            raise RuntimeError("Embedding model returned an unexpected vector count.")
        return vectors, "enabled", None
    except RuntimeError as exc:
        note = str(exc)
        if "not installed" in note.lower():
            return [], "dependency_missing", note
        return [], "model_unavailable", note
    except Exception as exc:
        logger.exception("Local cross-paper embedding failed; using lexical comparison")
        return [], "model_unavailable", f"Local embeddings unavailable ({type(exc).__name__}); lexical comparison was used."


def cosine_similarity(left: tuple[float, ...], right: tuple[float, ...]) -> float:
    """Public cosine helper for local cross-paper vector comparisons."""
    return _cosine(left, right)
