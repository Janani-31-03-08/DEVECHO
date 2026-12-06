"""Compatibility Store module for DEV ECHO.

Serializes structured compatibility records into searchable text, generates
embeddings via EmbeddingService, and persists them in ChromaDBManager.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List

from ai_engine.embeddings.embedding_service import EmbeddingService
from ai_engine.vector_store.chroma_manager import ChromaDBManager


class CompatibilityStore:
    """Persists and manages technology compatibility records in ChromaDB."""

    def __init__(
        self,
        embedding_service: EmbeddingService,
        chroma_manager: ChromaDBManager,
    ) -> None:
        """Initialize CompatibilityStore with injected dependencies.

        Args:
            embedding_service: Service used to generate compatibility embeddings.
            chroma_manager: Vector store manager for persistent storage.
        """
        self.embedding_service = embedding_service
        self.chroma_manager = chroma_manager

    @staticmethod
    def _slugify(value: str) -> str:
        """Convert a string into a stable lowercase identifier segment."""
        cleaned = re.sub(r"[^a-zA-Z0-9]+", "_", value.strip().lower()).strip("_")
        return cleaned or "unknown"

    @staticmethod
    def format_compatibility_text(record: Dict[str, Any]) -> str:
        """Convert a structured compatibility record into searchable text."""
        deps = ", ".join(str(x) for x in (record.get("dependencies") or [])) or "None"
        constraints = (
            ", ".join(str(x) for x in (record.get("compatibility_constraints") or []))
            or "None"
        )
        issues = ", ".join(str(x) for x in (record.get("known_issues") or [])) or "None"
        fixes = ", ".join(str(x) for x in (record.get("known_fixes") or [])) or "None"
        related = (
            ", ".join(str(x) for x in (record.get("related_technologies") or []))
            or "None"
        )

        lines = [
            f"Technology: {record.get('technology_name') or 'N/A'} ({record.get('technology_type') or 'N/A'})",
            f"Version: {record.get('version') or 'N/A'}",
            f"Dependencies: {deps}",
            f"Compatibility Constraints: {constraints}",
            f"Known Issues: {issues}",
            f"Known Fixes: {fixes}",
            f"Related Technologies: {related}",
        ]
        return "\n".join(lines)

    def add_records(self, records: List[Dict[str, Any]]) -> None:
        """Embed and store structured compatibility records in ChromaDB.

        Args:
            records: Non-empty list of compatibility dicts from CompatibilityExtractor.

        Raises:
            ValueError: If `records` is empty or invalid.
            RuntimeError: If embedding generation or ChromaDB storage fails.
        """
        if not isinstance(records, list) or len(records) == 0:
            raise ValueError("records must be a non-empty list.")

        chunks: List[Dict[str, Any]] = []
        texts: List[str] = []

        for record in records:
            if not isinstance(record, dict):
                raise ValueError("Each compatibility record must be a dictionary.")

            tech_name = record.get("technology_name")
            if not isinstance(tech_name, str) or not tech_name.strip():
                raise ValueError("Each record must have a non-empty 'technology_name'.")

            source = record.get("source") or {}
            if not isinstance(source, dict):
                source = {}

            document_id = str(source.get("document_id") or "unknown_doc")
            filename = str(source.get("filename") or "unknown")
            page_number = source.get("page_number")
            version = str(record.get("version") or "")

            compat_id = record.get("compatibility_id") or (
                f"{document_id}_compat_{self._slugify(tech_name)}_{self._slugify(version)}"
            )

            searchable_text = self.format_compatibility_text(record)
            metadata: Dict[str, Any] = {
                "compatibility_id": str(compat_id),
                "technology_name": tech_name,
                "technology_type": str(record.get("technology_type") or ""),
                "version": version,
                "document_id": document_id,
                "filename": filename,
                "record_type": "compatibility",
            }
            if page_number is not None:
                metadata["page_number"] = page_number

            texts.append(searchable_text)
            chunks.append(
                {
                    "chunk_id": str(compat_id),
                    "text": searchable_text,
                    "metadata": metadata,
                }
            )

        try:
            embeddings = self.embedding_service.embed_texts(texts)
        except Exception as exc:
            raise RuntimeError(f"Failed to embed compatibility records: {exc}") from exc

        try:
            self.chroma_manager.add_chunks(chunks, embeddings)
        except Exception as exc:
            raise RuntimeError(
                f"Failed to store compatibility records in ChromaDB: {exc}"
            ) from exc

    def delete_records_by_document(self, document_id: str) -> None:
        """Delete all compatibility records associated with a document_id."""
        if not isinstance(document_id, str) or not document_id.strip():
            raise ValueError("document_id must be a non-empty string.")

        try:
            self.chroma_manager.delete_document(document_id)
        except Exception as exc:
            raise RuntimeError(
                f"Failed to delete compatibility records for '{document_id}': {exc}"
            ) from exc
