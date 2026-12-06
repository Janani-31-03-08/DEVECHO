import io
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from ai_engine.document_ai.chunker import chunk_document
from app.database import Base, get_db
from app.main import app
from app.document_processing.validator import compute_file_hash


@pytest.fixture()
def client(tmp_path: Path, monkeypatch):
    db_file = tmp_path / "test_echo.db"
    engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    # Isolate upload & chroma directories
    from app.config import get_settings
    settings = get_settings()
    monkeypatch.setattr(settings, "upload_dir", str(tmp_path / "uploads"))
    monkeypatch.setattr(settings, "chroma_persist_dir", str(tmp_path / "chroma"))

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


def test_health_check(client: TestClient):
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "healthy"


def test_text_preprocessing_and_chunking():
    chunks = chunk_document("A" * 1200, chunk_size=500, overlap=100)
    assert len(chunks) >= 3
    assert all(isinstance(c, dict) and c["text"] for c in chunks)


def test_upload_list_search_and_duplicate_rejection(client: TestClient):
    content = b"Remote Work Policy\nEmployees are allowed to work remotely 3 days per week. Decision: Approved by HR."
    files = {"file": ("remote_policy.txt", io.BytesIO(content), "text/plain")}

    resp = client.post("/api/documents/upload", files=files)
    assert resp.status_code == 201
    data = resp.json()
    assert data["document"]["filename"] == "remote_policy.txt"
    assert data["knowledge_units_created"] >= 1
    assert data["chunks_stored"] >= 1

    # Duplicate upload should return 409 Conflict
    dup_files = {"file": ("remote_policy_copy.txt", io.BytesIO(content), "text/plain")}
    dup_resp = client.post("/api/documents/upload", files=dup_files)
    assert dup_resp.status_code == 409

    # Unsupported extension should return 400
    bad_files = {"file": ("script.exe", io.BytesIO(b"abc"), "application/octet-stream")}
    bad_resp = client.post("/api/documents/upload", files=bad_files)
    assert bad_resp.status_code == 400

    # List documents
    list_resp = client.get("/api/documents")
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 1

    # Semantic search
    search_resp = client.get("/api/knowledge/search", params={"q": "remote work"})
    assert search_resp.status_code == 200
    assert search_resp.json()["count"] >= 1


def test_intelligence_endpoints_and_qa(client: TestClient):
    doc1 = b"Deployment Policy\nAll services must be deployed on Fridays. Owner: TBD."
    doc2 = b"Deployment Policy\nAll services must not be deployed on Fridays."

    r1 = client.post("/api/documents/upload", files={"file": ("deploy_v1.txt", io.BytesIO(doc1), "text/plain")})
    assert r1.status_code == 201
    r2 = client.post("/api/documents/upload", files={"file": ("deploy_v2.txt", io.BytesIO(doc2), "text/plain")})
    assert r2.status_code == 201

    # Dashboard stats
    stats = client.get("/api/dashboard/stats")
    assert stats.status_code == 200
    assert stats.json()["documents"] == 2

    # Knowledge graph & decision timeline
    assert client.get("/api/dashboard/knowledge-graph").status_code == 200
    assert client.get("/api/dashboard/decision-timeline").status_code == 200

    # Intelligence endpoints
    assert client.get("/api/intelligence/conflicts").status_code == 200
    assert client.get("/api/intelligence/freshness").status_code == 200
    assert client.get("/api/intelligence/forgotten").status_code == 200
    assert client.get("/api/intelligence/gaps").status_code == 200
    assert client.get("/api/intelligence/alerts").status_code == 200

    # Evidence-based QA
    qa_resp = client.post("/api/intelligence/qa", json={"question": "Can we deploy on Fridays?"})
    assert qa_resp.status_code == 200
    qa_data = qa_resp.json()
    assert "answer" in qa_data
    assert qa_data["has_sufficient_evidence"] is True
    assert len(qa_data["sources"]) >= 1
