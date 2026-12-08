"""Local fine-tuned Bi-Encoder semantic similarity for cross-RPS comparison."""
from __future__ import annotations

import math
import os
from functools import lru_cache
from pathlib import Path
from typing import Any, Callable

from .layer3 import (
    COMPONENTS,
    PAIR_LABELS,
    aggregate,
    classify_similarity,
    plan,
)

DEFAULT_MODEL_PATH = str(Path(__file__).resolve().parents[2] / "models" / "multilingual_e5_base")
DEFAULT_QUERY_PREFIX = "query: "
DEFAULT_SETARA_THRESHOLD = 0.65
DEFAULT_BERKAITAN_THRESHOLD = 0.45
MAX_ITEMS = 500
MAX_TEXT_BYTES = 20_000


@lru_cache(maxsize=2)
def _load_sentence_transformer(model_path: str) -> Any:
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as error:
        raise RuntimeError(
            "Paket 'sentence-transformers' belum terpasang. Jalankan: pip install sentence-transformers"
        ) from error
    resolved = Path(model_path).expanduser()
    if resolved.exists():
        return SentenceTransformer(str(resolved))
    if "/" in model_path and not model_path.startswith(("/", ".", "~")):
        return SentenceTransformer(model_path)
    raise FileNotFoundError(
        f"Folder model lokal tidak ditemukan: {resolved}. "
        "Salin folder hasil fine-tuning (misalnya multilingual_e5_base) ke path tersebut "
        "atau atur environment variable RPS_LOCAL_MODEL_PATH."
    )


def _encode_texts(
    texts: list[str],
    *,
    model_path: str,
    query_prefix: str,
    encoder: Callable[[list[str]], list[list[float]]] | None = None,
) -> list[list[float]]:
    prefixed = [f"{query_prefix}{text}" for text in texts]
    if encoder is not None:
        raw_vectors = encoder(prefixed)
    else:
        model = _load_sentence_transformer(model_path)
        encoded = model.encode(prefixed, normalize_embeddings=True, show_progress_bar=False)
        raw_vectors = encoded.tolist() if hasattr(encoded, "tolist") else [list(v) for v in encoded]

    if not isinstance(raw_vectors, list) or len(raw_vectors) != len(texts):
        raise RuntimeError("Invalid local embedding count")

    vectors: list[list[float]] = []
    for values in raw_vectors:
        vals = list(values)
        if not vals or any(
            isinstance(v, bool) or not isinstance(v, (float, int)) or not math.isfinite(v)
            for v in vals
        ):
            raise RuntimeError("Invalid local embedding vector")
        norm = math.hypot(*vals)
        if not math.isfinite(norm) or norm == 0:
            raise RuntimeError("Invalid local embedding norm")
        vectors.append([float(v) / norm for v in vals])

    if len({len(v) for v in vectors}) != 1:
        raise RuntimeError("Inconsistent local embedding dimensions")
    return vectors


def resolve_model_path(model_path: str | None = None) -> str:
    if model_path and model_path.strip():
        return model_path.strip()
    env_path = os.getenv("RPS_LOCAL_MODEL_PATH", "").strip()
    return env_path or DEFAULT_MODEL_PATH


def compare(
    left: dict[str, Any],
    right: dict[str, Any],
    *,
    model_path: str | None = None,
    query_prefix: str = DEFAULT_QUERY_PREFIX,
    setara_threshold: float = DEFAULT_SETARA_THRESHOLD,
    berkaitan_threshold: float = DEFAULT_BERKAITAN_THRESHOLD,
    encoder: Callable[[list[str]], list[list[float]]] | None = None,
) -> dict[str, Any]:
    """Compare same-type components across two RPS snapshots using a local fine-tuned Bi-Encoder."""
    if not (0.0 <= berkaitan_threshold <= setara_threshold <= 1.0):
        raise ValueError("Thresholds must satisfy 0.0 <= berkaitan_threshold <= setara_threshold <= 1.0")

    preview = plan(left, right)
    items = [
        (side, component, item)
        for component in COMPONENTS
        if preview["items_a"][component] and preview["items_b"][component]
        for side, source in (("a", preview["items_a"]), ("b", preview["items_b"]))
        for item in source[component]
    ]
    if not items:
        raise ValueError("No same-type items to compare")
    if len(items) > MAX_ITEMS or any(
        len(item["text"].encode("utf-8")) > MAX_TEXT_BYTES for _, _, item in items
    ):
        raise ValueError("Embedding request limit exceeded")

    resolved_model = resolve_model_path(model_path)
    vectors = _encode_texts(
        [item["text"] for _, _, item in items],
        model_path=resolved_model,
        query_prefix=query_prefix,
        encoder=encoder,
    )

    groups: dict[str, dict[str, list[tuple[dict[str, str], list[float]]]]] = {
        component: {"a": [], "b": []} for component in COMPONENTS
    }
    for (side, component, item), vector in zip(items, vectors):
        groups[component][side].append((item, vector))

    rows: list[dict[str, Any]] = []
    for component in COMPONENTS:
        for item_a, vec_a in groups[component]["a"]:
            for item_b, vec_b in groups[component]["b"]:
                score = max(0.0, min(1.0, math.fsum(x * y for x, y in zip(vec_a, vec_b))))
                label = classify_similarity(
                    score,
                    setara_threshold=setara_threshold,
                    berkaitan_threshold=berkaitan_threshold,
                )
                rows.append(
                    {
                        "component": component,
                        "left_id": item_a["id"],
                        "right_id": item_b["id"],
                        "left_text": item_a["text"],
                        "right_text": item_b["text"],
                        "cosine_similarity": round(score, 4),
                        "predicted_label": label,
                    }
                )

    rows.sort(key=lambda r: (COMPONENTS.index(r["component"]), -r["cosine_similarity"]))
    summary = aggregate(rows, "predicted_label", PAIR_LABELS)
    return {
        "method": "local_finetuned_bi_encoder",
        "model_path": resolved_model,
        "query_prefix": query_prefix,
        "dimensions": len(vectors[0]),
        "thresholds": {
            "setara": setara_threshold,
            "berkaitan": berkaitan_threshold,
        },
        "summary": summary,
        "pairs": rows,
    }
