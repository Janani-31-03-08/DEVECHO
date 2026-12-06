"""Unit tests for intelligence.compatibility.compatibility_retriever."""

import unittest
from unittest.mock import MagicMock

from intelligence.compatibility.compatibility_checker import (
    INSUFFICIENT_COMPATIBILITY_CONTEXT,
)
from intelligence.compatibility.compatibility_retriever import CompatibilityRetriever


class TestCompatibilityRetriever(unittest.TestCase):
    """Test cases for CompatibilityRetriever using mocked dependencies."""

    def setUp(self) -> None:
        self.mock_checker = MagicMock()
        self.retriever = CompatibilityRetriever(compatibility_checker=self.mock_checker)

    def test_query_compatibility_success(self) -> None:
        self.mock_checker.check_compatibility.return_value = {
            "report": "FastAPI 0.115.0 requires Python >= 3.8.",
            "sources": [
                {
                    "compatibility_id": "doc_1_compat_fastapi_0_115_0",
                    "document_id": "doc_1",
                    "filename": "stack.md",
                    "page_number": 2,
                    "distance": 0.1,
                }
            ],
            "records": [{"document_id": "doc_1"}],
            "status": "success",
        }

        result = self.retriever.query_compatibility("FastAPI Python version?", top_k=3)

        self.mock_checker.check_compatibility.assert_called_once_with(
            query="FastAPI Python version?", top_k=3
        )
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["answer"], "FastAPI 0.115.0 requires Python >= 3.8.")
        self.assertEqual(result["sources"][0]["filename"], "stack.md")
        self.assertEqual(result["sources"][0]["document_id"], "doc_1")
        self.assertEqual(result["sources"][0]["page_number"], 2)

    def test_query_compatibility_insufficient_context(self) -> None:
        self.mock_checker.check_compatibility.return_value = {
            "report": INSUFFICIENT_COMPATIBILITY_CONTEXT,
            "sources": [],
            "records": [],
            "status": "insufficient_context",
        }

        result = self.retriever.query_compatibility("Unknown framework?")

        self.assertEqual(result["status"], "insufficient_context")
        self.assertEqual(result["answer"], INSUFFICIENT_COMPATIBILITY_CONTEXT)
        self.assertEqual(result["sources"], [])


if __name__ == "__main__":
    unittest.main()
