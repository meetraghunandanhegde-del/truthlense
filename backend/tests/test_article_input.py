from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app
from app.services.demo_service import seed_demo_data
import app.services.pipeline_service as pipeline_service
from app.utils.validators import is_valid_url, validate_article_text
from app.utils.hashing import compute_content_hash

# StaticPool test engine
test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(scope="module", autouse=True)
def setup_test_db():
    Base.metadata.create_all(bind=test_engine)
    db = TestingSessionLocal()
    seed_demo_data(db)
    db.close()

    # Configure pipeline service to use test database and run immediately
    pipeline_service.session_factory = TestingSessionLocal
    pipeline_service.step_delay = 0.0

    # Mock Ollama calls only for this module so test_ollama_client tests the real client
    from app.services import ollama_client
    orig_extract = ollama_client.extract_claims_from_article
    orig_explain = ollama_client.generate_evidence_explanation

    async def _fast_extract(content: str, max_retries: int = 3, max_claims: int = 8):
        return ollama_client.get_fallback_claims(content)

    async def _fast_explain(*args, **kwargs):
        return kwargs.get("fallback_explanation", "Deterministic fallback explanation.")

    ollama_client.extract_claims_from_article = _fast_extract
    ollama_client.generate_evidence_explanation = _fast_explain

    app.dependency_overrides[get_db] = override_get_db
    yield
    ollama_client.extract_claims_from_article = orig_extract
    ollama_client.generate_evidence_explanation = orig_explain
    app.dependency_overrides.clear()
    pipeline_service.session_factory = None
    Base.metadata.drop_all(bind=test_engine)


client = TestClient(app)


def test_url_validator():
    assert is_valid_url("https://example.com/news/article") is True
    assert is_valid_url("http://bbc.co.uk/news") is True
    assert is_valid_url("not-a-url") is False
    assert is_valid_url("ftp://example.com") is False
    assert is_valid_url("") is False


def test_text_validator():
    short_text = "Too short"
    valid, msg = validate_article_text(short_text, min_chars=50)
    assert valid is False
    assert "too short" in msg.lower()

    good_text = "This is a sufficiently long news article text that contains factual claims and statistics."
    valid, msg = validate_article_text(good_text, min_chars=50)
    assert valid is True
    assert msg == ""


def test_content_hashing():
    t1 = "Electric vehicles sales grew by 40% in 2026."
    t2 = "Electric   vehicles  sales grew by 40% in 2026.  "
    assert compute_content_hash(t1) == compute_content_hash(t2)


def test_analyze_from_text():
    response = client.post(
        "/api/articles/from-text",
        json={
            "title": "Quantum Computing Breakthrough in Silicon Photonics",
            "content": "Researchers at Stanford have demonstrated a silicon photonic processor operating at room temperature with high coherence times.",
            "source_name": "Stanford News",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert "article_id" in data
    assert "analysis_id" in data
    assert data["status"] in ("pending", "running", "completed")


def test_analyze_from_text_too_short():
    response = client.post(
        "/api/articles/from-text",
        json={
            "content": "Short text",
        },
    )
    assert response.status_code == 422


def test_analyze_from_sample():
    response = client.post(
        "/api/articles/from-sample",
        json={"sample_id": "tech"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "article_id" in data
    assert "analysis_id" in data
    assert data["status"] == "completed"


def test_analyze_from_url_invalid():
    response = client.post(
        "/api/articles/from-url",
        json={"url": "not-a-valid-url"},
    )
    assert response.status_code == 422


def test_analyze_from_search():
    response = client.post(
        "/api/articles/from-search",
        json={
            "title": "Solar Energy Capacity Increases Rapidly in 2026",
            "content": "Global solar installations exceeded 500 GW in new capacity according to energy agency report.",
            "source_name": "Renewable Weekly",
            "url": "https://example.com/solar-news",
            "source_domain": "example.com",
            "published_at": "2026-11-15T10:00:00Z",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert "article_id" in data
    assert "analysis_id" in data
    assert data["status"] in ("pending", "running", "completed")


def test_analysis_status_polling():
    sub_resp = client.post(
        "/api/articles/from-text",
        json={
            "title": "Test Polling Article",
            "content": "This is a test article used to verify status polling and progress monitoring across pipeline stages.",
            "source_name": "Test Wire",
        },
    )
    analysis_id = sub_resp.json()["analysis_id"]

    # Poll status
    status_resp = client.get(f"/api/analyses/{analysis_id}/status")
    assert status_resp.status_code == 200
    status_data = status_resp.json()
    assert "status" in status_data
    assert "progress_step" in status_data
    assert "current_step" in status_data
    assert "total_steps" in status_data
    assert "progress_percent" in status_data

    # Also verify GET /api/analyses list endpoint works
    list_resp = client.get("/api/analyses")
    assert list_resp.status_code == 200
    assert isinstance(list_resp.json(), list)


def test_sample_still_works_after_clear_history():
    del_resp = client.delete("/api/history")
    assert del_resp.status_code == 200

    sample_resp = client.post("/api/articles/from-sample", json={"sample_id": "sample-ev-battery"})
    assert sample_resp.status_code == 200
    assert sample_resp.json()["status"] == "completed"
