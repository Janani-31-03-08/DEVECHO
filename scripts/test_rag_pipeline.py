"""Standalone end-to-end RAG integration test script for DEV ECHO."""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

# Ensure project root is on sys.path when executed directly
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ai_engine.embeddings.embedding_service import EmbeddingService
from ai_engine.generation.answer_generator import AnswerGenerator
from ai_engine.generation.gemini_client import GeminiClient
from ai_engine.retrieval.semantic_retriever import SemanticRetriever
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
                "page_number": 1,
            },
        },
        {
            "chunk_id": 0,
            "text": "Parameterized queries fixed the SQL injection vulnerability.",
            "metadata": {
                "document_id": "doc_sql_fix",
                "filename": "login_security_fix.md",
                "category": "Solution / Fix",
                "page_number": 1,
            },
        },
        {
            "chunk_id": 0,
            "text": "The project uses React 19 and FastAPI.",
            "metadata": {
                "document_id": "doc_stack",
                "filename": "architecture_overview.md",
                "category": "Architecture / Design",
                "page_number": 1,
            },
        },
    ]

    question = "How was the SQL injection issue fixed?"

    embedding_service = EmbeddingService()
    temp_dir = tempfile.TemporaryDirectory()
    chroma_manager = ChromaDBManager(
        persist_directory=temp_dir.name,
        collection_name="dev_echo_rag_integration_test",
    )

    try:
        texts = [doc["text"] for doc in documents]
        embeddings = embedding_service.embed_texts(texts)
        chroma_manager.add_chunks(documents, embeddings)

        retriever = SemanticRetriever(
            embedding_service=embedding_service,
            chroma_manager=chroma_manager,
        )
        gemini_client = GeminiClient()
        answer_generator = AnswerGenerator(
            retriever=retriever,
            gemini_client=gemini_client,
        )

        result = answer_generator.generate_answer(query=question, top_k=3)

        source_filenames = [
            src.get("filename") for src in result.get("sources", []) if src.get("filename")
        ]

        print(f"Question: {question}\n")
        print(f"Status:   {result.get('status')}")
        print(f"Answer:   {result.get('answer')}\n")
        print(f"Sources:  {source_filenames}\n")

        assert result.get("status") == "success", (
            f"Expected status 'success', got: {result.get('status')}"
        )
        assert "parameterized" in result.get("answer", "").lower(), (
            f"Expected answer to mention parameterized queries, got: {result.get('answer')}"
        )
        assert len(source_filenames) > 0, "Expected non-empty source filenames."

        print("SUCCESS: End-to-end RAG pipeline generated a grounded answer with sources.")
    finally:
        chroma_manager.close()
        temp_dir.cleanup()


if __name__ == "__main__":
    main()
