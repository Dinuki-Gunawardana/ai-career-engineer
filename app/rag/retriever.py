"""Semantic retrieval component for querying the career knowledge base."""

from app.rag.embeddings import EmbeddingProvider
from app.rag.models import RetrievedChunk
from app.rag.vector_store import VectorStore


class KnowledgeRetriever:
    """Retrieves relevant knowledge chunks for a natural-language query."""

    def __init__(
        self,
        embedding_provider: EmbeddingProvider,
        vector_store: VectorStore,
    ) -> None:
        self._embedding_provider = embedding_provider
        self._vector_store = vector_store

    def retrieve(
        self,
        query: str,
        *,
        top_k: int = 3,
        min_score: float = 0.2,
    ) -> list[RetrievedChunk]:
        """Embed the query and return top_k relevant chunks above min_score."""
        cleaned_query = query.strip()
        if not cleaned_query:
            raise ValueError("Query must not be empty.")

        query_vector = self._embedding_provider.embed_text(cleaned_query)
        return self._vector_store.search(
            query_vector,
            top_k=top_k,
            min_score=min_score,
        )
