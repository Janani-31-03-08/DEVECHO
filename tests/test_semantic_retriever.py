"""Unit tests for ai_engine.retrieval.semantic_retriever."""

import unittest
from unittest.mock import MagicMock

from ai_engine.retrieval.semantic_retriever import SemanticRetriever


class TestSemanticRetriever(unittest.TestCase):
    """Test cases for SemanticRetriever using mocked dependencies."""

    def setUp(self) -> None:
        self.mock_embedding_service = MagicMock()
        self.mock_chroma_manager = MagicMock()
        self.retriever = SemanticRetriever(
            embedding_service=self.mock_embedding_service,
            chroma_manager=self.mock_chroma_manager,
        )

    def test_successful_semantic_search_and_metadata_preservation(self) -> None:
        self.mock_embedding_service.embed_text.return_value = [0.1, 0.2, 0.3]
        self.mock_chroma_manager.search.return_value = [
            {
                "id": "doc_1_chunk_0",
                "text": "Use ChromaDB for local vector storage.",
                "metadata": {
                    "document_id": "doc_1",
                    "chunk_id": 0,
                    "category": "Technical Decision",
                    "filename": "adr_001.md",
                },
                "distance": 0.12,
            }
        ]

        results = self.retriever.search("vector storage decision", top_k=3)

        self.mock_embedding_service.embed_text.assert_called_once_with(
            "vector storage decision"
        )
        self.mock_chroma_manager.search.assert_called_once_with(
            query_embedding=[0.1, 0.2, 0.3],
            top_k=3,
        )
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["document_id"], "doc_1")
        self.assertEqual(results[0]["chunk_id"], 0)
        self.assertEqual(results[0]["text"], "Use ChromaDB for local vector storage.")
        self.assertEqual(results[0]["category"], "Technical Decision")
        self.assertEqual(results[0]["filename"], "adr_001.md")
        self.assertEqual(results[0]["distance"], 0.12)
        self.assertEqual(results[0]["metadata"]["filename"], "adr_001.md")

    def test_empty_query_raises_value_error(self) -> None:
        with self.assertRaises(ValueError):
            self.retriever.search("")
        with self.assertRaises(ValueError):
            self.retriever.search("   ")
        with self.assertRaises(ValueError):
            self.retriever.search(None)  # type: ignore[arg-type]

    def test_invalid_top_k_raises_value_error(self) -> None:
        with self.assertRaises(ValueError):
            self.retriever.search("valid query", top_k=0)
        with self.assertRaises(ValueError):
            self.retriever.search("valid query", top_k=-2)

    def test_no_matching_documents(self) -> None:
        self.mock_embedding_service.embed_text.return_value = [0.5, 0.5]
        self.mock_chroma_manager.search.return_value = []

        results = self.retriever.search("unknown topic", top_k=5)
        self.assertEqual(results, [])

    def test_embedding_service_error(self) -> None:
        self.mock_embedding_service.embed_text.side_effect = RuntimeError("Model failed")

        with self.assertRaises(RuntimeError):
            self.retriever.search("valid query")

    def test_vector_database_error(self) -> None:
        self.mock_embedding_service.embed_text.return_value = [0.1, 0.2]
        self.mock_chroma_manager.search.side_effect = RuntimeError("DB unavailable")

        with self.assertRaises(RuntimeError):
            self.retriever.search("valid query")


if __name__ == "__main__":
    unittest.main()
