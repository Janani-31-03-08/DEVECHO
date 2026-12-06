"""Standalone end-to-end integration test for DEV ECHO Compatibility Intelligence."""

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
from intelligence.compatibility.compatibility_checker import (
    INSUFFICIENT_COMPATIBILITY_CONTEXT,
    CompatibilityChecker,
)
from intelligence.compatibility.compatibility_extractor import CompatibilityExtractor
from intelligence.compatibility.compatibility_retriever import CompatibilityRetriever
from intelligence.compatibility.compatibility_store import CompatibilityStore


def main() -> None:
    sample_doc = (
        "Backend Stack Compatibility Notes (v2.1):\n"
        "- FastAPI 0.115.0 is used for the REST API layer and requires Pydantic >= 2.0.\n"
        "- Pydantic 2.9.2 is installed and fully compatible with FastAPI 0.115.0.\n"
        "- Known issue: Pydantic v1 models fail validation under FastAPI 0.115.0 unless migrated.\n"
        "- Known fix: Migrate BaseModel schemas to Pydantic v2 syntax."
    )

    temp_dir = tempfile.TemporaryDirectory()
    chroma_manager = ChromaDBManager(
        persist_directory=temp_dir.name,
        collection_name="dev_echo_compat_integration_test",
    )

    try:
        print("Step 1: Initializing AdaptionClient and extracting compatibility records...")
        adaption_client = AdaptionClient()
        extractor = CompatibilityExtractor(llm_client=adaption_client)
        records = extractor.extract_compatibility(
            text=sample_doc,
            document_id="compat_doc_001",
            filename="backend_compatibility.md",
            page_number=1,
        )
        print(f"  Extracted {len(records)} compatibility record(s).")
        assert len(records) > 0, "Expected at least one extracted compatibility record."

        print("Step 2: Generating embeddings and storing records in temporary ChromaDB...")
        embedding_service = EmbeddingService()
        store = CompatibilityStore(
            embedding_service=embedding_service,
            chroma_manager=chroma_manager,
        )
        store.add_records(records)
        print(f"  Stored {chroma_manager.get_collection_count()} record(s) in ChromaDB.")

        print("Step 3: Initializing SemanticRetriever, CompatibilityChecker, and CompatibilityRetriever...")
        semantic_retriever = SemanticRetriever(
            embedding_service=embedding_service,
            chroma_manager=chroma_manager,
        )
        checker = CompatibilityChecker(
            retriever=semantic_retriever,
            llm_client=adaption_client,
        )
        compat_retriever = CompatibilityRetriever(compatibility_checker=checker)

        print("Step 4: Querying compatibility of FastAPI and Pydantic...")
        query = "Are the recorded versions of FastAPI and Pydantic compatible? Explain the evidence."
        result = compat_retriever.query_compatibility(query=query, top_k=5)
        print(f"  Status:  {result['status']}")
        print(f"  Answer:  {result['answer']}")
        print(f"  Sources: {result['sources']}\n")

        assert result["status"] == "success", f"Expected success, got {result['status']}"
        assert result["answer"].strip(), "Expected non-empty answer."
        assert len(result["sources"]) > 0, "Expected non-empty sources."
        assert result["sources"][0]["filename"] == "backend_compatibility.md"
        assert result["sources"][0]["document_id"] == "compat_doc_001"

        print("Step 5: Querying unrelated topic to verify insufficient_context...")
        unrelated_query = "Which Kubernetes ingress controller was selected?"
        unrelated_result = compat_retriever.query_compatibility(
            query=unrelated_query, top_k=5
        )
        print(f"  Status: {unrelated_result['status']}")
        print(f"  Answer: {unrelated_result['answer']}\n")

        assert (
            unrelated_result["status"] == "insufficient_context"
            or INSUFFICIENT_COMPATIBILITY_CONTEXT.lower()
            in unrelated_result["answer"].lower()
        ), f"Expected insufficient_context, got {unrelated_result['status']}"

        print("PASS: Compatibility Intelligence end-to-end integration test succeeded.")
    except Exception as exc:
        print(f"FAIL: Compatibility Intelligence integration test failed: {exc}")
        raise
    finally:
        chroma_manager.close()
        temp_dir.cleanup()


if __name__ == "__main__":
    main()
