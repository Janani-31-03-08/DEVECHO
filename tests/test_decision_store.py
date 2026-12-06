"""Unit tests for intelligence.decision_memory.decision_store."""

import unittest
from unittest.mock import MagicMock

from intelligence.decision_memory.decision_store import DecisionStore


class TestDecisionStore(unittest.TestCase):
    """Test cases for DecisionStore using mocked EmbeddingService and ChromaDBManager."""

    def setUp(self) -> None:
        self.mock_embedding_service = MagicMock()
        self.mock_chroma_manager = MagicMock()
        self.store = DecisionStore(
            embedding_service=self.mock_embedding_service,
            chroma_manager=self.mock_chroma_manager,
        )

    def test_add_decisions_formats_and_stores_metadata(self) -> None:
        self.mock_embedding_service.embed_texts.return_value = [[0.1, 0.2, 0.3]]
        decisions = [
            {
                "decision_id": "adr_001_decision_1",
                "decision_title": "Use PostgreSQL",
                "chosen_technology": "PostgreSQL",
                "alternatives_considered": ["MySQL", "MongoDB"],
                "reason_for_selection": "ACID compliance",
                "trade_offs": ["Operational overhead"],
                "decision_date": "2026-10-01",
                "related_project": "DEV ECHO",
                "source": {
                    "document_id": "adr_001",
                    "filename": "adr_001.md",
                    "page_number": 2,
                },
            }
        ]

        self.store.add_decisions(decisions)

        self.mock_embedding_service.embed_texts.assert_called_once()
        self.mock_chroma_manager.add_chunks.assert_called_once()

        stored_chunks, stored_embeddings = self.mock_chroma_manager.add_chunks.call_args[0]
        self.assertEqual(len(stored_chunks), 1)
        self.assertEqual(stored_chunks[0]["chunk_id"], "adr_001_decision_1")
        self.assertIn("Decision Title: Use PostgreSQL", stored_chunks[0]["text"])
        self.assertEqual(stored_chunks[0]["metadata"]["record_type"], "decision")
        self.assertEqual(stored_chunks[0]["metadata"]["document_id"], "adr_001")
        self.assertEqual(stored_chunks[0]["metadata"]["filename"], "adr_001.md")
        self.assertEqual(stored_chunks[0]["metadata"]["page_number"], 2)
        self.assertEqual(stored_embeddings, [[0.1, 0.2, 0.3]])

    def test_missing_optional_fields_handled_safely(self) -> None:
        self.mock_embedding_service.embed_texts.return_value = [[0.5, 0.5]]
        decisions = [
            {
                "decision_id": "doc_2_decision_1",
                "source": {"document_id": "doc_2", "filename": "notes.txt"},
            }
        ]

        self.store.add_decisions(decisions)
        stored_chunks, _ = self.mock_chroma_manager.add_chunks.call_args[0]
        self.assertIn("Decision Title: N/A", stored_chunks[0]["text"])
        self.assertNotIn("page_number", stored_chunks[0]["metadata"])

    def test_delete_decisions_by_document(self) -> None:
        self.store.delete_decisions_by_document("adr_001")
        self.mock_chroma_manager.delete_document.assert_called_once_with("adr_001")

    def test_invalid_inputs_raise_value_error(self) -> None:
        with self.assertRaises(ValueError):
            self.store.add_decisions([])
        with self.assertRaises(ValueError):
            self.store.add_decisions([{"decision_title": "Missing ID"}])
        with self.assertRaises(ValueError):
            self.store.delete_decisions_by_document("")


if __name__ == "__main__":
    unittest.main()
