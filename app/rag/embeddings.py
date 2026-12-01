"""Modular embedding provider interface and Gemini implementation."""

from typing import Any, Protocol

from google import genai

from app.llm.config import GeminiConfig
from app.rag.exceptions import EmbeddingError

DEFAULT_EMBEDDING_MODEL = "gemini-embedding-001"


class EmbeddingProvider(Protocol):
    """Provider-agnostic interface for generating vector embeddings."""

    def embed_text(self, text: str) -> list[float]:
        """Convert a single text string into an embedding vector."""
        ...

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Convert a batch of text strings into embedding vectors."""
        ...


class GeminiEmbeddingProvider:
    """Embedding provider backed by Google GenAI SDK embed_content."""

    def __init__(
        self,
        config: GeminiConfig | None = None,
        *,
        model: str = DEFAULT_EMBEDDING_MODEL,
        sdk_client: Any | None = None,
    ) -> None:
        if sdk_client is None and config is None:
            raise EmbeddingError("Either config or sdk_client must be provided.")
        self._model = model
        self._client = (
            sdk_client
            if sdk_client is not None
            else genai.Client(api_key=config.api_key)  # type: ignore[union-attr]
        )

    @property
    def model(self) -> str:
        """Return the embedding model identifier."""
        return self._model

    def embed_text(self, text: str) -> list[float]:
        """Embed a single non-empty text string."""
        cleaned = text.strip()
        if not cleaned:
            raise ValueError("Text to embed must not be empty.")
        return self.embed_texts([cleaned])[0]

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Embed a batch of non-empty text strings."""
        cleaned = [item.strip() for item in texts]
        if not cleaned or any(not item for item in cleaned):
            raise ValueError("All texts to embed must be non-empty.")

        try:
            response = self._client.models.embed_content(
                model=self._model,
                contents=cleaned,
            )
        except Exception as exc:
            raise EmbeddingError(
                f"Failed to generate embeddings: {type(exc).__name__}"
            ) from exc

        embeddings = getattr(response, "embeddings", None) or []
        if len(embeddings) != len(cleaned):
            raise EmbeddingError(
                f"Expected {len(cleaned)} embeddings, received {len(embeddings)}."
            )

        vectors: list[list[float]] = []
        for item in embeddings:
            values = getattr(item, "values", None)
            if not values:
                raise EmbeddingError("Embedding response contained an empty vector.")
            vectors.append(list(values))
        return vectors
