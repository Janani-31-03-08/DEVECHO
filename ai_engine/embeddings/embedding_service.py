"""Embedding generation service for DEV ECHO.

Uses sentence-transformers (default: all-MiniLM-L6-v2) to generate
dense vector embeddings as Python lists of floats.
"""

from __future__ import annotations

from typing import Any, List, Optional

DEFAULT_MODEL_NAME = "all-MiniLM-L6-v2"


class EmbeddingService:
    """Service for generating text embeddings with a cached model instance."""

    def __init__(
        self,
        model_name: str = DEFAULT_MODEL_NAME,
        model: Optional[Any] = None,
    ) -> None:
        """Initialize the embedding service.

        Args:
            model_name: HuggingFace / sentence-transformers model identifier.
            model: Optional pre-loaded model instance (useful for testing).
        """
        self.model_name = model_name
        self._model = model

    def load_model(self) -> Any:
        """Load the sentence-transformers model once and cache it.

        Returns:
            The loaded SentenceTransformer model instance.

        Raises:
            RuntimeError: If the library is missing or the model fails to load.
        """
        if self._model is not None:
            return self._model

        try:
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(self.model_name)
        except Exception as exc:
            raise RuntimeError(
                f"Failed to load embedding model '{self.model_name}': {exc}"
            ) from exc

        return self._model

    def embed_text(self, text: str) -> List[float]:
        """Generate an embedding vector for a single text string.

        Args:
            text: Non-empty input text.

        Returns:
            Embedding vector as a list of Python floats.

        Raises:
            ValueError: If `text` is not a non-empty string.
            RuntimeError: If model loading or encoding fails.
        """
        if not isinstance(text, str) or not text.strip():
            raise ValueError("Input text must be a non-empty string.")

        return self.embed_texts([text])[0]

    def embed_texts(
        self,
        texts: List[str],
        batch_size: int = 32,
    ) -> List[List[float]]:
        """Generate embedding vectors for a batch of text strings.

        Args:
            texts: Non-empty list of non-empty strings.
            batch_size: Batch size passed to the underlying encoder.

        Returns:
            List of embedding vectors, each a list of Python floats.

        Raises:
            ValueError: If `texts` is empty or contains invalid/empty items.
            RuntimeError: If model loading or encoding fails.
        """
        if not isinstance(texts, list) or len(texts) == 0:
            raise ValueError("Input texts must be a non-empty list of strings.")

        for item in texts:
            if not isinstance(item, str) or not item.strip():
                raise ValueError("All items in texts must be non-empty strings.")

        model = self.load_model()

        try:
            raw_embeddings = model.encode(
                texts,
                batch_size=batch_size,
                convert_to_numpy=True,
            )
            return [[float(val) for val in row] for row in raw_embeddings]
        except Exception as exc:
            raise RuntimeError(f"Failed to generate embeddings: {exc}") from exc
