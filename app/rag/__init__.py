"""Modular embeddings, vector storage, knowledge ingestion, and RAG pipeline."""

from app.rag.embeddings import (
    DEFAULT_EMBEDDING_MODEL,
    EmbeddingProvider,
    GeminiEmbeddingProvider,
)
from app.rag.exceptions import EmbeddingError, RAGError, VectorStoreError
from app.rag.ingestion import chunk_text, ingest_documents, ingest_file
from app.rag.models import (
    KnowledgeDocument,
    RAGAnswer,
    RetrievedChunk,
    VectorRecord,
)
from app.rag.pipeline import RAGPipeline
from app.rag.retriever import KnowledgeRetriever
from app.rag.vector_store import InMemoryVectorStore, VectorStore, cosine_similarity

__all__ = [
    "DEFAULT_EMBEDDING_MODEL",
    "EmbeddingError",
    "EmbeddingProvider",
    "GeminiEmbeddingProvider",
    "InMemoryVectorStore",
    "KnowledgeDocument",
    "KnowledgeRetriever",
    "RAGAnswer",
    "RAGError",
    "RAGPipeline",
    "RetrievedChunk",
    "VectorRecord",
    "VectorStore",
    "VectorStoreError",
    "chunk_text",
    "cosine_similarity",
    "ingest_documents",
    "ingest_file",
]
