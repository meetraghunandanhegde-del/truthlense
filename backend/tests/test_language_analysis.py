from __future__ import annotations

import json
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.services.demo_service import seed_demo_data
from app.services.language_analysis_service import (
    analyze_language_signals,
    detect_language_signals_heuristic,
)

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


def test_heuristic_detects_sensational_and_absolutist_signals():
    title = "SHOCKING MIRACLE BREAKTHROUGH! New AI Chip Changes Everything!"
    content = (
        "WAIT UNTIL YOU SEE THIS UNBELIEVABLE RESULT. "
        "This system eliminates 100% of errors and is guaranteed to make legacy chips completely obsolete. "
        "Critics argue that it lacks peer review, while insiders reveal huge gains. "
        "The device saves $500 million every quarter."
    )
    res = detect_language_signals_heuristic(title, content)
    names = {s["signal_name"] for s in res["signals"]}
    assert "Sensational headline" in names
    assert "Absolutist language" in names
    assert "Missing citations for major numerical claims" in names
    assert res["emotional_score"] > 0.25
    # All example phrases must actually occur in title or content
    combined_lower = f"{title}\n{content}".lower()
    for s in res["signals"]:
        if s["example_phrase"]:
            assert s["example_phrase"].lower() in combined_lower


def test_heuristic_objective_text_remains_calm():
    title = "Quarterly Solar Installation Update"
    content = (
        "According to the International Energy Agency report published in March 2026, "
        "utility-scale solar capacity increased by 18 percent across surveyed regions. "
        "However, grid interconnection delays continue to affect deployment timelines."
    )
    res = detect_language_signals_heuristic(title, content)
    assert res["emotional_score"] <= 0.15
    assert "Objective" in res["emotional_label"] or "Mild" in res["emotional_label"]


@pytest.mark.asyncio
async def test_analyze_language_signals_strips_hallucinated_quote_and_repairs_json(monkeypatch):
    import httpx

    calls = {"count": 0}
    llm_payload = {
        "emotional_score": 0.48,
        "emotional_label": "Moderate emotional framing",
        "signals": [
            {
                "signal_name": "Sensational headline",
                "severity": "medium",
                "explanation": "Uses dramatic superlative.",
                "example_phrase": "This quote does not exist anywhere in the article",
            },
            {
                "signal_name": "Absolutist language",
                "severity": "high",
                "explanation": "Claims zero errors.",
                "example_phrase": "zero-error claims",
            },
        ],
    }

    class MockResponse:
        status_code = 200

        def __init__(self, text: str):
            self._text = text

        def raise_for_status(self):
            pass

        def json(self):
            return {"response": self._text}

    class MockClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def post(self, *args, **kwargs):
            calls["count"] += 1
            if calls["count"] == 1:
                return MockResponse("Not valid JSON here!")
            return MockResponse(json.dumps(llm_payload))

    monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: MockClient())

    res = await analyze_language_signals(
        "Shocking AI News",
        "The startup made zero-error claims in its announcement.",
        use_ollama=True,
    )
    assert calls["count"] == 2
    by_name = {s["signal_name"]: s for s in res["signals"]}
    assert by_name["Sensational headline"]["example_phrase"] is None
    assert by_name["Absolutist language"]["example_phrase"] == "zero-error claims"


@pytest.mark.asyncio
async def test_analyze_language_signals_fallback_when_ollama_offline(monkeypatch):
    import httpx

    class MockClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def post(self, *args, **kwargs):
            raise httpx.ConnectError("offline")

    monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: MockClient())

    res = await analyze_language_signals(
        "Breakthrough Battery Shocks Industry",
        "The company claims 100% safety with zero failures and $2 billion in savings.",
        use_ollama=True,
    )
    assert len(res["signals"]) >= 1
    assert res["emotional_score"] > 0


def test_seeded_analysis_exposes_language_signals_via_api():
    Base.metadata.create_all(bind=test_engine)
    db = TestingSessionLocal()
    seed_demo_data(db)
    db.close()

    prev = app.dependency_overrides.get(get_db)
    app.dependency_overrides[get_db] = override_get_db
    try:
        client = TestClient(app)
        resp = client.get("/api/analyses/1")
        assert resp.status_code == 200
        data = resp.json()
        assert "language_signals" in data
        assert isinstance(data["language_signals"], list)
        assert len(data["language_signals"]) >= 1
        first = data["language_signals"][0]
        assert "signal_name" in first
        assert "severity" in first
        assert "explanation" in first
    finally:
        if prev is not None:
            app.dependency_overrides[get_db] = prev
        else:
            app.dependency_overrides.pop(get_db, None)
        Base.metadata.drop_all(bind=test_engine)
