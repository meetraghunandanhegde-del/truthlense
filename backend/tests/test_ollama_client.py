from __future__ import annotations

import json
import pytest

from app.utils.llm_parser import parse_claims


# ---------------------------------------------------------------------------
# llm_parser unit tests
# ---------------------------------------------------------------------------


def test_parse_claims_valid_json():
    raw = json.dumps(
        [
            {
                "claim_number": 1,
                "text": "AI systems outperform doctors in certain diagnostic tasks.",
                "claim_type": "fact",
                "importance": "high",
                "verdict": "partially_supported",
                "confidence": 0.72,
                "explanation": "Supported in narrow imaging domains but not general practice.",
            }
        ]
    )
    claims = parse_claims(raw)
    assert len(claims) == 1
    assert claims[0]["claim_number"] == 1
    assert claims[0]["verdict"] == "partially_supported"
    assert 0.0 <= claims[0]["confidence"] <= 1.0


def test_parse_claims_strips_markdown_fence():
    raw = "```json\n[{\"claim_number\": 1, \"text\": \"Test claim.\", \"claim_type\": \"fact\", \"importance\": \"medium\", \"verdict\": \"unverified\", \"confidence\": 0.5, \"explanation\": \"No data.\"}]\n```"
    claims = parse_claims(raw)
    assert len(claims) == 1
    assert claims[0]["text"] == "Test claim."


def test_parse_claims_invalid_json_returns_empty():
    claims = parse_claims("This is not JSON at all.")
    assert claims == []


def test_parse_claims_empty_string():
    assert parse_claims("") == []


def test_parse_claims_missing_text_field_skipped():
    raw = json.dumps(
        [
            {"claim_number": 1, "claim_type": "fact", "importance": "low",
             "verdict": "unverified", "confidence": 0.5, "explanation": "no text"},
            {"claim_number": 2, "text": "Valid claim here.", "claim_type": "fact",
             "importance": "medium", "verdict": "supported", "confidence": 0.9,
             "explanation": "Sources confirm."},
        ]
    )
    claims = parse_claims(raw)
    assert len(claims) == 1
    assert claims[0]["claim_number"] == 2


def test_parse_claims_coerces_invalid_enum_values():
    raw = json.dumps(
        [
            {
                "claim_number": 1,
                "text": "Some claim.",
                "claim_type": "UNKNOWN_TYPE",
                "importance": "VERY_HIGH",
                "verdict": "totally_made_up",
                "confidence": 2.5,  # out of range
                "explanation": "test",
            }
        ]
    )
    claims = parse_claims(raw)
    assert len(claims) == 1
    c = claims[0]
    assert c["claim_type"] == "fact"
    assert c["importance"] == "medium"
    assert c["verdict"] == "unverified"
    assert c["confidence"] == 1.0  # clamped from 2.5


def test_parse_claims_deduplicates_claim_numbers():
    raw = json.dumps(
        [
            {"claim_number": 1, "text": "First.", "claim_type": "fact",
             "importance": "medium", "verdict": "supported", "confidence": 0.9,
             "explanation": "ok"},
            {"claim_number": 1, "text": "Duplicate number.", "claim_type": "fact",
             "importance": "low", "verdict": "unverified", "confidence": 0.3,
             "explanation": "dup"},
        ]
    )
    claims = parse_claims(raw)
    assert len(claims) == 1
    assert claims[0]["text"] == "First."


# ---------------------------------------------------------------------------
# ollama_client unit tests (mocked)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_get_fallback_claims_structure():
    from app.services.ollama_client import get_fallback_claims

    claims = get_fallback_claims("Some article content here.")
    assert isinstance(claims, list)
    assert len(claims) >= 1
    for c in claims:
        assert "claim_number" in c
        assert "text" in c
        assert "verdict" in c
        assert "confidence" in c


