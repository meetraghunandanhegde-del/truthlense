from __future__ import annotations

import httpx
import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app
from app.services import fact_check_service
from app.utils.logging import redact_secrets

client = TestClient(app)


def test_forward_check_empty_input_rejected():
    resp = client.post("/api/forward-check", json={"text": "   "})
    assert resp.status_code == 422


def test_google_api_key_redacted_in_logs():
    raw = "Error calling https://factchecktools.googleapis.com/v1alpha1/claims:search?query=water&key=AIzaFakeSecretKey98765"
    redacted = redact_secrets(raw)
    assert "AIzaFakeSecretKey98765" not in redacted
    assert "***REDACTED***" in redacted


def test_forward_check_verified_match(monkeypatch):
    monkeypatch.setattr(settings, "GOOGLE_FACT_CHECK_API_KEY", "test-only-dummy-key")

    async def fake_extract(content: str, max_retries: int = 2, max_claims: int = 3):
        return [
            {
                "claim_number": 1,
                "text": "Drinking warm lemon water cures cancer in humans.",
                "claim_type": "fact",
                "importance": "high",
            }
        ]

    monkeypatch.setattr(fact_check_service, "extract_claims_from_article", fake_extract)

    class MockResponse:
        status_code = 200

        def raise_for_status(self):
            pass

        def json(self):
            return {
                "claims": [
                    {
                        "text": "Drinking warm lemon water cures cancer in humans.",
                        "claimant": "Social media forward",
                        "claimReview": [
                            {
                                "publisher": {"name": "AFP Fact Check", "site": "factcheck.afp.com"},
                                "url": "https://factcheck.afp.com/lemon-water-cancer",
                                "title": "Lemon water does not cure cancer, oncologists confirm",
                                "reviewDate": "2025-05-12T00:00:00Z",
                                "textualRating": "False",
                            }
                        ],
                    }
                ]
            }

    class MockClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def get(self, url, params=None):
            assert params["languageCode"] == "en"
            return MockResponse()

    monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: MockClient())

    resp = client.post(
        "/api/forward-check",
        json={"text": "URGENT FORWARD: Drinking warm lemon water cures cancer in humans!"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["api_configured"] is True
    assert data["extracted_count"] == 1
    claim_res = data["claims"][0]
    assert claim_res["status"] == "matched"
    assert len(claim_res["matches"]) == 1
    match = claim_res["matches"][0]
    assert match["publisher"] == "AFP Fact Check"
    assert match["rating"] == "False"
    assert match["review_date"] == "2025-05-12T00:00:00Z"
    assert match["url"] == "https://factcheck.afp.com/lemon-water-cancer"
    assert match["is_same_claim"] is True
    assert match["match_label"] == "Match"


def test_forward_check_no_match(monkeypatch):
    monkeypatch.setattr(settings, "GOOGLE_FACT_CHECK_API_KEY", "test-only-dummy-key")

    async def fake_extract(content: str, max_retries: int = 2, max_claims: int = 3):
        return [{"claim_number": 1, "text": "A local library in Pune extended evening study hours.", "claim_type": "fact"}]

    monkeypatch.setattr(fact_check_service, "extract_claims_from_article", fake_extract)

    class MockResponse:
        status_code = 200

        def raise_for_status(self):
            pass

        def json(self):
            return {}

    class MockClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def get(self, url, params=None):
            return MockResponse()

    monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: MockClient())

    resp = client.post(
        "/api/forward-check",
        json={"text": "A local library in Pune extended evening study hours this month."},
    )
    assert resp.status_code == 200
    data = resp.json()
    claim_res = data["claims"][0]
    assert claim_res["status"] == "no_match"
    assert claim_res["matches"] == []
    assert "no published fact-check found" in claim_res["notice"].lower()
    assert "true or false" in claim_res["notice"].lower()


def test_forward_check_opposite_and_mismatched_claims_flagged_doubtful(monkeypatch):
    monkeypatch.setattr(settings, "GOOGLE_FACT_CHECK_API_KEY", "test-only-dummy-key")

    # Test opposite direction, number mismatch, year mismatch, and place mismatch directly
    same_neg, label_neg, _ = fact_check_service.verify_fact_check_match(
        "Electric vehicle sales rose 40% in Delhi in 2026.",
        "Electric vehicle sales fell 40% in Delhi in 2026.",
    )
    assert same_neg is False
    assert label_neg == "Related, may not be the same claim"

    same_num, label_num, _ = fact_check_service.verify_fact_check_match(
        "Government announced a 500 rupee subsidy for farmers in 2026.",
        "Government announced a 2000 rupee subsidy for farmers in 2026.",
    )
    assert same_num is False
    assert label_num == "Related, may not be the same claim"

    same_date, label_date, _ = fact_check_service.verify_fact_check_match(
        "Heavy flooding closed schools in Chennai in December 2026.",
        "Heavy flooding closed schools in Chennai in December 2021.",
    )
    assert same_date is False
    assert label_date == "Related, may not be the same claim"

    same_place, label_place, _ = fact_check_service.verify_fact_check_match(
        "Curfew declared in Mumbai tonight after power outage.",
        "Curfew declared in Bengaluru tonight after power outage.",
    )
    assert same_place is False
    assert label_place == "Related, may not be the same claim"

    # Also test end-to-end endpoint flags opposite polarity returned from API
    async def fake_extract(content: str, max_retries: int = 2, max_claims: int = 3):
        return [{"claim_number": 1, "text": "Electric vehicle sales rose 40% in Q3 2026.", "claim_type": "statistic"}]

    monkeypatch.setattr(fact_check_service, "extract_claims_from_article", fake_extract)

    class MockResponse:
        status_code = 200

        def raise_for_status(self):
            pass

        def json(self):
            return {
                "claims": [
                    {
                        "text": "Electric vehicle sales fell 40% in Q3 2026.",
                        "claimReview": [
                            {
                                "publisher": {"name": "Reuters Fact Check"},
                                "url": "https://reuters.com/fact-check/ev-sales",
                                "reviewDate": "2026-10-02",
                                "textualRating": "Missing Context",
                            }
                        ],
                    }
                ]
            }

    class MockClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def get(self, url, params=None):
            return MockResponse()

    monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: MockClient())

    resp = client.post("/api/forward-check", json={"text": "Forward: Electric vehicle sales rose 40% in Q3 2026."})
    assert resp.status_code == 200
    match = resp.json()["claims"][0]["matches"][0]
    assert match["is_same_claim"] is False
    assert match["match_label"] == "Related, may not be the same claim"


