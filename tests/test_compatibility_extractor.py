"""Unit tests for intelligence.compatibility.compatibility_extractor."""

import json
import unittest
from unittest.mock import MagicMock

from intelligence.compatibility.compatibility_extractor import CompatibilityExtractor


class TestCompatibilityExtractor(unittest.TestCase):
    """Test cases for CompatibilityExtractor using a mocked AdaptionClient."""

    def setUp(self) -> None:
        self.mock_llm = MagicMock()
        self.extractor = CompatibilityExtractor(llm_client=self.mock_llm)

    def test_extract_multiple_technologies_with_source(self) -> None:
        self.mock_llm.generate_content.return_value = json.dumps(
            [
                {
                    "technology_name": "FastAPI",
                    "technology_type": "framework",
                    "version": "0.115.0",
                    "dependencies": ["pydantic>=2.0"],
                    "compatibility_constraints": ["Python >= 3.8"],
                    "known_issues": [],
                    "known_fixes": [],
                    "related_technologies": ["Uvicorn"],
                },
                {
                    "technology_name": "ChromaDB",
                    "technology_type": "vector_database",
                    "version": None,
                    "dependencies": [],
                    "compatibility_constraints": ["Requires sqlite3 >= 3.35"],
                    "known_issues": ["Windows file lock on cleanup"],
                    "known_fixes": ["Call system.stop() before cleanup"],
                    "related_technologies": ["SQLite"],
                },
            ]
        )

        records = self.extractor.extract_compatibility(
            text="FastAPI 0.115.0 with pydantic>=2.0. ChromaDB requires sqlite3>=3.35.",
            document_id="doc_compat_1",
            filename="compat.md",
            page_number=3,
        )

        self.assertEqual(len(records), 2)
        self.assertEqual(records[0]["technology_name"], "FastAPI")
        self.assertEqual(records[0]["version"], "0.115.0")
        self.assertEqual(records[0]["source"]["document_id"], "doc_compat_1")
        self.assertEqual(records[0]["source"]["filename"], "compat.md")
        self.assertEqual(records[0]["source"]["page_number"], 3)

        self.assertEqual(records[1]["technology_name"], "ChromaDB")
        self.assertIsNone(records[1]["version"])
        self.assertEqual(records[1]["known_fixes"], ["Call system.stop() before cleanup"])

    def test_malformed_json_raises_value_error(self) -> None:
        self.mock_llm.generate_content.return_value = "invalid json {"
        with self.assertRaises(ValueError):
            self.extractor.extract_compatibility("Some text")

    def test_api_error_raises_runtime_error(self) -> None:
        self.mock_llm.generate_content.side_effect = RuntimeError("API error")
        with self.assertRaises(RuntimeError):
            self.extractor.extract_compatibility("Some text")

    def test_empty_text_raises_value_error(self) -> None:
        with self.assertRaises(ValueError):
            self.extractor.extract_compatibility("   ")


if __name__ == "__main__":
    unittest.main()
