"""Embeddings: turn text into 384-number "meaning codes" (spec 001, section 3; ADR-001).

The rest of the app only knows the `Embedder` interface. Which model sits behind it
is a detail of this file, so the model can be swapped without touching other code.
"""

from functools import lru_cache
from typing import Protocol

from app.core.config import get_settings


class Embedder(Protocol):
    """What any embedding model must offer to the rest of FinSight."""

    dimension: int

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Embed chunks of text that will be stored (no prefix)."""
        ...

    def embed_query(self, text: str) -> list[float]:
        """Embed a user's question (with the model's query prefix if it needs one)."""
        ...


class BgeEmbedder:
    """bge-small-en-v1.5 running locally on the CPU through sentence-transformers."""

    def __init__(self, model_name: str, query_prefix: str = "") -> None:
        # Imported here, not at the top of the file: loading PyTorch takes seconds,
        # and modules that only need the Embedder interface should not pay for it.
        from sentence_transformers import SentenceTransformer

        # First run downloads the model (~130 MB) into the Hugging Face cache; later runs load it from disk.
        self._model = SentenceTransformer(model_name, device="cpu")
        self._query_prefix = query_prefix
        self.dimension: int = self._model.get_embedding_dimension()

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        # normalize_embeddings=True scales every vector to length 1,
        # so cosine similarity becomes a simple dot product.
        vectors = self._model.encode(texts, normalize_embeddings=True, batch_size=32)
        return vectors.tolist()

    def embed_query(self, text: str) -> list[float]:
        vector = self._model.encode(self._query_prefix + text, normalize_embeddings=True)
        return vector.tolist()


@lru_cache
def get_embedder() -> Embedder:
    """Load the model once per process and reuse it (loading takes a few seconds)."""
    settings = get_settings()
    return BgeEmbedder(settings.embedding_model, settings.embedding_query_prefix)


def cosine_similarity(a: list[float], b: list[float]) -> float:
    """For normalised vectors, cosine similarity is just the dot product."""
    return sum(x * y for x, y in zip(a, b, strict=True))
