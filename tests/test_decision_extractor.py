"""Unit tests for intelligence.decision_memory.decision_extractor."""

import json
import unittest
from unittest.mock import MagicMock

from intelligence.decision_memory.decision_extractor import DecisionExtractor


class TestDecisionExtractor(unittest.TestCase):
    """Test cases for DecisionExtractor using a mocked GeminiClient."""

    def setUp(self) -> None:
        self.mock_gemini = MagicMock()
        self.extractor = DecisionExtractor(gemini_client=self.mock_gemini)

    def test_extract_single_decision_with_source(self) -> None:
        self.mock_gemini.generate_content.return_value = json.dumps(
            [
                {
                    "decision_title": "Select PostgreSQL for primary database",
                    "chosen_technology": "PostgreSQL",
                    "alternatives_considered": ["MySQL", "MongoDB"],
                    "reason_for_selection": "Strong ACID compliance and JSONB support.",
                    "trade_offs": ["Higher operational overhead than SQLite"],
                    "decision_date": "2026-10-01",
                    "related_project": "DEV ECHO",
                }
            ]
        )

        decisions = self.extractor.extract_decisions(
            text="ADR 001: We chose PostgreSQL over MySQL and MongoDB.",
            document_id="adr_001",
            filename="adr_001.md",
            page_number=2,
        )

        self.assertEqual(len(decisions), 1)
        d = decisions[0]
        self.assertEqual(d["decision_id"], "adr_001_decision_1")
        self.assertEqual(d["chosen_technology"], "PostgreSQL")
        self.assertEqual(d["alternatives_considered"], ["MySQL", "MongoDB"])
        self.assertEqual(d["source"]["document_id"], "adr_001")
        self.assertEqual(d["source"]["filename"], "adr_001.md")
        self.assertEqual(d["source"]["page_number"], 2)

    def test_extract_multiple_decisions_and_missing_fields(self) -> None:
        self.mock_gemini.generate_content.return_value = """```json
        [
            {"decision_title": "Use FastAPI", "chosen_technology": "FastAPI"},
            {"decision_title": "Use ChromaDB", "chosen_technology": "ChromaDB"}
        ]
        ```"""

        decisions = self.extractor.extract_decisions(
            text="We use FastAPI and ChromaDB.",
            document_id="doc_2",
            filename="stack.md",
        )

        self.assertEqual(len(decisions), 2)
        self.assertEqual(decisions[0]["decision_id"], "doc_2_decision_1")
        self.assertEqual(decisions[1]["decision_id"], "doc_2_decision_2")
        self.assertIsNone(decisions[0]["decision_date"])
        self.assertEqual(decisions[0]["alternatives_considered"], [])
        self.assertEqual(decisions[0]["trade_offs"], [])

    def test_malformed_json_raises_value_error(self) -> None:
        self.mock_gemini.generate_content.return_value = "Not valid JSON {"
        with self.assertRaises(ValueError):
            self.extractor.extract_decisions("Some text")

    def test_gemini_api_error_raises_runtime_error(self) -> None:
        self.mock_gemini.generate_content.side_effect = RuntimeError("API down")
        with self.assertRaises(RuntimeError):
            self.extractor.extract_decisions("Some text")

    def test_empty_text_raises_value_error(self) -> None:
        with self.assertRaises(ValueError):
            self.extractor.extract_decisions("   ")


if __name__ == "__main__":
    unittest.main()
