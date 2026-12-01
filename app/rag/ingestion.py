"""Knowledge ingestion pipeline for chunking, embedding, and indexing documents."""

from collections.abc import Iterable
from pathlib import Path

from app.parsers import parse_document
from app.rag.embeddings import EmbeddingProvider
from app.rag.models import KnowledgeDocument, VectorRecord
from app.rag.vector_store import VectorStore


def chunk_text(
    text: str,
    *,
    chunk_size: int = 500,
    overlap: int = 50,
) -> list[str]:
    """Split text into overlapping chunks while preserving word boundaries where possible."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive.")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be >= 0 and < chunk_size.")

    cleaned = " ".join(text.split())
    if not cleaned:
        return []
    if len(cleaned) <= chunk_size:
        return [cleaned]

    chunks: list[str] = []
    start = 0
    while start < len(cleaned):
        end = min(start + chunk_size, len(cleaned))
        if end < len(cleaned):
            split_at = cleaned.rfind(" ", start, end)
            if split_at > start:
                end = split_at

        chunk = cleaned[start:end].strip()
        if chunk:
            chunks.append(chunk)

        if end >= len(cleaned):
            break
        start = max(end - overlap, start + 1)

    return chunks


def ingest_documents(
    documents: Iterable[KnowledgeDocument],
    embedding_provider: EmbeddingProvider,
    vector_store: VectorStore,
    *,
    chunk_size: int = 500,
    overlap: int = 50,
) -> int:
    """Chunk, embed, and store KnowledgeDocuments while preserving source metadata."""
    chunk_docs: list[KnowledgeDocument] = []
    for doc in documents:
        pieces = chunk_text(doc.text, chunk_size=chunk_size, overlap=overlap)
        for idx, piece in enumerate(pieces):
            chunk_metadata = dict(doc.metadata)
            chunk_metadata["parent_doc_id"] = doc.doc_id
            chunk_metadata["chunk_index"] = str(idx)
            chunk_docs.append(
                KnowledgeDocument(
                    doc_id=f"{doc.doc_id}::chunk_{idx}",
                    text=piece,
                    source=doc.source,
                    title=doc.title,
                    category=doc.category,
                    metadata=chunk_metadata,
                )
            )

    if not chunk_docs:
        return 0

    embeddings = embedding_provider.embed_texts([doc.text for doc in chunk_docs])
    records = [
        VectorRecord(document=doc, embedding=vec)
        for doc, vec in zip(chunk_docs, embeddings)
    ]
    vector_store.add(records)
    return len(records)


def ingest_file(
    file_path: str | Path,
    embedding_provider: EmbeddingProvider,
    vector_store: VectorStore,
    *,
    source: str | None = None,
    title: str | None = None,
    category: str | None = None,
    chunk_size: int = 500,
    overlap: int = 50,
) -> int:
    """Parse a PDF, DOCX, or TXT file and ingest it into the vector store."""
    path = Path(file_path)
    parsed = parse_document(path)
    doc = KnowledgeDocument(
        doc_id=path.stem,
        text=parsed.text,
        source=source or str(path),
        title=title or path.name,
        category=category,
    )
    return ingest_documents(
        [doc],
        embedding_provider,
        vector_store,
        chunk_size=chunk_size,
        overlap=overlap,
    )
