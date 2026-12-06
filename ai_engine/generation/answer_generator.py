"""RAG Answer Generation module for DEV ECHO.

Retrieves relevant engineering context via SemanticRetriever and generates
strictly grounded answers using GeminiClient.
"""

from __future__ import annotations

from typing import Any, Dict, List

from ai_engine.generation.adaption_client import AdaptionClient
from ai_engine.retrieval.semantic_retriever import SemanticRetriever

INSUFFICIENT_CONTEXT_MESSAGE = (
    "Insufficient information in the available engineering documents."
)


class AnswerGenerator:
    """Generates grounded answers from retrieved engineering documents."""

    def __init__(
        self,
        retriever: SemanticRetriever,
        llm_client: AdaptionClient,
    ) -> None:
        """Initialize AnswerGenerator with injected dependencies.

        Args:
            retriever: SemanticRetriever instance for context lookup.
            llm_client: AdaptionClient instance for answer generation.
        """
        self.retriever = retriever
        self.llm_client = llm_client

    @staticmethod
    def _build_sources(retrieved_chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Extract citation metadata from retrieved chunks."""
        sources: List[Dict[str, Any]] = []
        for chunk in retrieved_chunks:
            meta = chunk.get("metadata") or {}
            sources.append(
                {
                    "document_id": chunk.get("document_id"),
                    "filename": chunk.get("filename") or meta.get("filename"),
                    "page_number": meta.get("page_number"),
                    "chunk_id": chunk.get("chunk_id"),
                    "category": chunk.get("category"),
                    "distance": chunk.get("distance"),
                }
            )
        return sources

    @staticmethod
    def _build_prompt(query: str, retrieved_chunks: List[Dict[str, Any]]) -> str:
        """Build a strictly grounded RAG prompt."""
        context_blocks: List[str] = []
        for idx, chunk in enumerate(retrieved_chunks, start=1):
            meta = chunk.get("metadata") or {}
            filename = chunk.get("filename") or meta.get("filename") or "unknown"
            doc_id = chunk.get("document_id") or "unknown"
            page_num = meta.get("page_number")
            page_str = f", page={page_num}" if page_num is not None else ""
            header = f"[Source {idx}: filename={filename}, document_id={doc_id}{page_str}]"
            context_blocks.append(f"{header}\n{chunk.get('text', '')}")

        context_text = "\n\n".join(context_blocks)
        return (
            "You are DEV ECHO, an engineering knowledge assistant.\n"
            "Answer the user's question STRICTLY using the provided engineering context.\n"
            "Do NOT invent solutions, citations, or technical facts.\n"
            "Include source filename, document_id, and page number when available.\n"
            f'If the context does not contain enough information, respond exactly with:\n"{INSUFFICIENT_CONTEXT_MESSAGE}"\n\n'
            f"Context:\n{context_text}\n\n"
            f"Question: {query}\n\n"
            "Answer:"
        )

    def generate_answer(self, query: str, top_k: int = 5) -> Dict[str, Any]:
        """Retrieve context and generate a grounded answer.

        Args:
            query: User's engineering question.
            top_k: Number of chunks to retrieve.

        Returns:
            Dictionary with `answer`, `sources`, and `status`.

        Raises:
            ValueError: If `query` is empty or invalid.
            RuntimeError: If retrieval or Gemini generation fails.
        """
        if not isinstance(query, str) or not query.strip():
            raise ValueError("query must be a non-empty string.")

        try:
            retrieved = self.retriever.search(query=query, top_k=top_k)
        except Exception as exc:
            raise RuntimeError(f"Failed to retrieve context: {exc}") from exc

        if not retrieved:
            return {
                "answer": INSUFFICIENT_CONTEXT_MESSAGE,
                "sources": [],
                "status": "insufficient_context",
            }

        sources = self._build_sources(retrieved)
        prompt = self._build_prompt(query, retrieved)

        try:
            answer_text = self.llm_client.generate_content(prompt)
        except Exception as exc:
            raise RuntimeError(f"Failed to generate answer: {exc}") from exc

        if (
            not answer_text
            or INSUFFICIENT_CONTEXT_MESSAGE.lower() in answer_text.lower()
        ):
            return {
                "answer": INSUFFICIENT_CONTEXT_MESSAGE,
                "sources": sources,
                "status": "insufficient_context",
            }

        return {
            "answer": answer_text,
            "sources": sources,
            "status": "success",
        }
