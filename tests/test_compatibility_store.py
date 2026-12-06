"""Unit tests for intelligence.compatibility.compatibility_store."""

import unittest
from unittest.mock import MagicMock

from intelligence.compatibility.compatibility_store import CompatibilityStore


class TestCompatibilityStore(unittest.TestCase):
    """Test cases for CompatibilityStore using mocked dependencies."""

    def setUp(self) -> None:
        self.mock_embedding_service = MagicMock()
        self.mock_chroma_manager = MagicMock()
        self.store = CompatibilityStore(
            embedding_service=self.mock_embedding_service,
            chroma_manager=self.mock_chroma_manager,
        )

    def test_add_records_formats_and_stores_metadata(self) -> None:
        self.mock_embedding_service.embed_texts.return_value = [[0.1, 0.2, 0.3]]
        records = [
            {
                "technology_name": "FastAPI",
                "technology_type": "framework",
                "version": "0.115.0",
                "dependencies": ["pydantic>=2.0"],
                "compatibility_constraints": ["Python >= 3.8"],
                "known_issues": ["None"],
                "known_fixes": [],
                "related_technologies": ["Uvicorn"],
                "source": {
                    "document_id": "doc_1",
                    "filename": "stack.md",
                    "page_number": 2,
                },
            }
        ]

        self.store.add_records(records)

        self.mock_embedding_service.embed_texts.assert_called_once()
        self.mock_chroma_manager.add_chunks.assert_called_once()

        stored_chunks, stored_embeddings = self.mock_chroma_manager.add_chunks.call_args[0]
        self.assertEqual(len(stored_chunks), 1)
        self.assertEqual(
            stored_chunks[0]["chunk_id"], "doc_1_compat_fastapi_0_115_0"
        )
        self.assertIn("Technology: FastAPI (framework)", stored_chunks[0]["text"])
        self.assertEqual(stored_chunks[0]["metadata"]["record_type"], "compatibility")
        self.assertEqual(stored_chunks[0]["metadata"]["document_id"], "doc_1")
        self.assertEqual(stored_chunks[0]["metadata"]["filename"], "stack.md")
        self.assertEqual(stored_chunks[0]["metadata"]["page_number"], 2)
        self.assertEqual(stored_embeddings, [[0.1, 0.2, 0.3]])

    def test_missing_optional_fields_handled_safely(self) -> None:
        self.mock_embedding_service.embed_texts.return_value = [[0.5, 0.5]]
        records = [
            {
                "technology_name": "ChromaDB",
                "source": {"document_id": "doc_2", "filename": "notes.txt"},
            }
        ]

        self.store.add_records(records)
        stored_chunks, _ = self.mock_chroma_manager.add_chunks.call_args[0]
        self.assertIn("Version: N/A", stored_chunks[0]["text"])
        self.assertNotIn("page_number", stored_chunks[0]["metadata"])

    def test_delete_records_by_document(self) -> None:
        self.store.delete_records_by_document("doc_1")
        self.mock_chroma_manager.delete_document.assert_called_once_with("doc_1")

    def test_invalid_inputs_raise_value_error(self) -> None:
        with self.assertRaises(ValueError):
            self.store.add_records([])
        with self.assertRaises(ValueError):
            self.store.add_records([{"version": "1.0"}])
        with self.assertRaises(ValueError):
            self.store.delete_records_by_document("")


if __name__ == "__main__":
    unittest.main()
