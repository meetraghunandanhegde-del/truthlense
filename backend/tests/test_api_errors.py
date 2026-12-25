from __future__ import annotations

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import settings
from app.database import Base, get_db
from app.main import app
from app.models.article import Article
from app.services import news_service, pipeline_service
from app.services.article_extractor import ExtractionError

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
def setup_error_db():
    Base.metadata.create_all(bind=test_engine)
    pipeline_service.session_factory = TestingSessionLocal
    pipeline_service.step_delay = 0.0

    from app.services import ollama_client
    orig_extract = ollama_client.extract_claims_from_article
    orig_explain = ollama_client.generate_evidence_explanation

    async def _fast_extract(content: str, max_retries: int = 3, max_claims: int = 8):
        return ollama_client.get_fallback_claims(content)

    async def _fast_explain(*args, **kwargs):
        return kwargs.get("fallback_explanation", "Fallback explanation.")

    ollama_client.extract_claims_from_article = _fast_extract
    ollama_client.generate_evidence_explanation = _fast_explain

    prev = app.dependency_overrides.get(get_db)
    app.dependency_overrides[get_db] = override_get_db
    yield
    ollama_client.extract_claims_from_article = orig_extract
    ollama_client.generate_evidence_explanation = orig_explain
    if prev is not None:
        app.dependency_overrides[get_db] = prev
    else:
        app.dependency_overrides.pop(get_db, None)
    pipeline_service.session_factory = None
    Base.metadata.drop_all(bind=test_engine)


client = TestClient(app)


def test_empty_and_overlong_text_rejected():
    empty_resp = client.post("/api/articles/from-text", json={"content": ""})
    assert empty_resp.status_code == 422

    too_long = "word " * 12_000  # > 50,000 chars
    long_resp = client.post("/api/articles/from-text", json={"content": too_long})
    assert long_resp.status_code == 422
    assert "maximum" in long_resp.json()["detail"].lower()


def test_ssrf_and_invalid_url_rejected():
    resp1 = client.post("/api/articles/from-url", json={"url": "http://127.0.0.1:8000/api/health"})
    assert resp1.status_code == 422

    resp2 = client.post("/api/articles/from-url", json={"url": "ftp://example.com/news"})
    assert resp2.status_code == 422


def test_extraction_failure_returns_friendly_fallback_guidance(monkeypatch):
    def _mock_extract_fail(url: str):
        raise ExtractionError(
            "Unable to extract readable article text from 'example.com'. "
            "Please copy and paste the text into the 'Paste Text' tab to verify it."
        )

    import app.api.articles as articles_api
    monkeypatch.setattr(articles_api, "extract_from_url", _mock_extract_fail)

    resp = client.post("/api/articles/from-url", json={"url": "https://example.com/paywalled"})
    assert resp.status_code == 422
    detail = resp.json()["detail"]
    assert "Paste Text" in detail
    assert "Traceback" not in detail


def test_duplicate_article_reuses_article_record():
    payload = {
        "title": "Duplicate Check Story",
        "content": (
            "Renewable solar capacity grew 30 percent globally in 2026 according to data "
            "published by international energy monitoring organizations."
        ),
        "source_name": "Energy Digest",
    }
    r1 = client.post("/api/articles/from-text", json=payload)
    r2 = client.post("/api/articles/from-text", json=payload)
    assert r1.status_code == 201
    assert r2.status_code == 201
    assert r1.json()["article_id"] == r2.json()["article_id"]
    assert r1.json()["analysis_id"] != r2.json()["analysis_id"]

    # Verify DB only holds 1 Article for this duplicate submission
    db = TestingSessionLocal()
    try:
        cnt = db.query(Article).filter(Article.title == "Duplicate Check Story").count()
        assert cnt == 1
    finally:
        db.close()


