"""Decision Store module for DEV ECHO.

Serializes structured decision records into searchable text, generates
embeddings via EmbeddingService, and persists them in ChromaDBManager.
"""

from __future__ import annotations

from typing import Any, Dict, List

from ai_engine.embeddings.embedding_service import EmbeddingService
from ai_engine.vector_store.chroma_manager import ChromaDBManager


class DecisionStore:
    """Persists and manages structured technical decisions in ChromaDB."""

    def __init__(
        self,
        embedding_service: EmbeddingService,
        chroma_manager: ChromaDBManager,
    ) -> None:
        """Initialize DecisionStore with injected dependencies.

        Args:
            embedding_service: Service used to generate decision embeddings.
            chroma_manager: Vector store manager for persistent storage.
        """
        self.embedding_service = embedding_service
        self.chroma_manager = chroma_manager

    @staticmethod
    def format_decision_text(decision: Dict[str, Any]) -> str:
        """Convert a structured decision dictionary into searchable text."""
        alternatives = decision.get("alternatives_considered") or []
        trade_offs = decision.get("trade_offs") or []

        alt_str = ", ".join(str(a) for a in alternatives) if alternatives else "None"
        trade_str = ", ".join(str(t) for t in trade_offs) if trade_offs else "None"

        lines = [
            f"Decision Title: {decision.get('decision_title') or 'N/A'}",
            f"Chosen Technology: {decision.get('chosen_technology') or 'N/A'}",
            f"Alternatives Considered: {alt_str}",
            f"Reason for Selection: {decision.get('reason_for_selection') or 'N/A'}",
            f"Trade-offs: {trade_str}",
            f"Decision Date: {decision.get('decision_date') or 'N/A'}",
            f"Related Project: {decision.get('related_project') or 'N/A'}",
        ]
        return "\n".join(lines)

    def add_decisions(self, decisions: List[Dict[str, Any]]) -> None:
        """Embed and store structured decision records in ChromaDB.

        Args:
            decisions: Non-empty list of decision dicts from DecisionExtractor.

        Raises:
            ValueError: If `decisions` is empty or any record is missing `decision_id`.
            RuntimeError: If embedding generation or ChromaDB storage fails.
        """
        if not isinstance(decisions, list) or len(decisions) == 0:
            raise ValueError("decisions must be a non-empty list.")

        chunks: List[Dict[str, Any]] = []
        texts: List[str] = []

        for decision in decisions:
            if not isinstance(decision, dict):
                raise ValueError("Each decision must be a dictionary.")

            decision_id = decision.get("decision_id")
            if not isinstance(decision_id, str) or not decision_id.strip():
                raise ValueError("Each decision must have a non-empty 'decision_id'.")

            source = decision.get("source") or {}
            if not isinstance(source, dict):
                source = {}

            document_id = str(source.get("document_id") or "unknown_doc")
            filename = str(source.get("filename") or "unknown")
            page_number = source.get("page_number")

            searchable_text = self.format_decision_text(decision)
            metadata: Dict[str, Any] = {
                "decision_id": decision_id,
                "decision_title": str(decision.get("decision_title") or ""),
                "chosen_technology": str(decision.get("chosen_technology") or ""),
                "document_id": document_id,
                "filename": filename,
                "record_type": "decision",
            }
            if page_number is not None:
                metadata["page_number"] = page_number

            texts.append(searchable_text)
            chunks.append(
                {
                    "chunk_id": decision_id,
                    "text": searchable_text,
                    "metadata": metadata,
                }
            )

        try:
            embeddings = self.embedding_service.embed_texts(texts)
        except Exception as exc:
            raise RuntimeError(f"Failed to embed decisions: {exc}") from exc

        try:
            self.chroma_manager.add_chunks(chunks, embeddings)
        except Exception as exc:
            raise RuntimeError(f"Failed to store decisions in ChromaDB: {exc}") from exc

    def delete_decisions_by_document(self, document_id: str) -> None:
        """Delete all decision records associated with a document_id."""
        if not isinstance(document_id, str) or not document_id.strip():
            raise ValueError("document_id must be a non-empty string.")

        try:
            self.chroma_manager.delete_document(document_id)
        except Exception as exc:
            raise RuntimeError(
                f"Failed to delete decisions for document '{document_id}': {exc}"
            ) from exc
