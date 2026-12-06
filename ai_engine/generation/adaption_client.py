"""Adaption AI SDK client wrapper for DEV ECHO."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Optional

from dotenv import load_dotenv

DEFAULT_ADAPTION_MODEL = "qwen3.5-397b"
ROOT_ENV_PATH = Path(__file__).resolve().parents[2] / ".env"


def load_root_env() -> None:
    """Load the workspace-root .env file without overriding existing env vars."""
    load_dotenv(dotenv_path=ROOT_ENV_PATH, override=False)


def is_adaption_configured() -> bool:
    """Return True if ADAPTION_API_KEY is configured in env or root .env."""
    load_root_env()
    return bool((os.getenv("ADAPTION_API_KEY") or "").strip())


class AdaptionClient:
    """Thin wrapper around the Adaption Python SDK with environment-based auth."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model_name: str = DEFAULT_ADAPTION_MODEL,
        client: Optional[Any] = None,
        timeout_seconds: float = 20.0,
        max_retries: Optional[int] = None,
    ) -> None:
        """Initialize AdaptionClient.

        Args:
            api_key: Optional API key. If omitted, reads ADAPTION_API_KEY from env.
            model_name: Adaption model identifier.
            client: Optional pre-configured Adaption client (useful for testing).
            timeout_seconds: Maximum seconds to wait for a response.
            max_retries: Optional SDK retry count override.

        Raises:
            ValueError: If no client is injected and ADAPTION_API_KEY is missing.
        """
        load_root_env()
        resolved_key = api_key or os.getenv("ADAPTION_API_KEY")
        self.model_name = model_name
        self._client = client
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries

        if self._client is None and not resolved_key:
            raise ValueError("ADAPTION_API_KEY is not set in environment variables.")

        if resolved_key and not os.getenv("ADAPTION_API_KEY"):
            os.environ["ADAPTION_API_KEY"] = resolved_key

    def _get_client(self) -> Any:
        """Lazily initialize the Adaption SDK client."""
        if self._client is not None:
            return self._client

        try:
            from adaption import Adaption

            kwargs: dict[str, Any] = {"timeout": self.timeout_seconds}
            if self.max_retries is not None:
                kwargs["max_retries"] = self.max_retries
            try:
                self._client = Adaption(**kwargs)
            except TypeError:
                self._client = Adaption()
            return self._client
        except Exception as exc:
            raise RuntimeError(
                f"Failed to initialize Adaption client: {type(exc).__name__}"
            ) from exc

    def generate_content(self, prompt: str) -> str:
        """Generate text content from a prompt using Adaption AI.

        Args:
            prompt: Non-empty input prompt string.

        Returns:
            Generated text response.

        Raises:
            ValueError: If prompt is empty or invalid.
            RuntimeError: If the Adaption API call fails.
        """
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError("prompt must be a non-empty string.")

        client = self._get_client()
        try:
            response = client.responses.create(
                model=self.model_name,
                input=prompt,
            )
            text = (
                getattr(response, "output_text", None)
                or getattr(response, "text", None)
                or ""
            )
            return str(text).strip()
        except Exception as exc:
            sanitized = str(exc)
            if self.api_key if hasattr(self, "api_key") else False:
                sanitized = sanitized.replace(self.api_key, "[REDACTED]")
            env_key = os.getenv("ADAPTION_API_KEY", "")
            if env_key:
                sanitized = sanitized.replace(env_key, "[REDACTED]")
            raise RuntimeError(
                f"Adaption API request failed: {type(exc).__name__}: {sanitized[:200]}"
            ) from exc
