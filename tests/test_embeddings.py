"""Unit tests for ai_engine.embeddings.embedding_service."""

import unittest
from unittest.mock import MagicMock

from ai_engine.embeddings.embedding_service import EmbeddingService


class TestEmbeddingService(unittest.TestCase):
    """Test cases for EmbeddingService using a mocked model."""

    def _create_mock_model(self, dim: int = 384) -> MagicMock:
        mock_model = MagicMock()

        def fake_encode(texts, batch_size=32, convert_to_numpy=True):
            return [[0.1 * (i + 1)] * dim for i, _ in enumerate(texts)]

        mock_model.encode.side_effect = fake_encode
        return mock_model

    def test_embed_single_text(self) -> None:
        mock_model = self._create_mock_model(dim=384)
        service = EmbeddingService(model=mock_model)

        embedding = service.embed_text("DEV ECHO architecture decision.")

        self.assertIsInstance(embedding, list)
        self.assertEqual(len(embedding), 384)
        self.assertTrue(all(isinstance(x, float) for x in embedding))

    def test_embed_multiple_texts(self) -> None:
        mock_model = self._create_mock_model(dim=384)
        service = EmbeddingService(model=mock_model)

        texts = ["First document", "Second document", "Third document"]
        embeddings = service.embed_texts(texts)

        self.assertEqual(len(embeddings), 3)
        for vec in embeddings:
            self.assertEqual(len(vec), 384)
            self.assertTrue(all(isinstance(x, float) for x in vec))

    def test_consistent_dimensions_single_and_batch(self) -> None:
        mock_model = self._create_mock_model(dim=384)
        service = EmbeddingService(model=mock_model)

        single = service.embed_text("Single text")
        batch = service.embed_texts(["Text A", "Text B"])

        self.assertEqual(len(single), len(batch[0]))
        self.assertEqual(len(batch[0]), len(batch[1]))

    def test_empty_input_raises_value_error(self) -> None:
        service = EmbeddingService(model=self._create_mock_model())

        with self.assertRaises(ValueError):
            service.embed_text("")
        with self.assertRaises(ValueError):
            service.embed_text("   ")
        with self.assertRaises(ValueError):
            service.embed_texts([])

    def test_invalid_input_raises_value_error(self) -> None:
        service = EmbeddingService(model=self._create_mock_model())

        with self.assertRaises(ValueError):
            service.embed_text(None)  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            service.embed_texts(["valid", ""])
        with self.assertRaises(ValueError):
            service.embed_texts(["valid", None])  # type: ignore[list-item]

    def test_model_loaded_once(self) -> None:
        mock_model = self._create_mock_model()
        service = EmbeddingService(model=mock_model)

        loaded_first = service.load_model()
        loaded_second = service.load_model()

        self.assertIs(loaded_first, loaded_second)


if __name__ == "__main__":
    unittest.main()
