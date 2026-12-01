"""Exceptions for embeddings, vector storage, and RAG."""


class RAGError(Exception):
    """Base exception for RAG pipeline errors."""


class EmbeddingError(RAGError):
    """Raised when text embedding generation fails."""


class VectorStoreError(RAGError):
    """Raised when vector storage or similarity search fails."""
