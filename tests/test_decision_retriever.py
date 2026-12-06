"""Unit tests for intelligence.decision_memory.decision_retriever."""

import unittest
from unittest.mock import MagicMock

from intelligence.decision_memory.decision_retriever import (
    INSUFFICIENT_DECISION_CONTEXT,
    DecisionRetriever,
)


class TestDecisionRetriever(unittest.TestCase):
    """Test cases for DecisionRetriever using mocked dependencies."""

    def setUp(self) -> None:
        self.mock_retriever = MagicMock()
        self.mock_llm_client = MagicMock()
        self.decision_retriever = DecisionRetriever(
            retriever=self.mock_retriever,
            llm_client=self.mock_llm_client,
        )

    def test_filters_only_decision_records_and_answers(self) -> None:
        self.mock_retriever.search.return_value = [
            {
                "document_id": "adr_001",
                "filename": "adr_001.md",
                "text": "Decision Title: Use PostgreSQL\nReason for Selection: ACID compliance",
                "distance": 0.1,
                "metadata": {
                    "decision_id": "adr_001_decision_1",
                    "document_id": "adr_001",
                    "filename": "adr_001.md",
                    "page_number": 2,
                    "record_type": "decision",
                },
            },
            {
                "document_id": "readme",
                "filename": "README.md",
                "text": "General project setup.",
                "distance": 0.2,
                "metadata": {
                    "document_id": "readme",
                    "filename": "README.md",
                    "record_type": "document",
                },
            },
        ]
        self.mock_llm_client.generate_content.return_value = (
            "PostgreSQL was selected for ACID compliance (adr_001.md, adr_001, page 2)."
        )

        result = self.decision_retriever.answer_decision_query(
            "Why was PostgreSQL selected?", top_k=4
        )

        self.mock_retriever.search.assert_called_once_with(
            query="Why was PostgreSQL selected?", top_k=4
        )
        self.assertEqual(result["status"], "success")
        self.assertIn("PostgreSQL", result["answer"])
        self.assertEqual(len(result["decisions"]), 1)
        self.assertEqual(len(result["sources"]), 1)
        self.assertEqual(result["sources"][0]["filename"], "adr_001.md")
        self.assertEqual(result["sources"][0]["document_id"], "adr_001")
        self.assertEqual(result["sources"][0]["page_number"], 2)

    def test_no_decision_records_returns_insufficient_context(self) -> None:
        self.mock_retriever.search.return_value = [
            {
                "document_id": "doc_1",
                "filename": "notes.txt",
                "text": "Unrelated note.",
                "distance": 0.5,
                "metadata": {"record_type": "document"},
            }
        ]

        result = self.decision_retriever.answer_decision_query("Why Redis?")

        self.assertEqual(result["status"], "insufficient_context")
        self.assertEqual(result["answer"], INSUFFICIENT_DECISION_CONTEXT)
        self.assertEqual(result["sources"], [])
        self.mock_llm_client.generate_content.assert_not_called()

    def test_invalid_inputs_raise_value_error(self) -> None:
        with self.assertRaises(ValueError):
            self.decision_retriever.answer_decision_query("")
        with self.assertRaises(ValueError):
            self.decision_retriever.answer_decision_query("Valid", top_k=0)

    def test_llm_error_raises_runtime_error(self) -> None:
        self.mock_retriever.search.return_value = [
            {
                "document_id": "adr_001",
                "filename": "adr_001.md",
                "text": "Decision Title: Use PostgreSQL",
                "distance": 0.1,
                "metadata": {"record_type": "decision", "document_id": "adr_001"},
            }
        ]
        self.mock_llm_client.generate_content.side_effect = RuntimeError("API error")

        with self.assertRaises(RuntimeError):
            self.decision_retriever.answer_decision_query("Why PostgreSQL?")


if __name__ == "__main__":
    unittest.main()
