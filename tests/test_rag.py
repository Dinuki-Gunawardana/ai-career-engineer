"""Mocked unit tests for embeddings, vector store, ingestion, retrieval, and RAG."""

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from app.llm import LLMRequestError
from app.rag import (
    EmbeddingError,
    GeminiEmbeddingProvider,
    InMemoryVectorStore,
    KnowledgeDocument,
    KnowledgeRetriever,
    RAGError,
    RAGPipeline,
    VectorRecord,
    VectorStoreError,
    chunk_text,
    cosine_similarity,
    ingest_documents,
    ingest_file,
)


class _FakeEmbeddingProvider:
    """Deterministic keyword-based embedding provider for offline tests."""

    def embed_text(self, text: str) -> list[float]:
        return self.embed_texts([text])[0]

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for text in texts:
            lowered = text.lower()
            vectors.append(
                [
                    1.0 if "python" in lowered or "fastapi" in lowered else 0.0,
                    1.0 if "docker" in lowered or "kubernetes" in lowered else 0.0,
                    1.0 if "interview" in lowered or "system design" in lowered else 0.0,
                ]
            )
        return vectors


def test_gemini_embedding_provider_with_mock_sdk() -> None:
    """Call models.embed_content and return float vectors."""
    mock_sdk = MagicMock()
    mock_sdk.models.embed_content.return_value = SimpleNamespace(
        embeddings=[SimpleNamespace(values=[0.1, 0.2, 0.3])]
    )

    provider = GeminiEmbeddingProvider(sdk_client=mock_sdk)
    vector = provider.embed_text("  Python backend development  ")

    assert vector == [0.1, 0.2, 0.3]
    mock_sdk.models.embed_content.assert_called_once_with(
        model="gemini-embedding-001",
        contents=["Python backend development"],
    )


def test_gemini_embedding_provider_rejects_empty_text() -> None:
    """Reject blank input before calling the SDK."""
    provider = GeminiEmbeddingProvider(sdk_client=MagicMock())
    with pytest.raises(ValueError, match="must not be empty"):
        provider.embed_text("   ")


def test_gemini_embedding_provider_wraps_sdk_errors() -> None:
    """Wrap SDK exceptions into EmbeddingError."""
    mock_sdk = MagicMock()
    mock_sdk.models.embed_content.side_effect = RuntimeError("network error")

    provider = GeminiEmbeddingProvider(sdk_client=mock_sdk)
    with pytest.raises(EmbeddingError, match="Failed to generate embeddings"):
        provider.embed_texts(["hello"])


def test_cosine_similarity_and_vector_store_search(tmp_path: Path) -> None:
    """Compute cosine similarity, rank results, and persist/load JSON."""
    assert cosine_similarity([1.0, 0.0], [1.0, 0.0]) == pytest.approx(1.0)
    assert cosine_similarity([1.0, 0.0], [0.0, 1.0]) == pytest.approx(0.0)

    store = InMemoryVectorStore()
    doc1 = KnowledgeDocument(doc_id="d1", text="Python FastAPI guide", source="guides/python.md")
    doc2 = KnowledgeDocument(doc_id="d2", text="Docker setup", source="guides/docker.md")
    store.add(
        [
            VectorRecord(document=doc1, embedding=[1.0, 0.0]),
            VectorRecord(document=doc2, embedding=[0.0, 1.0]),
        ]
    )

    results = store.search([1.0, 0.0], top_k=2, min_score=0.5)
    assert len(results) == 1
    assert results[0].document.doc_id == "d1"
    assert results[0].score == pytest.approx(1.0)

    persisted = tmp_path / "vectors.json"
    store.save(persisted)
    reloaded = InMemoryVectorStore.load(persisted)
    assert reloaded.count() == 2


def test_vector_store_rejects_dimension_mismatch() -> None:
    """Reject records whose embedding dimensions differ from the store."""
    store = InMemoryVectorStore()
    doc = KnowledgeDocument(doc_id="d1", text="Sample", source="sample.txt")
    store.add([VectorRecord(document=doc, embedding=[1.0, 0.0])])

    with pytest.raises(VectorStoreError, match="dimension mismatch"):
        store.add([VectorRecord(document=doc, embedding=[1.0, 0.0, 0.0])])


