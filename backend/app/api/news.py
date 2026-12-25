from __future__ import annotations

from typing import Optional, List
from fastapi import APIRouter, Query
from app.config import settings

router = APIRouter()


DEMO_ARTICLES = [
    {
        "source": {"id": "techcrunch", "name": "TechCrunch"},
        "author": "Demo Author",
        "title": "AI Startup Raises $500M to Build General Intelligence Platform",
        "description": "A new artificial intelligence company claims to have achieved breakthrough results in reasoning tasks, raising concerns about rapid AI development.",
        "url": "https://example.com/ai-startup-funding",
        "urlToImage": "https://placehold.co/400x200/1e293b/94a3b8?text=AI+News",
        "publishedAt": "2026-11-15T10:00:00Z",
        "content": "An AI startup announced a major funding round this week, claiming their system can outperform humans on most cognitive tasks.",
    },
    {
        "source": {"id": "reuters", "name": "Reuters"},
        "author": "Demo Reporter",
        "title": "Electric Vehicle Sales Surge 40% in Third Quarter, Industry Data Shows",
        "description": "New data from the automotive industry shows electric vehicle adoption accelerating beyond initial projections for 2026.",
        "url": "https://example.com/ev-sales-surge",
        "urlToImage": "https://placehold.co/400x200/0f172a/94a3b8?text=EV+News",
        "publishedAt": "2026-11-14T08:00:00Z",
        "content": "Electric vehicle sales rose 40 percent in Q3 2026 compared to the same period last year, according to industry figures.",
    },
    {
        "source": {"id": "bbc-science", "name": "BBC Science"},
        "author": "Demo Scientist",
        "title": "New Study Links Ocean Temperature Rise to Increased Storm Frequency",
        "description": "Researchers publish findings connecting rising sea surface temperatures with more frequent and intense storm systems globally.",
        "url": "https://example.com/ocean-temperature-storms",
        "urlToImage": "https://placehold.co/400x200/0c4a6e/94a3b8?text=Climate+News",
        "publishedAt": "2026-11-13T12:00:00Z",
        "content": "A peer-reviewed study published in Nature Climate Change finds statistically significant correlations between ocean warming and storm frequency.",
    },
    {
        "source": {"id": "healthline", "name": "Healthline"},
        "author": "Demo Health Writer",
        "title": "Scientists Discover New Mechanism in Memory Formation During Sleep",
        "description": "New neuroscience research reveals how the brain consolidates memories during REM sleep, with implications for Alzheimer's treatment.",
        "url": "https://example.com/sleep-memory-research",
        "urlToImage": "https://placehold.co/400x200/1e1b4b/94a3b8?text=Health+News",
        "publishedAt": "2026-11-12T09:00:00Z",
        "content": "Neuroscientists at a major research university have identified a previously unknown molecular pathway involved in long-term memory consolidation during sleep.",
    },
]


@router.get("/search")
async def search_news_endpoint(
    q: str = Query("technology"),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, le=20),
    sort_by: str = Query("publishedAt"),
    language: str = Query("en"),
    from_date: Optional[str] = Query(None),
):
    from app.services.news_service import search_news

    return await search_news(
        query=q,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        language=language,
        from_date=from_date,
    )
