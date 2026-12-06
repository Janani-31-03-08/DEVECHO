"""Unit tests for ai_engine.document_ai.chunker."""

import unittest

from ai_engine.document_ai.chunker import chunk_document


class TestDocumentChunker(unittest.TestCase):
    """Test cases for character-based document chunking."""

    def test_short_document_returns_single_chunk(self) -> None:
        text = "Short engineering note."
        chunks = chunk_document(text, chunk_size=100, overlap=20)
        self.assertEqual(len(chunks), 1)
        self.assertEqual(chunks[0]["chunk_id"], 0)
        self.assertEqual(chunks[0]["text"], text)
        self.assertEqual(chunks[0]["start_index"], 0)
        self.assertEqual(chunks[0]["end_index"], len(text))

    def test_long_document_splitting_and_sequential_ids(self) -> None:
        text = "A" * 250
        chunks = chunk_document(text, chunk_size=100, overlap=20)
        self.assertGreater(len(chunks), 1)
        self.assertEqual([c["chunk_id"] for c in chunks], list(range(len(chunks))))

    def test_overlap_between_chunks(self) -> None:
        text = "0123456789" * 15  # 150 chars, no sentence delimiters
        chunks = chunk_document(text, chunk_size=100, overlap=20)
        self.assertEqual(len(chunks), 2)
        self.assertEqual(chunks[0]["end_index"] - chunks[1]["start_index"], 20)

    def test_sentence_boundary_handling(self) -> None:
        text = (
            "First sentence is here. "
            "Second sentence is also here. "
            "Third sentence completes the paragraph."
        )
        chunks = chunk_document(text, chunk_size=60, overlap=10)
        self.assertTrue(chunks[0]["text"].endswith("."))

    def test_metadata_preservation(self) -> None:
        meta = {"filename": "adr.md", "category": "Technical Decision"}
        chunks = chunk_document("Hello world. " * 20, chunk_size=80, overlap=10, metadata=meta)
        for chunk in chunks:
            self.assertEqual(chunk["metadata"], meta)

    def test_empty_and_invalid_text(self) -> None:
        self.assertEqual(chunk_document(""), [])
        self.assertEqual(chunk_document("   \n\t  "), [])
        self.assertEqual(chunk_document(None), [])  # type: ignore[arg-type]

    def test_invalid_chunk_size(self) -> None:
        with self.assertRaises(ValueError):
            chunk_document("Valid text", chunk_size=0, overlap=0)
        with self.assertRaises(ValueError):
            chunk_document("Valid text", chunk_size=-10, overlap=0)

    def test_invalid_overlap(self) -> None:
        with self.assertRaises(ValueError):
            chunk_document("Valid text", chunk_size=50, overlap=-1)
        with self.assertRaises(ValueError):
            chunk_document("Valid text", chunk_size=50, overlap=50)
        with self.assertRaises(ValueError):
            chunk_document("Valid text", chunk_size=50, overlap=60)

    def test_no_empty_chunks(self) -> None:
        text = "Sentence one.     \n\n\n     Sentence two."
        chunks = chunk_document(text, chunk_size=20, overlap=5)
        for chunk in chunks:
            self.assertTrue(chunk["text"].strip())


if __name__ == "__main__":
    unittest.main()
