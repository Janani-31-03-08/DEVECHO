"""Compatibility Retriever workflow module for DEV ECHO.

Coordinates SemanticRetriever and CompatibilityChecker to answer technology
and dependency compatibility questions with grounded citations.
"""

from __future__ import annotations

from typing import Any, Dict

from intelligence.compatibility.compatibility_checker import (
    INSUFFICIENT_COMPATIBILITY_CONTEXT,
    CompatibilityChecker,
)


class CompatibilityRetriever:
    """High-level retrieval workflow for technology compatibility questions."""

    def __init__(self, compatibility_checker: CompatibilityChecker) -> None:
        """Initialize CompatibilityRetriever with an injected CompatibilityChecker."""
        self.compatibility_checker = compatibility_checker

    def query_compatibility(self, query: str, top_k: int = 5) -> Dict[str, Any]:
        """Retrieve compatibility evidence and return a structured answer.

        Args:
            query: Technology or dependency compatibility question.
            top_k: Maximum number of records to retrieve.

        Returns:
            Dictionary with `answer`, `sources`, `records`, and `status`.
        """
        result = self.compatibility_checker.check_compatibility(
            query=query,
            top_k=top_k,
        )
        return {
            "answer": result.get("report", INSUFFICIENT_COMPATIBILITY_CONTEXT),
            "sources": result.get("sources", []),
            "records": result.get("records", []),
            "status": result.get("status", "insufficient_context"),
        }
