"""API tests for Decision Memory integration in PROJECT-ECHO-BACKEND."""

import io
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from ai_engine.embeddings.embedding_service import EmbeddingService
from ai_engine.vector_store.chroma_manager import ChromaDBManager
from app.config import get_settings
from app.database import Base, get_db
from app.main import app
from intelligence.decision_memory.decision_store import DecisionStore


@pytest.fixture()
def client(tmp_path: Path, monkeypatch):
    db_file = tmp_path / "test_decision_memory.db"
    engine = create_engine(
        f"sqlite:///{db_file}", connect_args={"check_same_thread": False}
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    settings = get_settings()
    monkeypatch.setattr(settings, "upload_dir", str(tmp_path / "uploads"))
    monkeypatch.setattr(settings, "chroma_persist_dir", str(tmp_path / "chroma"))
    monkeypatch.setattr(settings, "enable_decision_extraction", False)

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


def test_list_and_get_decisions_empty(client: TestClient):
    resp = client.get("/api/intelligence/decisions")
    assert resp.status_code == 200
    assert resp.json() == []

    missing_resp = client.get("/api/intelligence/decisions/nonexistent_id")
    assert missing_resp.status_code == 404


def test_list_get_and_query_decisions(client: TestClient):
    settings = get_settings()
    manager = ChromaDBManager(persist_directory=settings.chroma_persist_dir)
    store = DecisionStore(EmbeddingService(), manager)
    store.add_decisions(
        [
            {
                "decision_id": "adr_1_decision_1",
                "decision_title": "Select PostgreSQL",
                "chosen_technology": "PostgreSQL",
                "alternatives_considered": ["MySQL"],
                "reason_for_selection": "ACID compliance",
                "trade_offs": ["Higher ops overhead"],
                "decision_date": "2026-10-01",
                "related_project": "DEV ECHO",
                "source": {
                    "document_id": "1",
                    "filename": "adr_001.md",
                    "page_number": 2,
                },
            }
        ]
    )
    manager.close()

    list_resp = client.get("/api/intelligence/decisions")
    assert list_resp.status_code == 200
    items = list_resp.json()
    assert len(items) == 1
    assert items[0]["decision_id"] == "adr_1_decision_1"
    assert items[0]["filename"] == "adr_001.md"

    detail_resp = client.get("/api/intelligence/decisions/adr_1_decision_1")
    assert detail_resp.status_code == 200
    assert detail_resp.json()["chosen_technology"] == "PostgreSQL"

    mock_adaption = MagicMock()
    mock_adaption.generate_content.return_value = (
        "PostgreSQL was selected for ACID compliance (adr_001.md, page 2)."
    )
    with patch("ai_engine.generation.adaption_client.AdaptionClient", return_value=mock_adaption):
        query_resp = client.post(
            "/api/intelligence/decisions/query",
            json={"query": "Why was PostgreSQL selected?", "top_k": 3},
        )

    assert query_resp.status_code == 200
    data = query_resp.json()
    assert data["status"] == "success"
    assert "PostgreSQL" in data["answer"]
    assert data["sources"][0]["filename"] == "adr_001.md"


def test_query_decisions_insufficient_context(client: TestClient):
    mock_adaption = MagicMock()
    with patch("ai_engine.generation.adaption_client.AdaptionClient", return_value=mock_adaption):
        resp = client.post(
            "/api/intelligence/decisions/query",
            json={"query": "Why was Redis selected?", "top_k": 3},
        )

    assert resp.status_code == 200
    assert resp.json()["status"] == "insufficient_context"
    mock_adaption.generate_content.assert_not_called()


def test_upload_with_disabled_decision_extraction(client: TestClient):
    files = {"file": ("notes.txt", io.BytesIO(b"ADR: Use FastAPI."), "text/plain")}
    with patch("app.services.ingestion_service.DecisionExtractor") as mock_extractor:
        resp = client.post("/api/documents/upload", files=files)
    assert resp.status_code == 201
    mock_extractor.assert_not_called()
