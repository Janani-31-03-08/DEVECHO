"""Unit tests for offline deterministic Decision & Compatibility extractors and backfill dry-run."""

import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from intelligence.compatibility.compatibility_extractor import CompatibilityExtractor
from intelligence.decision_memory.decision_extractor import DecisionExtractor
from scripts.backfill_intelligence_offline import run_backfill


class TestOfflineExtractors(unittest.TestCase):
    """Tests for deterministic offline extraction without AdaptionClient."""

    def test_valid_decision_evidence(self) -> None:
        text = "ADR-001: We selected PostgreSQL for ACID compliance."
        decisions = DecisionExtractor.extract_decisions_offline(
            text=text, document_id="4", filename="adr.txt", page_number=1
        )
        self.assertEqual(len(decisions), 1)
        self.assertEqual(decisions[0]["source"]["document_id"], "4")
        self.assertEqual(decisions[0]["source"]["filename"], "adr.txt")
        self.assertEqual(decisions[0]["source"]["page_number"], 1)

    def test_ignores_procedural_false_positives(self) -> None:
        text = (
            "Save the file to he selected location.\n"
            "Packet Capture | Interface selected and capture started | Packets visible in real time\n"
            "File Reopened | File → Open → selected file | All packets reloaded for analysis"
        )
        decisions = DecisionExtractor.extract_decisions_offline(
            text=text, document_id="2", filename="dcn.docx"
        )
        self.assertEqual(decisions, [])

    def test_explicit_decision_with_rationale(self) -> None:
        text = "We decided to use Redis instead of Memcached due to sub-millisecond caching latency."
        decisions = DecisionExtractor.extract_decisions_offline(
            text=text, document_id="3", filename="arch.txt"
        )
        self.assertEqual(len(decisions), 1)
        self.assertEqual(decisions[0]["chosen_technology"], "Redis")
        self.assertEqual(decisions[0]["alternatives_considered"], ["Memcached"])
        self.assertEqual(
            decisions[0]["reason_for_selection"], "sub-millisecond caching latency"
        )

    def test_compatibility_constraints_and_react_router(self) -> None:
        text = "React 19.0.0 works with Vite 6.0.0 and React Router 7.1.0. FastAPI 0.115.0 requires Python >= 3.8."
        records = CompatibilityExtractor.extract_compatibility_offline(
            text=text, document_id="4", filename="stack.txt"
        )
        by_name = {r["technology_name"]: r for r in records}
        self.assertIn("React Router", by_name)
        self.assertEqual(by_name["React Router"]["version"], "7.1.0")
        self.assertIn("Python", by_name)
        self.assertIsNone(by_name["Python"]["version"])
        self.assertEqual(by_name["Python"]["compatibility_constraints"], ["Python >= 3.8"])
        self.assertIn("FastAPI", by_name["Python"]["related_technologies"])

    def test_valid_compatibility_evidence(self) -> None:
        text = "FastAPI 0.115.0 requires Python >= 3.8 and Pydantic >= 2.0."
        records = CompatibilityExtractor.extract_compatibility_offline(
            text=text, document_id="4", filename="stack.txt", page_number=2
        )
        names = {r["technology_name"] for r in records}
        self.assertIn("FastAPI", names)
        self.assertIn("Python", names)
        self.assertIn("Pydantic", names)

    def test_ignores_ip_addresses_and_cli_commands(self) -> None:
        text = "Run ping 8.8.8.8 -n 5 or tracert 192.168.1.1 to test connectivity."
        records = CompatibilityExtractor.extract_compatibility_offline(
            text=text, document_id="2", filename="dcn.docx"
        )
        self.assertEqual(records, [])

    def test_unrelated_text_produces_zero_records(self) -> None:
        text = "The team met on Monday to discuss sprint velocity and lunch."
        self.assertEqual(
            DecisionExtractor.extract_decisions_offline(text, "1", "notes.txt"), []
        )
        self.assertEqual(
            CompatibilityExtractor.extract_compatibility_offline(text, "1", "notes.txt"),
            [],
        )

    def test_duplicate_suppression(self) -> None:
        text = "Decision: Use React 19.\nDecision: Use React 19."
        decisions = DecisionExtractor.extract_decisions_offline(text, "1", "ui.txt")
        self.assertEqual(len(decisions), 1)

    def test_dry_run_does_not_write_to_chromadb_or_call_adaption(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            doc_file = tmp_path / "sample.txt"
            doc_file.write_text(
                "ADR-002: We selected ChromaDB.\nFastAPI 0.115.0 requires Python >= 3.8.",
                encoding="utf-8",
            )
            db_path = tmp_path / "test.db"
            conn = sqlite3.connect(str(db_path))
            conn.execute(
                "CREATE TABLE documents (id INTEGER PRIMARY KEY, filename TEXT, file_path TEXT, status TEXT)"
            )
            conn.execute(
                "INSERT INTO documents (id, filename, file_path, status) VALUES (1, 'sample.txt', ?, 'processed')",
                (str(doc_file),),
            )
            conn.commit()
            conn.close()

            with patch("ai_engine.generation.adaption_client.AdaptionClient") as mock_adaption:
                with patch("scripts.backfill_intelligence_offline.ChromaDBManager") as mock_chroma:
                    res = run_backfill(
                        apply=False,
                        db_path=db_path,
                        chroma_dir=tmp_path / "chroma",
                    )

            self.assertEqual(res["mode"], "dry_run")
            self.assertGreaterEqual(res["decisions_count"], 1)
            self.assertGreaterEqual(res["compatibility_count"], 1)
            mock_adaption.assert_not_called()
            mock_chroma.assert_not_called()


if __name__ == "__main__":
    unittest.main()
