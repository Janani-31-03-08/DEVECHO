"""Standalone integration test script for the DEV ECHO embedding + ChromaDB pipeline."""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

# Ensure project root is on sys.path when executed directly
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ai_engine.embeddings.embedding_service import EmbeddingService
from ai_engine.vector_store.chroma_manager import ChromaDBManager


def main() -> None:
    documents = [
        {
            "chunk_id": 0,
            "text": "A SQL injection vulnerability was found in the login endpoint.",
            "metadata": {
                "document_id": "doc_sql_bug",
                "filename": "login_security_report.md",
                "category": "Bug Report",
            },
        },
        {
            "chunk_id": 0,
            "text": "Parameterized queries fixed the SQL injection vulnerability.",
            "metadata": {
                "document_id": "doc_sql_fix",
                "filename": "login_security_fix.md",
                "category": "Solution / Fix",
            },
        },
        {
            "chunk_id": 0,
            "text": "The project uses React 19 and FastAPI.",
            "metadata": {
                "document_id": "doc_stack",
                "filename": "architecture_overview.md",
                "category": "Architecture / Design",
            },
        },
    ]

    query = "How was the SQL injection issue fixed?"

    embedding_service = EmbeddingService()
    temp_dir = tempfile.TemporaryDirectory()
    manager = ChromaDBManager(
        persist_directory=temp_dir.name,
        collection_name="dev_echo_integration_test",
    )

    try:
        texts = [doc["text"] for doc in documents]
        embeddings = embedding_service.embed_texts(texts)
        manager.add_chunks(documents, embeddings)

        query_embedding = embedding_service.embed_text(query)
        results = manager.search(query_embedding=query_embedding, top_k=3)

        print(f"Query: {query}\n")
        for idx, item in enumerate(results, start=1):
            print(f"Result #{idx}:")
            print(f"  Text:     {item['text']}")
            print(f"  Metadata: {item['metadata']}")
            print(f"  Distance: {item['distance']:.4f}\n")

        assert results, "Expected at least one search result."
        top_result = results[0]
        assert "Parameterized queries" in top_result["text"], (
            f"Expected parameterized queries document as top result, got: {top_result['text']}"
        )
        print("SUCCESS: Parameterized queries document retrieved as the most relevant result.")
    finally:
        manager.close()
        temp_dir.cleanup()


if __name__ == "__main__":
    main()