@pytest.mark.asyncio
async def test_extract_claims_falls_back_on_connection_error(monkeypatch):
    """When Ollama is unreachable, extract_claims_from_article returns fallback claims."""
    import httpx
    from app.services import ollama_client

    async def mock_post(*args, **kwargs):
        raise httpx.ConnectError("Connection refused")

    # Patch httpx.AsyncClient to always raise ConnectError
    class MockAsyncClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def post(self, *args, **kwargs):
            raise httpx.ConnectError("Connection refused")

    monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: MockAsyncClient())

    # Speed up retries in test
    monkeypatch.setattr(ollama_client, "asyncio", __import__("asyncio"))

    result = await ollama_client.extract_claims_from_article(
        "Article about AI breakthroughs.", max_retries=1
    )
    assert isinstance(result, list)
    assert len(result) >= 1
    # Should be fallback claims
    assert any("unavailable" in c.get("explanation", "").lower() for c in result)


@pytest.mark.asyncio
async def test_extract_claims_parses_valid_ollama_response(monkeypatch):
    """When Ollama returns valid JSON, claims are parsed correctly."""
    import httpx
    import json as json_mod
    from app.services import ollama_client

    valid_claims = [
        {
            "claim_number": 1,
            "text": "Researchers achieved 95% accuracy in cancer detection.",
            "claim_type": "statistic",
            "importance": "high",
            "verdict": "partially_supported",
            "confidence": 0.78,
            "explanation": "Reported in controlled trials; real-world validation ongoing.",
        }
    ]

    class MockResponse:
        status_code = 200

        def raise_for_status(self):
            pass

        def json(self):
            return {"response": json_mod.dumps(valid_claims)}

    class MockClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def post(self, *args, **kwargs):
            return MockResponse()

    monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: MockClient())

    result = await ollama_client.extract_claims_from_article(
        "Article about AI cancer screening.", max_retries=1
    )
    assert len(result) == 1
    assert result[0]["claim_number"] == 1
    assert result[0]["verdict"] == "partially_supported"


@pytest.mark.asyncio
async def test_check_ollama_available_returns_bool(monkeypatch):
    """check_ollama_available returns a bool regardless of connection state."""
    import httpx
    from app.services.ollama_client import check_ollama_available

    class MockClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def get(self, *args, **kwargs):
            raise httpx.ConnectError("unavailable")

    monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: MockClient())
    result = await check_ollama_available()
    assert result is False


@pytest.mark.asyncio
async def test_extract_claims_retries_with_repair_prompt_on_invalid_json(monkeypatch):
    """When Ollama returns invalid JSON first, a repair prompt is sent and parsed."""
    import httpx
    import json as json_mod
    from app.services import ollama_client

    calls = {"count": 0}
    repaired_claims = [
        {
            "claim_number": 1,
            "text": "Solar capacity grew 30% in 2026.",
            "claim_type": "statistic",
            "importance": "high",
            "original_paragraph": 1,
            "search_query": "solar capacity growth 2026",
        }
    ]

    class MockResponse:
        def __init__(self, body: str):
            self._body = body
            self.status_code = 200

        def raise_for_status(self):
            pass

        def json(self):
            return {"response": self._body}

    class MockClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def post(self, *args, **kwargs):
            calls["count"] += 1
            if calls["count"] == 1:
                return MockResponse("Here are the claims: {broken json...")
            return MockResponse(json_mod.dumps(repaired_claims))

    monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: MockClient())

    result = await ollama_client.extract_claims_from_article(
        "Solar capacity grew 30% in 2026 according to energy data.", max_retries=1
    )
    assert calls["count"] == 2
    assert len(result) == 1
    assert result[0]["text"] == "Solar capacity grew 30% in 2026."


def test_fallback_claims_does_not_store_ollama_notice_as_claim():
    from app.services.ollama_client import get_fallback_claims

    article = (
        "Solar capacity grew 30 percent globally in 2026 according to new market figures. "
        "Average utility battery storage costs declined 18 percent over the same period."
    )
    claims = get_fallback_claims(article)
    assert len(claims) == 2
    assert not any("ollama" in c["text"].lower() or "automated llm" in c["text"].lower() for c in claims)
    assert [c["claim_number"] for c in claims] == [1, 2]