def test_forward_check_missing_key_timeout_and_rate_limit(monkeypatch):
    async def fake_extract(content: str, max_retries: int = 2, max_claims: int = 3):
        return [
            {"claim_number": 1, "text": "Claim one with over twenty five characters.", "claim_type": "fact"},
            {"claim_number": 2, "text": "Claim two with over twenty five characters.", "claim_type": "fact"},
            {"claim_number": 3, "text": "Claim three with over twenty five characters.", "claim_type": "fact"},
            {"claim_number": 4, "text": "Claim four should be capped out cleanly.", "claim_type": "fact"},
        ]

    monkeypatch.setattr(fact_check_service, "extract_claims_from_article", fake_extract)

    # 1. Missing API key — must not invent demo data or fail with 500
    monkeypatch.setattr(settings, "GOOGLE_FACT_CHECK_API_KEY", "")
    r_missing = client.post("/api/forward-check", json={"text": "Forwarded test message with multiple claims."})
    assert r_missing.status_code == 200
    d_missing = r_missing.json()
    assert d_missing["api_configured"] is False
    assert d_missing["extracted_count"] == 3  # capped at 3
    assert "GOOGLE_FACT_CHECK_API_KEY" in d_missing["error_message"]
    assert all(c["matches"] == [] for c in d_missing["claims"])

    # 2. HTTP 429 rate limit
    monkeypatch.setattr(settings, "GOOGLE_FACT_CHECK_API_KEY", "test-only-dummy-key")

    class RateLimitResponse:
        status_code = 429

        def raise_for_status(self):
            pass

    class RateLimitClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def get(self, url, params=None):
            return RateLimitResponse()

    monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: RateLimitClient())
    r_429 = client.post("/api/forward-check", json={"text": "Forwarded message during rate limit."})
    assert r_429.status_code == 200
    assert "rate limit" in r_429.json()["error_message"].lower()
    assert r_429.json()["claims"][0]["status"] == "api_error"

    # 3. Network timeout
    class TimeoutClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def get(self, url, params=None):
            raise httpx.TimeoutException("Timed out")

    monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: TimeoutClient())
    r_timeout = client.post("/api/forward-check", json={"text": "Forwarded message during timeout."})
    assert r_timeout.status_code == 200
    assert "timed out" in r_timeout.json()["error_message"].lower()
    assert r_timeout.json()["claims"][0]["status"] == "api_error"