def test_chunk_text_and_ingest_documents_preserves_metadata() -> None:
    """Split long text into overlapping chunks and preserve source metadata."""
    chunks = chunk_text("word " * 40, chunk_size=50, overlap=10)
    assert len(chunks) > 1

    store = InMemoryVectorStore()
    provider = _FakeEmbeddingProvider()
    doc = KnowledgeDocument(
        doc_id="backend_guide",
        text="Python and FastAPI are great for backend APIs. " * 3,
        source="docs/backend.md",
        title="Backend Guide",
        category="backend",
    )

    count = ingest_documents([doc], provider, store, chunk_size=80, overlap=10)

    assert count == store.count()
    assert count >= 2
    results = store.search(provider.embed_text("Python FastAPI"), top_k=1, min_score=0.1)
    assert results[0].document.source == "docs/backend.md"
    assert results[0].document.metadata["parent_doc_id"] == "backend_guide"


def test_ingest_file_reuses_document_parser(tmp_path: Path) -> None:
    """Parse a text file via app.parsers and ingest chunks into vector store."""
    guide = tmp_path / "k8s_notes.txt"
    guide.write_text("Kubernetes and Docker container orchestration notes.", encoding="utf-8")

    store = InMemoryVectorStore()
    provider = _FakeEmbeddingProvider()
    count = ingest_file(guide, provider, store, category="devops")

    assert count == 1
    results = store.search(provider.embed_text("Docker"), top_k=1, min_score=0.1)
    assert results[0].document.category == "devops"
    assert results[0].document.title == "k8s_notes.txt"


def test_rag_pipeline_answers_grounded_in_retrieved_context() -> None:
    """Retrieve matching knowledge and generate a source-cited answer."""
    store = InMemoryVectorStore()
    provider = _FakeEmbeddingProvider()
    ingest_documents(
        [
            KnowledgeDocument(
                doc_id="py_doc",
                text="Use Pydantic v2 and FastAPI for typed Python backend APIs.",
                source="knowledge/python_stack.md",
            ),
            KnowledgeDocument(
                doc_id="sys_doc",
                text="System design interviews test scalability and caching.",
                source="knowledge/interviews.md",
            ),
        ],
        provider,
        store,
    )

    retriever = KnowledgeRetriever(provider, store)
    mock_llm = MagicMock()
    mock_llm.generate_text.return_value = (
        "Use Pydantic v2 and FastAPI [Source: knowledge/python_stack.md]."
    )

    pipeline = RAGPipeline(retriever, mock_llm)
    answer = pipeline.answer("What should I use for Python APIs?", top_k=2, min_score=0.5)

    assert answer.has_sufficient_context is True
    assert answer.sources == ["knowledge/python_stack.md"]
    assert len(answer.retrieved_chunks) == 1
    sent_prompt = mock_llm.generate_text.call_args.args[0]
    assert "knowledge/python_stack.md" in sent_prompt


def test_rag_pipeline_handles_no_relevant_context_without_calling_llm() -> None:
    """Return insufficient-context response when no chunks exceed min_score."""
    store = InMemoryVectorStore()
    provider = _FakeEmbeddingProvider()
    ingest_documents(
        [
            KnowledgeDocument(
                doc_id="py_doc",
                text="Python and FastAPI notes.",
                source="knowledge/python.md",
            )
        ],
        provider,
        store,
    )

    retriever = KnowledgeRetriever(provider, store)
    mock_llm = MagicMock()
    pipeline = RAGPipeline(retriever, mock_llm)

    answer = pipeline.answer("How do I configure Kubernetes?", top_k=2, min_score=0.5)

    assert answer.has_sufficient_context is False
    assert answer.retrieved_chunks == []
    assert answer.sources == []
    assert "could not find relevant information" in answer.answer.lower()
    mock_llm.generate_text.assert_not_called()


def test_rag_pipeline_wraps_llm_errors() -> None:
    """Wrap LLM failures into RAGError."""
    store = InMemoryVectorStore()
    provider = _FakeEmbeddingProvider()
    ingest_documents(
        [KnowledgeDocument(doc_id="py_doc", text="Python APIs.", source="knowledge/py.md")],
        provider,
        store,
    )

    retriever = KnowledgeRetriever(provider, store)
    mock_llm = MagicMock()
    mock_llm.generate_text.side_effect = LLMRequestError("Gemini API error (HTTP 503)")

    pipeline = RAGPipeline(retriever, mock_llm)
    with pytest.raises(RAGError, match="HTTP 503"):
        pipeline.answer("Python APIs?", min_score=0.1)
