"""Decision Retriever module for DEV ECHO.

Retrieves historical technical decisions via SemanticRetriever (filtered by
record_type="decision") and generates grounded answers using AdaptionClient.
"""

from __future__ import annotations

from typing import Any, Dict, List

from ai_engine.generation.adaption_client import AdaptionClient
from ai_engine.retrieval.semantic_retriever import SemanticRetriever

INSUFFICIENT_DECISION_CONTEXT = (
    "Insufficient information in the available technical decision records."
)


class DecisionRetriever:
    """Retrieves and answers questions about historical technical decisions."""

    def __init__(
        self,
        retriever: SemanticRetriever,
        llm_client: AdaptionClient,
    ) -> None:
        """Initialize DecisionRetriever with injected dependencies.

        Args:
            retriever: SemanticRetriever instance for vector search.
            llm_client: AdaptionClient instance for grounded answer generation.
        """
        self.retriever = retriever
        self.llm_client = llm_client

    def retrieve_decisions(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Retrieve relevant decision records filtered by record_type='decision'."""
        if not isinstance(query, str) or not query.strip():
            raise ValueError("query must be a non-empty string.")
        if not isinstance(top_k, int) or isinstance(top_k, bool) or top_k <= 0:
            raise ValueError("top_k must be a positive integer.")

        try:
            results = self.retriever.search(query=query, top_k=top_k)
        except Exception as exc:
            raise RuntimeError(f"Failed to retrieve decisions: {exc}") from exc

        return [
            item
            for item in results
            if (item.get("metadata") or {}).get("record_type") == "decision"
        ]

    @staticmethod
    def _build_sources(decisions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Extract citation metadata from retrieved decision records."""
        sources: List[Dict[str, Any]] = []
        for item in decisions:
            meta = item.get("metadata") or {}
            sources.append(
                {
                    "decision_id": meta.get("decision_id"),
                    "document_id": item.get("document_id") or meta.get("document_id"),
                    "filename": item.get("filename") or meta.get("filename"),
                    "page_number": meta.get("page_number"),
                    "distance": item.get("distance"),
                }
            )
        return sources

    @staticmethod
    def _build_prompt(query: str, decisions: List[Dict[str, Any]]) -> str:
        """Build a strictly grounded prompt for decision Q&A."""
        blocks: List[str] = []
        for idx, item in enumerate(decisions, start=1):
            meta = item.get("metadata") or {}
            filename = item.get("filename") or meta.get("filename") or "unknown"
            doc_id = item.get("document_id") or meta.get("document_id") or "unknown"
            page = meta.get("page_number")
            page_str = f", page={page}" if page is not None else ""
            blocks.append(
                f"[Decision {idx}: filename={filename}, document_id={doc_id}{page_str}]\n"
                f"{item.get('text', '')}"
            )

        context = "\n\n".join(blocks)
        return (
            "You are DEV ECHO's Decision Memory assistant.\n"
            "Answer the user's question STRICTLY using the retrieved technical decision records.\n"
            "Never invent decisions, alternatives, trade-offs, or citations.\n"
            "Include source filename, document_id, and page number when available.\n"
            f'If the records do not contain enough information, respond exactly with:\n"{INSUFFICIENT_DECISION_CONTEXT}"\n\n'
            f"Decision Records:\n{context}\n\n"
            f"Question: {query}\n\n"
            "Answer:"
        )

    def answer_decision_query(self, query: str, top_k: int = 5) -> Dict[str, Any]:
        """Retrieve relevant decisions and generate a grounded answer."""
        decisions = self.retrieve_decisions(query=query, top_k=top_k)
        if not decisions:
            return {
                "answer": INSUFFICIENT_DECISION_CONTEXT,
                "sources": [],
                "decisions": [],
                "status": "insufficient_context",
            }

        sources = self._build_sources(decisions)
        prompt = self._build_prompt(query, decisions)

        try:
            answer_text = self.llm_client.generate_content(prompt)
        except Exception as exc:
            raise RuntimeError(f"Failed to generate decision answer: {exc}") from exc

        if (
            not answer_text
            or INSUFFICIENT_DECISION_CONTEXT.lower() in answer_text.lower()
        ):
            return {
                "answer": INSUFFICIENT_DECISION_CONTEXT,
                "sources": sources,
                "decisions": decisions,
                "status": "insufficient_context",
            }

        return {
            "answer": answer_text,
            "sources": sources,
            "decisions": decisions,
            "status": "success",
        }
