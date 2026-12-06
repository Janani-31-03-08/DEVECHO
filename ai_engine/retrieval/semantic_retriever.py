"""Semantic retrieval engine for DEV ECHO.

Integrates EmbeddingService and ChromaDBManager to perform semantic search
over indexed engineering knowledge chunks.
"""

from __future__ import annotations

from typing import Any, Dict, List

from ai_engine.embeddings.embedding_service import EmbeddingService
from ai_engine.vector_store.chroma_manager import ChromaDBManager


class SemanticRetriever:
    """Retrieves semantically relevant document chunks from ChromaDB."""

    def __init__(
        self,
        embedding_service: EmbeddingService,
        chroma_manager: ChromaDBManager,
    ) -> None:
        """Initialize the retriever with injected dependencies.

        Args:
            embedding_service: Service used to embed user queries.
            chroma_manager: Vector store manager used for similarity search.
        """
        self.embedding_service = embedding_service
        self.chroma_manager = chroma_manager

    def search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Search for the most relevant document chunks for a query.

        Args:
            query: Natural-language search query.
            top_k: Maximum number of results to return (must be > 0).

        Returns:
            List of result dictionaries containing `document_id`, `chunk_id`,
            `text`, `category`, `filename`, `distance`, and `metadata`.

        Raises:
            ValueError: If `query` is empty/invalid or `top_k <= 0`.
            RuntimeError: If embedding generation or vector search fails.
        """
        if not isinstance(query, str) or not query.strip():
            raise ValueError("query must be a non-empty string.")
        if not isinstance(top_k, int) or isinstance(top_k, bool) or top_k <= 0:
            raise ValueError("top_k must be a positive integer.")

        try:
            query_embedding = self.embedding_service.embed_text(query)
        except Exception as exc:
            raise RuntimeError(f"Failed to embed query: {exc}") from exc

        try:
            raw_results = self.chroma_manager.search(
                query_embedding=query_embedding,
                top_k=top_k,
            )
        except Exception as exc:
            raise RuntimeError(f"Failed to search vector store: {exc}") from exc

        formatted_results: List[Dict[str, Any]] = []
        for item in raw_results:
            meta = dict(item.get("metadata") or {})
            formatted_results.append(
                {
                    "document_id": meta.get("document_id"),
                    "chunk_id": meta.get("chunk_id"),
                    "text": item.get("text", ""),
                    "category": meta.get("category"),
                    "filename": meta.get("filename"),
                    "distance": item.get("distance"),
                    "metadata": meta,
                }
            )

        return formatted_results
