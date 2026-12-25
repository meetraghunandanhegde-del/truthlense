from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from sqlalchemy.orm import sessionmaker

from app.config import settings
from app.database import Base, get_db
from app.main import app
from app.services.demo_service import seed_demo_data

# Use SQLite with StaticPool so in-memory connections share the exact same state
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
    # Create all tables on test_engine
    Base.metadata.create_all(bind=test_engine)
    # Seed demo data into test_engine
    db = TestingSessionLocal()
    seed_demo_data(db)
    db.close()
    # Force Demo Mode for deterministic offline testing in this module
    orig_demo_mode = settings.DEMO_MODE
    orig_news_key = settings.NEWSAPI_KEY
    settings.DEMO_MODE = True
    settings.NEWSAPI_KEY = ""
    # Override FastAPI dependency
    app.dependency_overrides[get_db] = override_get_db
    yield
    settings.DEMO_MODE = orig_demo_mode
    settings.NEWSAPI_KEY = orig_news_key
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=test_engine)


client = TestClient(app)


def test_get_history():
    response = client.get("/api/history")
    assert response.status_code == 200
    items = response.json()
    assert isinstance(items, list)
    assert len(items) >= 3
    # Check that article details are attached
    first = items[0]
    assert "article" in first
    assert first["article"]["title"] is not None
    assert "overall_assessment" in first
    assert "total_claims" in first


def test_get_analysis_detail():
    history_resp = client.get("/api/history")
    analysis_id = history_resp.json()[0]["id"]

    response = client.get(f"/api/analyses/{analysis_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == analysis_id
    assert data["status"] == "completed"
    assert data["total_claims"] > 0
    assert data["article"] is not None


def test_get_analysis_status():
    history_resp = client.get("/api/history")
    analysis_id = history_resp.json()[0]["id"]

    response = client.get(f"/api/analyses/{analysis_id}/status")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == analysis_id
    assert data["status"] == "completed"
    assert data["progress_step"] == 7


def test_get_analysis_claims():
    history_resp = client.get("/api/history")
    analysis_id = history_resp.json()[0]["id"]

    response = client.get(f"/api/analyses/{analysis_id}/claims")
    assert response.status_code == 200
    claims = response.json()
    assert isinstance(claims, list)
    assert len(claims) > 0
    first_claim = claims[0]
    assert "text" in first_claim
    assert "verdict" in first_claim
    assert "claim_type" in first_claim


def test_get_analysis_sources():
    history_resp = client.get("/api/history")
    analysis_id = history_resp.json()[0]["id"]

    response = client.get(f"/api/analyses/{analysis_id}/sources")
    assert response.status_code == 200
    sources = response.json()
    assert isinstance(sources, list)
    assert len(sources) > 0
    first_source = sources[0]
    assert "domain" in first_source
    assert "credibility_score" in first_source


def test_get_analysis_evidence():
    history_resp = client.get("/api/history")
    analysis_id = history_resp.json()[0]["id"]

    response = client.get(f"/api/analyses/{analysis_id}/evidence")
    assert response.status_code == 200
    evidence = response.json()
    assert isinstance(evidence, list)
    assert len(evidence) > 0
    first_ev = evidence[0]
    assert "snippet" in first_ev
    assert "relationship_type" in first_ev


def test_get_analysis_report():
    history_resp = client.get("/api/history")
    analysis_id = history_resp.json()[0]["id"]

    response = client.get(f"/api/analyses/{analysis_id}/report")
    assert response.status_code == 200
    report = response.json()
    assert "analysis" in report
    assert "claims" in report
    assert "sources" in report
    assert "evidence" in report


def test_get_analysis_report_markdown():
    history_resp = client.get("/api/history")
    analysis_id = history_resp.json()[0]["id"]

    response = client.get(f"/api/analyses/{analysis_id}/report/markdown")
    assert response.status_code == 200
    assert "text/markdown" in response.headers.get("content-type", "")
    assert "# TruthLens Verification Report" in response.text
    assert "Limitations & Disclaimer" in response.text


def test_get_analysis_404():
    response = client.get("/api/analyses/999999")
    assert response.status_code == 404


def test_analyses_from_sample_alias():
    response = client.post("/api/analyses/from-sample", json={"sample_id": "tech"})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "completed"
    assert "analysis_id" in data


def test_news_search_demo():
    response = client.get("/api/news/search?q=technology")
    assert response.status_code == 200
    data = response.json()
    assert "articles" in data
    assert len(data["articles"]) > 0
    assert data["demo"] is True


def test_news_search_with_filters():
    response = client.get("/api/news/search?q=electric&sort_by=relevancy&language=en&from_date=2026-11-01")
    assert response.status_code == 200
    data = response.json()
    assert data["demo"] is True
    assert data["filters"]["sort_by"] == "relevancy"
    assert data["filters"]["language"] == "en"
    assert data["filters"]["from_date"] == "2026-11-01"


def test_clear_history():
    del_resp = client.delete("/api/history")
    assert del_resp.status_code == 200
    del_data = del_resp.json()
    assert del_data["cleared"] is True
    assert del_data["deleted_count"] >= 3

    after_resp = client.get("/api/history")
    assert after_resp.status_code == 200
    assert after_resp.json() == []
