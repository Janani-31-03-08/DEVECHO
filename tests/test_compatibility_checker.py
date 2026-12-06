"""Unit tests for intelligence.compatibility.compatibility_checker."""

import unittest
from unittest.mock import MagicMock

from intelligence.compatibility.compatibility_checker import (
    INSUFFICIENT_COMPATIBILITY_CONTEXT,
    CompatibilityChecker,
)


class TestCompatibilityChecker(unittest.TestCase):
    """Test cases for CompatibilityChecker using mocked dependencies."""

    def setUp(self) -> None:
        self.mock_retriever = MagicMock()
        self.mock_llm_client = MagicMock()
        self.checker = CompatibilityChecker(
            retriever=self.mock_retriever,
            llm_client=self.mock_llm_client,
        )

    def test_filters_compatibility_records_and_generates_report(self) -> None:
        self.mock_retriever.search.return_value = [
            {
                "document_id": "doc_1",
                "filename": "stack.md",
                "text": "Technology: FastAPI (framework)\nVersion: 0.115.0\nCompatibility Constraints: Python >= 3.8",
                "distance": 0.1,
                "metadata": {
                    "compatibility_id": "doc_1_compat_fastapi_0_115_0",
                    "document_id": "doc_1",
                    "filename": "stack.md",
                    "page_number": 2,
                    "record_type": "compatibility",
                },
            },
            {
                "document_id": "doc_2",
                "filename": "adr.md",
                "text": "Decision record",
                "distance": 0.2,
                "metadata": {"record_type": "decision"},
            },
        ]
        self.mock_llm_client.generate_content.return_value = (
            "FastAPI 0.115.0 requires Python >= 3.8 (stack.md, doc_1, page 2)."
        )

        result = self.checker.check_compatibility("Is FastAPI compatible with Python 3.13?", top_k=4)

        self.mock_retriever.search.assert_called_once_with(
            query="Is FastAPI compatible with Python 3.13?", top_k=4
        )
        self.assertEqual(result["status"], "success")
        self.assertIn("FastAPI 0.115.0", result["report"])
        self.assertEqual(len(result["records"]), 1)
        self.assertEqual(len(result["sources"]), 1)
        self.assertEqual(result["sources"][0]["filename"], "stack.md")
        self.assertEqual(result["sources"][0]["document_id"], "doc_1")
        self.assertEqual(result["sources"][0]["page_number"], 2)

    def test_no_compatibility_records_returns_insufficient_context(self) -> None:
        self.mock_retriever.search.return_value = []

        result = self.checker.check_compatibility("Is Django compatible?")

        self.assertEqual(result["status"], "insufficient_context")
        self.assertEqual(result["report"], INSUFFICIENT_COMPATIBILITY_CONTEXT)
        self.assertEqual(result["sources"], [])
        self.mock_llm_client.generate_content.assert_not_called()

    def test_invalid_inputs_raise_value_error(self) -> None:
        with self.assertRaises(ValueError):
            self.checker.check_compatibility("")
        with self.assertRaises(ValueError):
            self.checker.check_compatibility("Valid", top_k=0)

    def test_llm_error_raises_runtime_error(self) -> None:
        self.mock_retriever.search.return_value = [
            {
                "document_id": "doc_1",
                "filename": "stack.md",
                "text": "FastAPI 0.115.0",
                "distance": 0.1,
                "metadata": {"record_type": "compatibility", "document_id": "doc_1"},
            }
        ]
        self.mock_llm_client.generate_content.side_effect = RuntimeError("API error")

        with self.assertRaises(RuntimeError):
            self.checker.check_compatibility("Is FastAPI compatible?")


if __name__ == "__main__":
    unittest.main()
