from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_root():
    response = client.get("/")
    assert response.status_code == 200
    content_type = response.headers.get("content-type", "")
    if "application/json" in content_type:
        data = response.json()
        assert data.get("app") == "TruthLens API" or data.get("message") == "TruthLens API"
        assert data["status"] == "running"
    else:
        assert "TruthLens" in response.text


def test_health():
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "demo_mode" in data


def test_services_health():
    response = client.get("/api/health/services")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "services" in data
    assert "database" in data["services"]
    assert "demo_mode" in data["services"]


def test_settings_status():
    response = client.get("/api/settings/status")
    assert response.status_code == 200
    data = response.json()
    assert "demo_mode" in data
    assert "ollama_model" in data
    assert "app_env" in data
    assert "llm_provider" in data


def test_cors_origins_comma_separated_parsing():
    from app.config import Settings

    parsed = Settings(
        _env_file=None,
        CORS_ORIGINS="https://truthlens.vercel.app, https://example.com ",
    )
    assert parsed.CORS_ORIGINS == [
        "https://truthlens.vercel.app",
        "https://example.com",
    ]


def test_llm_provider_defaults_to_ollama():
    from app.services.llm_provider import OllamaProvider, get_llm_provider

    provider = get_llm_provider()
    assert isinstance(provider, OllamaProvider)
    assert provider.name == "ollama"
