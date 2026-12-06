"""Google Gemini API client wrapper for DEV ECHO."""

from __future__ import annotations

import os
from typing import Any, Optional

from dotenv import load_dotenv

DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"


class GeminiClient:
    """Thin wrapper around the Google Gemini API with environment-based auth."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model_name: str = DEFAULT_GEMINI_MODEL,
        client: Optional[Any] = None,
    ) -> None:
        """Initialize GeminiClient.

        Args:
            api_key: Optional API key. If omitted, reads GEMINI_API_KEY from env.
            model_name: Gemini model identifier.
            client: Optional pre-configured client (useful for testing).

        Raises:
            ValueError: If no client is injected and GEMINI_API_KEY is missing.
        """
        load_dotenv()
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        self.model_name = model_name
        self._client = client

        if self._client is None and not self.api_key:
            raise ValueError("GEMINI_API_KEY is not set in environment variables.")

    def _get_client(self) -> Any:
        """Lazily initialize the google-genai client."""
        if self._client is not None:
            return self._client

        try:
            from google import genai

            self._client = genai.Client(api_key=self.api_key)
            return self._client
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize Gemini client: {exc}") from exc

    def generate_content(self, prompt: str) -> str:
        """Generate text content from a prompt using Gemini.

        Args:
            prompt: Input prompt string.

        Returns:
            Generated text response.

        Raises:
            ValueError: If prompt is empty.
            RuntimeError: If the Gemini API call fails.
        """
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError("prompt must be a non-empty string.")

        client = self._get_client()
        try:
            response = client.models.generate_content(
                model=self.model_name,
                contents=prompt,
            )
            return (getattr(response, "text", None) or "").strip()
        except Exception as exc:
            raise RuntimeError(f"Gemini API request failed: {exc}") from exc
