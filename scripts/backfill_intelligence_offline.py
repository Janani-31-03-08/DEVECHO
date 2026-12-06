"""Offline deterministic backfill script for Decision Memory and Compatibility Intelligence.

Default mode is DRY RUN (no ChromaDB writes). Pass --apply to persist records.
Never calls AdaptionClient or any external AI API.
"""

from __future__ import annotations

import argparse
import sqlite3
import sys
from pathlib import Path
from typing import Any, Dict, List

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_ROOT = PROJECT_ROOT / "PROJECT-ECHO-BACKEND" / "PROJECT-ECHO-BACKEND"
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ai_engine.document_ai.text_extractor import extract_text
from ai_engine.embeddings.embedding_service import EmbeddingService
from ai_engine.vector_store.chroma_manager import ChromaDBManager
from intelligence.compatibility.compatibility_extractor import CompatibilityExtractor
from intelligence.compatibility.compatibility_store import CompatibilityStore
from intelligence.decision_memory.decision_extractor import DecisionExtractor
from intelligence.decision_memory.decision_store import DecisionStore


def run_backfill(
    apply: bool = False,
    db_path: Path = BACKEND_ROOT / "echo_memory.db",
    chroma_dir: Path = BACKEND_ROOT / "chroma_db",
) -> Dict[str, Any]:
    """Scan existing processed documents and optionally store extracted records."""
    if not db_path.exists():
        raise FileNotFoundError(f"Database not found: {db_path}")

    conn = sqlite3.connect(str(db_path))
    try:
        rows = conn.execute(
            "SELECT id, filename, file_path FROM documents WHERE status = 'processed'"
        ).fetchall()
    finally:
        conn.close()

    all_decisions: List[Dict[str, Any]] = []
    all_compat: List[Dict[str, Any]] = []

    for doc_id, filename, file_path in rows:
        path = Path(file_path)
        if not path.is_absolute():
            path = BACKEND_ROOT / path
        if not path.exists():
            continue

        extracted = extract_text(path)
        text = extracted.get("text", "")
        if not text:
            continue

        decisions = DecisionExtractor.extract_decisions_offline(
            text=text, document_id=str(doc_id), filename=filename
        )
        compat = CompatibilityExtractor.extract_compatibility_offline(
            text=text, document_id=str(doc_id), filename=filename
        )
        all_decisions.extend(decisions)
        all_compat.extend(compat)

        print(
            f"[Doc {doc_id}] {filename}: {len(decisions)} decision(s), {len(compat)} compatibility record(s)"
        )

    if not apply:
        print(
            f"\nDRY RUN COMPLETE: {len(all_decisions)} decision(s) and "
            f"{len(all_compat)} compatibility record(s) previewed. No changes written."
        )
        return {
            "mode": "dry_run",
            "decisions_count": len(all_decisions),
            "compatibility_count": len(all_compat),
        }

    print(
        "\nWARNING: --apply specified. Writing extracted records to ChromaDB..."
    )
    embedding_service = EmbeddingService()
    chroma_manager = ChromaDBManager(persist_directory=str(chroma_dir))
    try:
        if all_decisions:
            DecisionStore(embedding_service, chroma_manager).add_decisions(all_decisions)
        if all_compat:
            CompatibilityStore(embedding_service, chroma_manager).add_records(all_compat)
    finally:
        chroma_manager.close()

    print(
        f"APPLIED: Stored {len(all_decisions)} decision(s) and {len(all_compat)} compatibility record(s)."
    )
    return {
        "mode": "apply",
        "decisions_count": len(all_decisions),
        "compatibility_count": len(all_compat),
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Offline deterministic backfill for Decision Memory & Compatibility Intelligence."
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Persist extracted records to ChromaDB (default is dry-run).",
    )
    args = parser.parse_args()
    run_backfill(apply=args.apply)


if __name__ == "__main__":
    main()
