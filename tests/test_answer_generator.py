"""Unit tests for ai_engine.generation (AdaptionClient and AnswerGenerator)."""

import os
import unittest
from unittest.mock import MagicMock, patch

from ai_engine.generation.adaption_client import AdaptionClient
from ai_engine.generation.answer_generator import (
    INSUFFICIENT_CONTEXT_MESSAGE,
    AnswerGenerator,
)


class TestAnswerGenerator(unittest.TestCase):
    """Test cases for AdaptionClient and AnswerGenerator using mocks."""

    def setUp(self) -> None:
        self.mock_retriever = MagicMock()
        self.mock_adaption_client = MagicMock()
        self.generator = AnswerGenerator(
            retriever=self.mock_retriever,
            llm_client=self.mock_adaption_client,
        )

    def test_successful_grounded_answer_and_citations(self) -> None:
        self.mock_retriever.search.return_value = [
            {
                "document_id": "doc_42",
                "chunk_id": 0,
                "text": "DEV ECHO uses ChromaDB for local vector storage.",
                "category": "Architecture / Design",
                "filename": "arch.pdf",
                "distance": 0.08,
                "metadata": {
                    "document_id": "doc_42",
                    "filename": "arch.pdf",
                    "page_number": 3,
                },
            }
        ]
        self.mock_adaption_client.generate_content.return_value = (
            "DEV ECHO uses ChromaDB for local vector storage (arch.pdf, doc_42, page 3)."
        )

        result = self.generator.generate_answer("What vector store does DEV ECHO use?")

        self.assertEqual(result["status"], "success")
        self.assertIn("ChromaDB", result["answer"])
        self.assertEqual(len(result["sources"]), 1)
        self.assertEqual(result["sources"][0]["filename"], "arch.pdf")
        self.assertEqual(result["sources"][0]["document_id"], "doc_42")
        self.assertEqual(result["sources"][0]["page_number"], 3)

    def test_empty_query_raises_value_error(self) -> None:
        with self.assertRaises(ValueError):
            self.generator.generate_answer("")
        with self.assertRaises(ValueError):
            self.generator.generate_answer("   ")
        with self.assertRaises(ValueError):
            self.generator.generate_answer(None)  # type: ignore[arg-type]

    def test_no_relevant_documents(self) -> None:
        self.mock_retriever.search.return_value = []

        result = self.generator.generate_answer("Unrelated question")

        self.assertEqual(result["status"], "insufficient_context")
        self.assertEqual(result["answer"], INSUFFICIENT_CONTEXT_MESSAGE)
        self.assertEqual(result["sources"], [])
        self.mock_adaption_client.generate_content.assert_not_called()

    def test_insufficient_context_from_gemini(self) -> None:
        self.mock_retriever.search.return_value = [
            {
                "document_id": "doc_1",
                "chunk_id": 0,
                "text": "Unrelated snippet.",
                "category": "Project Documentation",
                "filename": "readme.txt",
                "distance": 0.9,
                "metadata": {"document_id": "doc_1", "filename": "readme.txt"},
            }
        ]
        self.mock_adaption_client.generate_content.return_value = (
            INSUFFICIENT_CONTEXT_MESSAGE
        )

        result = self.generator.generate_answer("What is the database password?")

        self.assertEqual(result["status"], "insufficient_context")
        self.assertEqual(result["answer"], INSUFFICIENT_CONTEXT_MESSAGE)

    def test_gemini_api_failure(self) -> None:
        self.mock_retriever.search.return_value = [
            {
                "document_id": "doc_1",
                "chunk_id": 0,
                "text": "Some context.",
                "category": "Project Documentation",
                "filename": "readme.txt",
                "distance": 0.2,
                "metadata": {"document_id": "doc_1", "filename": "readme.txt"},
            }
        ]
        self.mock_adaption_client.generate_content.side_effect = RuntimeError("API 503")

        with self.assertRaises(RuntimeError):
            self.generator.generate_answer("Valid question")

    def test_semantic_retriever_failure(self) -> None:
        self.mock_retriever.search.side_effect = RuntimeError("ChromaDB error")

        with self.assertRaises(RuntimeError):
            self.generator.generate_answer("Valid question")

    @patch.dict(os.environ, {}, clear=True)
    @patch("ai_engine.generation.adaption_client.load_dotenv")
    def test_missing_api_key_raises_value_error(self, _mock_dotenv) -> None:
        with self.assertRaises(ValueError):
            AdaptionClient(api_key=None)


if __name__ == "__main__":
    unittest.main()
