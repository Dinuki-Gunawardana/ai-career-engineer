"""Retrieval-Augmented Generation (RAG) answer generation pipeline."""

from app.llm import LLMClient, LLMError
from app.rag.exceptions import RAGError
from app.rag.models import RAGAnswer, RetrievedChunk
from app.rag.retriever import KnowledgeRetriever

_NO_CONTEXT_ANSWER = (
    "I could not find relevant information in the knowledge base to answer this question."
)

_RAG_PROMPT_TEMPLATE = (
    "Answer the user's question using ONLY the retrieved knowledge context below. "
    "Cite the source names in your answer. "
    "If the context does not contain enough information, state that clearly.\n\n"
    "RETRIEVED CONTEXT:\n{context}\n\n"
    "QUESTION:\n{query}"
)


def _format_context(chunks: list[RetrievedChunk]) -> str:
    sections: list[str] = []
    for idx, chunk in enumerate(chunks, start=1):
        sections.append(
            f"[{idx}] Source: {chunk.document.source} (score: {chunk.score})\n"
            f"{chunk.document.text}"
        )
    return "\n\n".join(sections)


def _unique_sources(chunks: list[RetrievedChunk]) -> list[str]:
    seen: set[str] = set()
    sources: list[str] = []
    for chunk in chunks:
        if chunk.document.source not in seen:
            seen.add(chunk.document.source)
            sources.append(chunk.document.source)
    return sources


class RAGPipeline:
    """Coordinates semantic retrieval and grounded answer generation."""

    def __init__(
        self,
        retriever: KnowledgeRetriever,
        llm_client: LLMClient,
    ) -> None:
        self._retriever = retriever
        self._llm_client = llm_client

    def answer(
        self,
        query: str,
        *,
        top_k: int = 3,
        min_score: float = 0.2,
    ) -> RAGAnswer:
        """Retrieve relevant context and generate a grounded answer."""
        cleaned_query = query.strip()
        if not cleaned_query:
            raise ValueError("Query must not be empty.")

        chunks = self._retriever.retrieve(
            cleaned_query,
            top_k=top_k,
            min_score=min_score,
        )
        if not chunks:
            return RAGAnswer(
                query=cleaned_query,
                answer=_NO_CONTEXT_ANSWER,
                retrieved_chunks=[],
                sources=[],
                has_sufficient_context=False,
            )

        prompt = _RAG_PROMPT_TEMPLATE.format(
            context=_format_context(chunks),
            query=cleaned_query,
        )
        try:
            generated = self._llm_client.generate_text(prompt)
        except LLMError as exc:
            raise RAGError(f"Failed to generate RAG answer: {exc}") from exc

        return RAGAnswer(
            query=cleaned_query,
            answer=generated.strip() or _NO_CONTEXT_ANSWER,
            retrieved_chunks=chunks,
            sources=_unique_sources(chunks),
            has_sufficient_context=True,
        )
