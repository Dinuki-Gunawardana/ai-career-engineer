"""Pydantic models for knowledge documents, vector records, and RAG outputs."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

NonEmptyStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class KnowledgeDocument(BaseModel):
    """A unit of career knowledge with traceable source metadata."""

    model_config = ConfigDict(frozen=True, str_strip_whitespace=True)

    doc_id: NonEmptyStr
    text: NonEmptyStr
    source: NonEmptyStr
    title: NonEmptyStr | None = None
    category: NonEmptyStr | None = None
    metadata: dict[str, str] = Field(default_factory=dict)


class VectorRecord(BaseModel):
    """A stored knowledge document paired with its embedding vector."""

    model_config = ConfigDict(frozen=True)

    document: KnowledgeDocument
    embedding: list[float]


class RetrievedChunk(BaseModel):
    """A retrieved knowledge document paired with its similarity score."""

    model_config = ConfigDict(frozen=True)

    document: KnowledgeDocument
    score: float


class RAGAnswer(BaseModel):
    """Grounded answer produced by the RAG pipeline."""

    model_config = ConfigDict(frozen=True)

    query: NonEmptyStr
    answer: str
    retrieved_chunks: list[RetrievedChunk]
    sources: list[str]
    has_sufficient_context: bool
