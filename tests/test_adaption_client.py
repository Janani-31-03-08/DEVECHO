"""Unit tests for ai_engine.generation.adaption_client."""

import os
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from ai_engine.generation.adaption_client import AdaptionClient


class TestAdaptionClient(unittest.TestCase):
    """Test cases for AdaptionClient using a mocked Adaption SDK client."""

    def test_generate_content_success(self) -> None:
        mock_response = MagicMock()
        mock_response.output_text = "Parameterized queries prevent SQL injection."

        mock_client = MagicMock()
        mock_client.responses.create.return_value = mock_response

        client = AdaptionClient(client=mock_client)
        result = client.generate_content("How was SQL injection fixed?")

        self.assertEqual(result, "Parameterized queries prevent SQL injection.")
        mock_client.responses.create.assert_called_once_with(
            model="qwen3.5-397b",
            input="How was SQL injection fixed?",
        )

    def test_empty_prompt_raises_value_error(self) -> None:
        mock_client = MagicMock()
        client = AdaptionClient(client=mock_client)

        with self.assertRaises(ValueError):
            client.generate_content("")
        with self.assertRaises(ValueError):
            client.generate_content("   ")
        with self.assertRaises(ValueError):
            client.generate_content(None)  # type: ignore[arg-type]

    def test_api_error_raises_runtime_error_without_exposing_key(self) -> None:
        mock_client = MagicMock()
        mock_client.responses.create.side_effect = Exception("Network timeout")

        client = AdaptionClient(api_key="secret-test-key", client=mock_client)
        with self.assertRaises(RuntimeError) as ctx:
            client.generate_content("Valid prompt")

        self.assertNotIn("secret-test-key", str(ctx.exception))

    def test_timeout_error_raises_runtime_error(self) -> None:
        mock_client = MagicMock()
        mock_client.responses.create.side_effect = TimeoutError("Request timed out")

        client = AdaptionClient(client=mock_client, timeout_seconds=20.0)
        with self.assertRaises(RuntimeError) as ctx:
            client.generate_content("Valid prompt")

        self.assertIn("TimeoutError", str(ctx.exception))

    @patch.dict(os.environ, {}, clear=True)
    @patch("ai_engine.generation.adaption_client.load_dotenv")
    def test_missing_api_key_raises_value_error(self, mock_dotenv) -> None:
        with self.assertRaises(ValueError):
            AdaptionClient(api_key=None)
        expected_path = Path(__file__).resolve().parents[1] / ".env"
        mock_dotenv.assert_called_once_with(dotenv_path=expected_path, override=False)

    @patch.dict(os.environ, {"ADAPTION_API_KEY": "existing-env-key"}, clear=True)
    @patch("ai_engine.generation.adaption_client.load_dotenv")
    def test_loads_root_env_without_overriding_existing_env(self, mock_dotenv) -> None:
        client = AdaptionClient(client=MagicMock())
        expected_path = Path(__file__).resolve().parents[1] / ".env"
        mock_dotenv.assert_called_once_with(dotenv_path=expected_path, override=False)
        self.assertEqual(os.getenv("ADAPTION_API_KEY"), "existing-env-key")
        self.assertIsNotNone(client)


if __name__ == "__main__":
    unittest.main()
