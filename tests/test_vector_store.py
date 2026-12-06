"""Unit tests for ai_engine.vector_store.chroma_manager."""

import tempfile
import unittest

from ai_engine.vector_store.chroma_manager import ChromaDBManager


class TestChromaDBManager(unittest.TestCase):
    """Test cases for ChromaDBManager using temporary persistent storage."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.manager = ChromaDBManager(persist_directory=self.temp_dir.name)

    def tearDown(self) -> None:
        self.manager.close()
        self.temp_dir.cleanup()

    def test_empty_collection_count_and_search(self) -> None:
        self.assertEqual(self.manager.get_collection_count(), 0)
        results = self.manager.search([0.1, 0.2, 0.3], top_k=5)
        self.assertEqual(results, [])

    def test_add_chunks_and_semantic_search(self) -> None:
        chunks = [
            {
                "chunk_id": 0,
                "text": "ChromaDB stores vector embeddings.",
                "metadata": {"document_id": "doc_1", "category": "Architecture / Design"},
            },
            {
                "chunk_id": 1,
                "text": "PyMuPDF extracts text from PDFs.",
                "metadata": {"document_id": "doc_1", "category": "Project Documentation"},
            },
        ]
        embeddings = [
            [1.0, 0.0, 0.0],
            [0.0, 1.0, 0.0],
        ]

        self.manager.add_chunks(chunks, embeddings)
        self.assertEqual(self.manager.get_collection_count(), 2)

        results = self.manager.search([0.95, 0.05, 0.0], top_k=1)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["id"], "doc_1_chunk_0")
        self.assertEqual(results[0]["text"], "ChromaDB stores vector embeddings.")
        self.assertEqual(results[0]["metadata"]["category"], "Architecture / Design")
        self.assertIsInstance(results[0]["distance"], float)

    def test_unique_ids_across_documents(self) -> None:
        doc1_chunks = [
            {"chunk_id": 0, "text": "Doc 1 chunk 0", "metadata": {"document_id": "doc_a"}}
        ]
        doc2_chunks = [
            {"chunk_id": 0, "text": "Doc 2 chunk 0", "metadata": {"document_id": "doc_b"}}
        ]

        self.manager.add_chunks(doc1_chunks, [[1.0, 0.0, 0.0]])
        self.manager.add_chunks(doc2_chunks, [[0.0, 1.0, 0.0]])

        self.assertEqual(self.manager.get_collection_count(), 2)

    def test_delete_document(self) -> None:
        chunks = [
            {"chunk_id": 0, "text": "Keep me", "metadata": {"document_id": "keep_doc"}},
            {"chunk_id": 0, "text": "Delete me 1", "metadata": {"document_id": "del_doc"}},
            {"chunk_id": 1, "text": "Delete me 2", "metadata": {"document_id": "del_doc"}},
        ]
        embeddings = [[1.0, 0.0], [0.0, 1.0], [0.5, 0.5]]

        self.manager.add_chunks(chunks, embeddings)
        self.assertEqual(self.manager.get_collection_count(), 3)

        self.manager.delete_document("del_doc")
        self.assertEqual(self.manager.get_collection_count(), 1)

    def test_invalid_inputs(self) -> None:
        with self.assertRaises(ValueError):
            self.manager.add_chunks([], [])
        with self.assertRaises(ValueError):
            self.manager.add_chunks(
                [{"chunk_id": 0, "text": "Only one", "metadata": {}}],
                [[0.1, 0.2], [0.3, 0.4]],
            )
        with self.assertRaises(ValueError):
            self.manager.add_chunks(
                [{"chunk_id": 0, "text": "", "metadata": {}}],
                [[0.1, 0.2]],
            )
        with self.assertRaises(ValueError):
            self.manager.search([], top_k=5)
        with self.assertRaises(ValueError):
            self.manager.search([0.1, 0.2], top_k=0)
        with self.assertRaises(ValueError):
            self.manager.delete_document("")


if __name__ == "__main__":
    unittest.main()
