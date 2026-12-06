"""API tests for Compatibility Intelligence integration in PROJECT-ECHO-BACKEND."""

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
from intelligence.compatibility.compatibility_store import CompatibilityStore


@pytest.fixture()
def client(tmp_path: Path, monkeypatch):
    db_file = tmp_path / "test_compatibility.db"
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
    monkeypatch.setattr(settings, "enable_compatibility_extraction", False)

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


def test_list_and_get_compatibility_empty(client: TestClient):
    resp = client.get("/api/intelligence/compatibility")
    assert resp.status_code == 200
    assert resp.json() == []

    missing_resp = client.get("/api/intelligence/compatibility/nonexistent_id")
    assert missing_resp.status_code == 404


def test_list_get_and_query_compatibility(client: TestClient):
    settings = get_settings()
    manager = ChromaDBManager(persist_directory=settings.chroma_persist_dir)
    store = CompatibilityStore(EmbeddingService(), manager)
    store.add_records(
        [
            {
                "technology_name": "FastAPI",
                "technology_type": "framework",
                "version": "0.115.0",
                "dependencies": ["pydantic>=2.0"],
                "compatibility_constraints": ["Python >= 3.8"],
                "known_issues": [],
                "known_fixes": [],
                "related_technologies": ["Pydantic"],
                "source": {
                    "document_id": "1",
                    "filename": "stack.md",
                    "page_number": 2,
                },
            }
        ]
    )
    manager.close()

    list_resp = client.get("/api/intelligence/compatibility")
    assert list_resp.status_code == 200
    items = list_resp.json()
    assert len(items) == 1
    compat_id = items[0]["compatibility_id"]
    assert items[0]["technology_name"] == "FastAPI"
    assert items[0]["filename"] == "stack.md"

    detail_resp = client.get(f"/api/intelligence/compatibility/{compat_id}")
    assert detail_resp.status_code == 200
    assert detail_resp.json()["version"] == "0.115.0"

    mock_adaption = MagicMock()
    mock_adaption.generate_content.return_value = (
        "FastAPI 0.115.0 requires Pydantic >= 2.0 (stack.md, page 2)."
    )
    with patch(
        "ai_engine.generation.adaption_client.AdaptionClient",
        return_value=mock_adaption,
    ):
        query_resp = client.post(
            "/api/intelligence/compatibility/query",
            json={"query": "Is FastAPI compatible with Pydantic?", "top_k": 3},
        )

    assert query_resp.status_code == 200
    data = query_resp.json()
    assert data["status"] == "success"
    assert "FastAPI" in data["answer"]
    assert data["sources"][0]["filename"] == "stack.md"


def test_query_compatibility_insufficient_context(client: TestClient):
    mock_adaption = MagicMock()
    with patch(
        "ai_engine.generation.adaption_client.AdaptionClient",
        return_value=mock_adaption,
    ):
        resp = client.post(
            "/api/intelligence/compatibility/query",
            json={"query": "Is Django compatible with Vue?", "top_k": 3},
        )

    assert resp.status_code == 200
    assert resp.json()["status"] == "insufficient_context"
    mock_adaption.generate_content.assert_not_called()


def test_upload_with_disabled_compatibility_extraction(client: TestClient):
    files = {
        "file": (
            "compat.txt",
            io.BytesIO(b"FastAPI 0.115.0 requires Pydantic >= 2.0."),
            "text/plain",
        )
    }
    with patch(
        "app.services.ingestion_service.CompatibilityExtractor"
    ) as mock_extractor:
        resp = client.post("/api/documents/upload", files=files)
    assert resp.status_code == 201
    mock_extractor.assert_not_called()