def test_delete_single_analysis_lifecycle():
    create_resp = client.post(
        "/api/articles/from-text",
        json={
            "title": "Ephemeral Analysis Item",
            "content": "Independent analysts reported steady battery efficiency improvements across urban transit fleets in 2026.",
        },
    )
    aid = create_resp.json()["analysis_id"]

    del_resp = client.delete(f"/api/analyses/{aid}")
    assert del_resp.status_code == 200
    assert del_resp.json()["deleted"] is True

    get_after = client.get(f"/api/analyses/{aid}")
    assert get_after.status_code == 404


def test_unknown_api_endpoint_returns_404_json():
    resp = client.get("/api/does-not-exist-xyz")
    assert resp.status_code == 404


def test_cors_allows_configured_frontend_origin():
    resp = client.get("/api/health", headers={"Origin": "http://localhost:5173"})
    assert resp.status_code == 200
    assert resp.headers.get("access-control-allow-origin") == "http://localhost:5173"


@pytest.mark.asyncio
async def test_newsapi_quota_429_falls_back_to_demo(monkeypatch):
    monkeypatch.setattr(settings, "NEWSAPI_KEY", "fake-live-key-for-test")

    class MockResponse:
        status_code = 429

        def raise_for_status(self):
            req = httpx.Request("GET", "https://newsapi.org/v2/everything")
            raise httpx.HTTPStatusError("429 Too Many Requests", request=req, response=self)

    class MockClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def get(self, *args, **kwargs):
            return MockResponse()

    monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: MockClient())

    res = await news_service.search_news("climate")
    assert res["demo"] is True
    assert len(res["articles"]) > 0


@pytest.mark.asyncio
async def test_newsapi_network_error_falls_back_to_demo(monkeypatch):
    monkeypatch.setattr(settings, "NEWSAPI_KEY", "fake-live-key-for-test")

    class MockClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def get(self, *args, **kwargs):
            raise httpx.TimeoutException("Timed out")

    monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: MockClient())

    res = await news_service.search_news("artificial intelligence")
    assert res["demo"] is True
    assert len(res["articles"]) > 0


@pytest.mark.asyncio
async def test_real_input_never_uses_demo_articles_as_evidence(monkeypatch):
    """When NewsAPI is missing or fails, real user input must NOT cite [DEMO] articles as evidence."""
    from app.models.analysis import Analysis
    from app.models.claim import Claim
    from app.models.evidence import Evidence
    from app.models.source import Source

    monkeypatch.setattr(settings, "NEWSAPI_KEY", "")
    monkeypatch.setattr(settings, "DEMO_MODE", False)

    # Also patch search_news called by pipeline so it returns the demo-fallback shape when invoked with defaults
    db = TestingSessionLocal()
    try:
        art = Article(
            title="Real User Submission on EV Sales",
            source_name="Direct Input",
            source_domain="",
            url="",
            content=(
                "Electric vehicle sales rose 40 percent in Q3 2026 worldwide according to new figures. "
                "Battery pack prices simultaneously declined across major manufacturing hubs."
            ),
            content_hash="test_real_no_demo_ev_hash_123",
            input_method="text",
        )
        db.add(art)
        db.commit()
        db.refresh(art)

        ana = Analysis(article_id=art.id, status="pending", progress_step=1)
        db.add(ana)
        db.commit()
        db.refresh(ana)
        analysis_id = ana.id
    finally:
        db.close()

    await pipeline_service.run_analysis_pipeline(analysis_id)

    db = TestingSessionLocal()
    try:
        sources = db.query(Source).filter(Source.analysis_id == analysis_id).all()
        claims = db.query(Claim).filter(Claim.analysis_id == analysis_id).all()
        evidence = (
            db.query(Evidence)
            .join(Claim, Evidence.claim_id == Claim.id)
            .filter(Claim.analysis_id == analysis_id)
            .all()
        )
        assert not any("demo" in (s.name or "").lower() or "example.com" in (s.url or "") for s in sources)
        assert len(evidence) == 0
        assert all(c.verdict in ("insufficient_evidence", "unverified") for c in claims)
    finally:
        db.close()
