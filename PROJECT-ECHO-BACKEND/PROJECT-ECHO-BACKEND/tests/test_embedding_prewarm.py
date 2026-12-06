"""Unit tests for embedding model pre-warming and cached reuse."""

from unittest.mock import MagicMock

import app.intelligence.evidence_qa as evidence_qa


def test_prewarm_and_cached_reuse(monkeypatch):
    mock_service = MagicMock()
    mock_service.load_model.return_value = "mock_model"

    monkeypatch.setattr(evidence_qa, "_cached_embedding_service", mock_service)
    monkeypatch.setattr(evidence_qa, "_cached_chroma_manager", MagicMock(persist_directory="test_dir"))

    assert evidence_qa.prewarm_embedding_model() is True
    mock_service.load_model.assert_called_once()

    r1 = evidence_qa._get_retriever()
    r2 = evidence_qa._get_retriever()
    assert r1.embedding_service is r2.embedding_service


def test_prewarm_failure_returns_false(monkeypatch):
    mock_service = MagicMock()
    mock_service.load_model.side_effect = RuntimeError("Model load failed")

    monkeypatch.setattr(evidence_qa, "_cached_embedding_service", mock_service)
    monkeypatch.setattr(evidence_qa, "_cached_chroma_manager", MagicMock(persist_directory="test_dir"))

    assert evidence_qa.prewarm_embedding_model() is False


def test_get_chroma_manager_reuses_instance(monkeypatch, tmp_path):
    monkeypatch.setattr(evidence_qa, "_cached_chroma_manager", None)
    dir_a = str(tmp_path / "chroma_a")
    m1 = evidence_qa.get_chroma_manager(dir_a)
    m2 = evidence_qa.get_chroma_manager(dir_a)
    assert m1 is m2
    m1.close()
