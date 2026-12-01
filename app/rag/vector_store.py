"""Lightweight local vector store with cosine similarity and JSON persistence."""

from collections.abc import Iterable
import json
import math
from pathlib import Path
from typing import Protocol

from app.rag.exceptions import VectorStoreError
from app.rag.models import RetrievedChunk, VectorRecord


def cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    """Compute cosine similarity between two equal-length vectors."""
    if len(vec_a) != len(vec_b):
        raise VectorStoreError(
            f"Vector dimension mismatch: {len(vec_a)} != {len(vec_b)}."
        )
    if not vec_a:
        raise VectorStoreError("Vectors must not be empty.")

    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


class VectorStore(Protocol):
    """Interface for storing and searching embedded knowledge documents."""

    def add(self, records: Iterable[VectorRecord]) -> None:
        """Store vector records."""
        ...

    def search(
        self,
        query_embedding: list[float],
        *,
        top_k: int = 3,
        min_score: float = 0.0,
    ) -> list[RetrievedChunk]:
        """Return up to top_k records above min_score ordered by descending similarity."""
        ...

    def count(self) -> int:
        """Return the number of stored records."""
        ...


class InMemoryVectorStore:
    """In-memory vector store suitable for local development and testing."""

    def __init__(self) -> None:
        self._records: list[VectorRecord] = []
        self._dimension: int | None = None

    def count(self) -> int:
        """Return the number of stored vector records."""
        return len(self._records)

    def add(self, records: Iterable[VectorRecord]) -> None:
        """Add validated vector records to the store."""
        for record in records:
            dim = len(record.embedding)
            if dim == 0:
                raise VectorStoreError("Cannot store an empty embedding vector.")
            if self._dimension is None:
                self._dimension = dim
            elif dim != self._dimension:
                raise VectorStoreError(
                    f"Embedding dimension mismatch: expected {self._dimension}, got {dim}."
                )
            self._records.append(record)

    def search(
        self,
        query_embedding: list[float],
        *,
        top_k: int = 3,
        min_score: float = 0.0,
    ) -> list[RetrievedChunk]:
        """Search stored records by cosine similarity."""
        if top_k <= 0:
            raise ValueError("top_k must be positive.")
        if not self._records:
            return []

        scored: list[RetrievedChunk] = []
        for record in self._records:
            score = cosine_similarity(query_embedding, record.embedding)
            if score >= min_score:
                scored.append(RetrievedChunk(document=record.document, score=round(score, 6)))

        scored.sort(key=lambda item: item.score, reverse=True)
        return scored[:top_k]

    def save(self, file_path: str | Path) -> None:
        """Persist stored vector records to a JSON file."""
        path = Path(file_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = [record.model_dump(mode="json") for record in self._records]
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    @classmethod
    def load(cls, file_path: str | Path) -> "InMemoryVectorStore":
        """Load vector records from a JSON file."""
        path = Path(file_path)
        raw = json.loads(path.read_text(encoding="utf-8"))
        store = cls()
        store.add(VectorRecord.model_validate(item) for item in raw)
        return store
