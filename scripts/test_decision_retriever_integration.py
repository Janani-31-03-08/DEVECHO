"""Standalone integration test script for DecisionStore + DecisionRetriever + AdaptionClient."""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

# Ensure project root is on sys.path when executed directly
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ai_engine.embeddings.embedding_service import EmbeddingService
from ai_engine.generation.adaption_client import AdaptionClient
from ai_engine.retrieval.semantic_retriever import SemanticRetriever
from ai_engine.vector_store.chroma_manager import ChromaDBManager
from intelligence.decision_memory.decision_retriever import (
    INSUFFICIENT_DECISION_CONTEXT,
    DecisionRetriever,
)
from intelligence.decision_memory.decision_store import DecisionStore


def main() -> None:
    sample_decisions = [
        {
            "decision_id": "adr_001_decision_1",
            "decision_title": "Select PostgreSQL as primary relational database",
            "chosen_technology": "PostgreSQL",
            "alternatives_considered": ["MySQL", "MongoDB"],
            "reason_for_selection": "Strong ACID compliance and native JSONB support.",
            "trade_offs": ["Higher operational overhead than SQLite"],
            "decision_date": "2026-10-01",
            "related_project": "DEV ECHO",
            "source": {
                "document_id": "adr_001",
                "filename": "adr_001_database.md",
                "page_number": 1,
            },
        }
    ]

    embedding_service = EmbeddingService()
    temp_dir = tempfile.TemporaryDirectory()
    chroma_manager = ChromaDBManager(
        persist_directory=temp_dir.name,
        collection_name="dev_echo_decision_integration_test",
    )

    try:
        decision_store = DecisionStore(
            embedding_service=embedding_service,
            chroma_manager=chroma_manager,
        )
        decision_store.add_decisions(sample_decisions)

        semantic_retriever = SemanticRetriever(
            embedding_service=embedding_service,
            chroma_manager=chroma_manager,
        )
        adaption_client = AdaptionClient()
        decision_retriever = DecisionRetriever(
            retriever=semantic_retriever,
            llm_client=adaption_client,
        )

        # 1. Grounded decision query
        query = "Why was PostgreSQL selected?"
        result = decision_retriever.answer_decision_query(query=query, top_k=3)
        print(f"Query:  {query}")
        print(f"Status: {result['status']}")
        print(f"Answer: {result['answer']}")
        print(f"Sources: {result['sources']}\n")

        assert result["status"] == "success"
        assert "postgresql" in result["answer"].lower()
        assert len(result["sources"]) > 0

        # 2. Insufficient context query
        unrelated_query = "What Kubernetes ingress controller was chosen?"
        unrelated_result = decision_retriever.answer_decision_query(
            query=unrelated_query, top_k=3
        )
        print(f"Unrelated Query: {unrelated_query}")
        print(f"Status: {unrelated_result['status']}")
        print(f"Answer: {unrelated_result['answer']}\n")

        assert (
            unrelated_result["status"] == "insufficient_context"
            or INSUFFICIENT_DECISION_CONTEXT.lower() in unrelated_result["answer"].lower()
        )
        print("SUCCESS: DecisionRetriever integration test passed.")
    finally:
        chroma_manager.close()
        temp_dir.cleanup()


if __name__ == "__main__":
    main()
