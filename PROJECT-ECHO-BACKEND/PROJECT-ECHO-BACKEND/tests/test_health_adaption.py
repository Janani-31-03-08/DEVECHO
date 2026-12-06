"""Offline unit tests for /health Adaption AI configuration detection."""

import os
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app


def test_health_detects_adaption_key_without_exposing_it():
    client = TestClient(app)
    with patch.dict(os.environ, {"ADAPTION_API_KEY": "secret-key-123"}, clear=True):
        with patch("ai_engine.generation.adaption_client.load_dotenv"):
            resp = client.get("/health")

    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "healthy"
    assert data["adaption_configured"] is True
    assert "secret-key-123" not in resp.text


def test_health_reports_false_when_key_missing():
    client = TestClient(app)
    with patch.dict(os.environ, {}, clear=True):
        with patch("ai_engine.generation.adaption_client.load_dotenv"):
            resp = client.get("/health")

    assert resp.status_code == 200
    assert resp.json()["adaption_configured"] is False
