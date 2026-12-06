"""Compatibility Checker module for DEV ECHO.

Retrieves compatibility records via SemanticRetriever (filtered by
record_type="compatibility") and generates grounded compatibility reports
using AdaptionClient.
"""

from __future__ import annotations

from typing import Any, Dict, List

from ai_engine.generation.adaption_client import AdaptionClient
from ai_engine.retrieval.semantic_retriever import SemanticRetriever

INSUFFICIENT_COMPATIBILITY_CONTEXT = (
    "Insufficient information in the available compatibility records."
)


class CompatibilityChecker:
    """Analyzes technology compatibility using stored compatibility records."""

    def __init__(
        self,
        retriever: SemanticRetriever,
        llm_client: AdaptionClient,
    ) -> None:
        """Initialize CompatibilityChecker with injected dependencies.

        Args:
            retriever: SemanticRetriever instance for vector search.
            llm_client: AdaptionClient instance for compatibility analysis.
        """
        self.retriever = retriever
        self.llm_client = llm_client

    def retrieve_compatibility_records(
        self, query: str, top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """Retrieve relevant records filtered by record_type='compatibility'."""
        if not isinstance(query, str) or not query.strip():
            raise ValueError("query must be a non-empty string.")
        if not isinstance(top_k, int) or isinstance(top_k, bool) or top_k <= 0:
            raise ValueError("top_k must be a positive integer.")

        try:
            results = self.retriever.search(query=query, top_k=top_k)
        except Exception as exc:
            raise RuntimeError(
                f"Failed to retrieve compatibility records: {exc}"
            ) from exc

        return [
            item
            for item in results
            if (item.get("metadata") or {}).get("record_type") == "compatibility"
        ]

    @staticmethod
    def _build_sources(records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Extract citation metadata from retrieved compatibility records."""
        sources: List[Dict[str, Any]] = []
        for item in records:
            meta = item.get("metadata") or {}
            sources.append(
                {
                    "compatibility_id": meta.get("compatibility_id"),
                    "document_id": item.get("document_id") or meta.get("document_id"),
                    "filename": item.get("filename") or meta.get("filename"),
                    "page_number": meta.get("page_number"),
                    "distance": item.get("distance"),
                }
            )
        return sources

    @staticmethod
    def _build_prompt(query: str, records: List[Dict[str, Any]]) -> str:
        """Build a strictly grounded compatibility analysis prompt."""
        blocks: List[str] = []
        for idx, item in enumerate(records, start=1):
            meta = item.get("metadata") or {}
            filename = item.get("filename") or meta.get("filename") or "unknown"
            doc_id = item.get("document_id") or meta.get("document_id") or "unknown"
            page = meta.get("page_number")
            page_str = f", page={page}" if page is not None else ""
            blocks.append(
                f"[Record {idx}: filename={filename}, document_id={doc_id}{page_str}]\n"
                f"{item.get('text', '')}"
            )

        context = "\n\n".join(blocks)
        return (
            "You are DEV ECHO's Compatibility Intelligence assistant.\n"
            "Analyze version constraints, dependencies, known issues, and fixes "
            "STRICTLY using the retrieved compatibility records.\n"
            "Never invent compatibility claims, versions, or citations.\n"
            "Include source filename, document_id, and page number when available.\n"
            f'If the records do not contain enough information, respond exactly with:\n"{INSUFFICIENT_COMPATIBILITY_CONTEXT}"\n\n'
            f"Compatibility Records:\n{context}\n\n"
            f"Question: {query}\n\n"
            "Compatibility Report:"
        )

    def check_compatibility(self, query: str, top_k: int = 5) -> Dict[str, Any]:
        """Retrieve compatibility records and generate a grounded report."""
        records = self.retrieve_compatibility_records(query=query, top_k=top_k)
        if not records:
            return {
                "report": INSUFFICIENT_COMPATIBILITY_CONTEXT,
                "sources": [],
                "records": [],
                "status": "insufficient_context",
            }

        sources = self._build_sources(records)
        prompt = self._build_prompt(query, records)

        try:
            report_text = self.llm_client.generate_content(prompt)
        except Exception as exc:
            raise RuntimeError(
                f"Failed to generate compatibility report: {exc}"
            ) from exc

        if (
            not report_text
            or INSUFFICIENT_COMPATIBILITY_CONTEXT.lower() in report_text.lower()
        ):
            return {
                "report": INSUFFICIENT_COMPATIBILITY_CONTEXT,
                "sources": sources,
                "records": records,
                "status": "insufficient_context",
            }

        return {
            "report": report_text,
            "sources": sources,
            "records": records,
            "status": "success",
        }
