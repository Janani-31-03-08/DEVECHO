"""Unit tests for ai_engine.document_ai.classifier."""

import unittest

from ai_engine.document_ai.classifier import UNCATEGORIZED, classify_document


class TestDocumentClassifier(unittest.TestCase):
    """Test cases for rule-based document classification."""

    def test_bug_report(self) -> None:
        text = (
            "Bug report: Application crash with ValueError exception and traceback. "
            "Steps to reproduce: open dashboard. Expected behavior vs actual behavior."
        )
        result = classify_document(text)
        self.assertEqual(result["category"], "Bug Report")
        self.assertGreater(result["confidence"], 0.5)
        self.assertIn("bug", result["matched_keywords"])
        self.assertIn("traceback", result["matched_keywords"])

    def test_solution_fix(self) -> None:
        text = (
            "Root cause identified and fixed in the latest hotfix patch. "
            "The issue is resolved with a temporary workaround."
        )
        result = classify_document(text)
        self.assertEqual(result["category"], "Solution / Fix")
        self.assertGreater(result["confidence"], 0.5)
        self.assertIn("root cause", result["matched_keywords"])
        self.assertIn("fixed", result["matched_keywords"])

    def test_technical_decision(self) -> None:
        text = (
            "ADR 004: Technical decision on vector store. Alternatives considered "
            "with pros and cons, trade-off rationale, and chosen consequences."
        )
        result = classify_document(text)
        self.assertEqual(result["category"], "Technical Decision")
        self.assertGreater(result["confidence"], 0.5)
        self.assertIn("adr", result["matched_keywords"])
        self.assertIn("rationale", result["matched_keywords"])

    def test_architecture_design(self) -> None:
        text = (
            "System design and microservice architecture diagram showing "
            "component data flow, schema, and scalability."
        )
        result = classify_document(text)
        self.assertEqual(result["category"], "Architecture / Design")
        self.assertGreater(result["confidence"], 0.5)
        self.assertIn("architecture", result["matched_keywords"])
        self.assertIn("data flow", result["matched_keywords"])

    def test_project_documentation(self) -> None:
        text = (
            "README: Project documentation and getting started guide. "
            "Includes installation, setup, configuration, and usage."
        )
        result = classify_document(text)
        self.assertEqual(result["category"], "Project Documentation")
        self.assertGreater(result["confidence"], 0.5)
        self.assertIn("readme", result["matched_keywords"])
        self.assertIn("installation", result["matched_keywords"])

    def test_dependencies_versions(self) -> None:
        text = (
            "Updated pip package dependencies and requirements. "
            "Checked version compatibility and deprecated changelog notes."
        )
        result = classify_document(text)
        self.assertEqual(result["category"], "Dependencies / Versions")
        self.assertGreater(result["confidence"], 0.5)
        self.assertIn("dependencies", result["matched_keywords"])
        self.assertIn("version", result["matched_keywords"])

    def test_empty_input(self) -> None:
        result = classify_document("   ")
        self.assertEqual(result["category"], UNCATEGORIZED)
        self.assertEqual(result["confidence"], 0.0)
        self.assertEqual(result["matched_keywords"], [])
        self.assertTrue(all(score == 0 for score in result["all_scores"].values()))

    def test_invalid_input(self) -> None:
        result = classify_document(None)  # type: ignore[arg-type]
        self.assertEqual(result["category"], UNCATEGORIZED)
        self.assertEqual(result["confidence"], 0.0)
        self.assertEqual(result["matched_keywords"], [])

    def test_ambiguous_input(self) -> None:
        # Equal 1-keyword match in Bug Report ("bug") and Solution / Fix ("fix")
        result = classify_document("We found a bug and applied a fix.")
        self.assertEqual(result["category"], UNCATEGORIZED)
        self.assertEqual(result["matched_keywords"], [])
        self.assertEqual(result["all_scores"]["Bug Report"], 1)
        self.assertEqual(result["all_scores"]["Solution / Fix"], 1)


if __name__ == "__main__":
    unittest.main()
