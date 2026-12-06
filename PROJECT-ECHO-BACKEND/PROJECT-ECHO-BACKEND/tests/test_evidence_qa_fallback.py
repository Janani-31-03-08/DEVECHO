"""Unit tests for EvidenceQAEngine._fallback_answer."""

from app.intelligence.evidence_qa import EvidenceQAEngine


def test_fallback_ranks_relevant_sentences_and_preserves_citations():
    sources = [
        {
            "document_name": "DEV-ECHO ARCHITECTURE KNOWLEDGE.txt",
            "excerpt": (
                "The frontend is built with React 19 and Vite. "
                "ChromaDB is used for persistent local vector storage and semantic retrieval."
            ),
        }
    ]
    answer = EvidenceQAEngine._fallback_answer(
        sources, question="What is ChromaDB used for in DEV-ECHO?"
    )
    assert "## Direct Answer" in answer
    assert "## Evidence & Citations" in answer
    assert "DEV-ECHO ARCHITECTURE KNOWLEDGE.txt" in answer
    assert "ChromaDB is used for persistent local vector storage" in answer


def test_fallback_skips_question_headings():
    sources = [
        {
            "document_name": "faq.txt",
            "excerpt": (
                "How do I save captured packets?\n"
                "Packets are saved using File -> Save As in .pcapng format."
            ),
        }
    ]
    answer = EvidenceQAEngine._fallback_answer(
        sources, question="How do I save captured packets?"
    )
    assert "How do I save captured packets?" not in answer
    assert "Packets are saved using File -> Save As in .pcapng format." in answer


def test_fallback_groups_duplicate_source_filenames():
    sources = [
        {
            "document_name": "arch.txt",
            "excerpt": "ChromaDB stores 384-dimensional embeddings for fast semantic search.",
        },
        {
            "document_name": "arch.txt",
            "excerpt": "FastAPI serves the REST API endpoints.",
        },
    ]
    answer = EvidenceQAEngine._fallback_answer(sources, question="What does ChromaDB store?")
    assert answer.count("- **arch.txt**") == 1


def test_fallback_skips_incomplete_mid_sentence_fragments():
    sources = [
        {
            "document_name": "notes.txt",
            "excerpt": "and then it continues mid-sentence. ChromaDB handles vector indexing.",
        }
    ]
    answer = EvidenceQAEngine._fallback_answer(sources, question="What handles vector indexing?")
    assert "and then it continues mid-sentence" not in answer
    assert "ChromaDB handles vector indexing." in answer


def test_fallback_insufficient_evidence():
    answer = EvidenceQAEngine._fallback_answer([], question="What is ChromaDB?")
    assert "Insufficient evidence" in answer
