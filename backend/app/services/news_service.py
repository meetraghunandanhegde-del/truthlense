from __future__ import annotations

import logging
import re
from typing import Any

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

_DEMO_ARTICLES = [
    {
        "source": {"id": "techcrunch", "name": "TechCrunch (Demo)"},
        "author": "Demo Author",
        "title": "[DEMO] AI Startup Raises $500M to Build General Intelligence Platform",
        "description": "A new AI company claims breakthrough results in reasoning tasks, raising concerns about rapid development. (Demo article — NewsAPI key not configured)",
        "url": "https://example.com/ai-startup-funding",
        "urlToImage": "https://placehold.co/400x200/1e293b/94a3b8?text=AI+News",
        "publishedAt": "2026-11-15T10:00:00Z",
        "content": (
            "An AI startup announced a major funding round this week, claiming their system "
            "can outperform humans on most cognitive tasks. Independent researchers say the "
            "benchmarks lack peer review. The company has 200 employees and projects "
            "commercial deployment by late 2027."
        ),
    },
    {
        "source": {"id": "reuters", "name": "Reuters (Demo)"},
        "author": "Demo Reporter",
        "title": "[DEMO] Electric Vehicle Sales Surge 40% in Third Quarter, Industry Data Shows",
        "description": "New data shows EV adoption accelerating beyond initial projections for 2026. (Demo article)",
        "url": "https://example.com/ev-sales-surge",
        "urlToImage": "https://placehold.co/400x200/0f172a/94a3b8?text=EV+News",
        "publishedAt": "2026-11-14T08:00:00Z",
        "content": (
            "Electric vehicle sales rose 40 percent in Q3 2026 compared to the same period "
            "last year, according to industry figures. Total units sold reached 3.2 million "
            "worldwide, led by growth in China and Europe. Battery costs fell to $98 per kWh."
        ),
    },
    {
        "source": {"id": "bbc-science", "name": "BBC Science (Demo)"},
        "author": "Demo Scientist",
        "title": "[DEMO] New Study Links Ocean Temperature Rise to Increased Storm Frequency",
        "description": "Researchers publish findings connecting rising sea surface temperatures with more intense storms. (Demo article)",
        "url": "https://example.com/ocean-temperature-storms",
        "urlToImage": "https://placehold.co/400x200/0c4a6e/94a3b8?text=Climate+News",
        "publishedAt": "2026-11-13T12:00:00Z",
        "content": (
            "A peer-reviewed study published in Nature Climate Change finds statistically "
            "significant correlations between ocean warming and storm frequency. Surface "
            "temperatures are up 1.2°C since pre-industrial levels. The study analysed "
            "40 years of satellite data across all major ocean basins."
        ),
    },
    {
        "source": {"id": "healthline", "name": "Healthline (Demo)"},
        "author": "Demo Health Writer",
        "title": "[DEMO] Scientists Discover New Mechanism in Memory Formation During Sleep",
        "description": "New neuroscience research reveals how the brain consolidates memories during REM sleep. (Demo article)",
        "url": "https://example.com/sleep-memory-research",
        "urlToImage": "https://placehold.co/400x200/1e1b4b/94a3b8?text=Health+News",
        "publishedAt": "2026-11-12T09:00:00Z",
        "content": (
            "Neuroscientists at a major research university have identified a previously "
            "unknown molecular pathway involved in long-term memory consolidation during "
            "sleep. The pathway involves a protein called REM-kinase that regulates "
            "synaptic pruning. The findings could have implications for Alzheimer's therapy."
        ),
    },
    {
        "source": {"id": "wsj", "name": "Wall Street Journal (Demo)"},
        "author": "Demo Finance Writer",
        "title": "[DEMO] Federal Reserve Signals Two More Rate Cuts Before Year End",
        "description": "Fed officials indicate further easing may be needed to support slowing economic growth. (Demo article)",
        "url": "https://example.com/fed-rate-cuts",
        "urlToImage": "https://placehold.co/400x200/1a1a2e/94a3b8?text=Finance+News",
        "publishedAt": "2026-11-11T14:00:00Z",
        "content": (
            "Federal Reserve officials signalled at least two additional quarter-point rate "
            "cuts before year-end 2026, citing slowing GDP growth of 1.8% and easing "
            "inflation that dropped to 2.3% in October. Markets rallied 1.4% on the news."
        ),
    },
]


def demo_news_results(
    query: str,
    sort_by: str = "publishedAt",
    language: str = "en",
    from_date: str | None = None,
) -> dict[str, Any]:
    """Return demo articles filtered by query keywords and sorted cleanly."""
    query_lower = query.lower()
    keywords = set(re.split(r"\s+", query_lower)) if query_lower else set()

    scored: list[tuple[int, dict]] = []
    for art in _DEMO_ARTICLES:
        combined = (art["title"] + " " + art["description"] + " " + art["content"]).lower()
        hits = sum(1 for kw in keywords if kw and kw in combined)
        scored.append((hits, art))

    if sort_by == "publishedAt":
        scored.sort(key=lambda x: x[1].get("publishedAt", ""), reverse=True)
        # Keep keyword matches prioritized if any exist
        scored.sort(key=lambda x: 1 if x[0] > 0 else 0, reverse=True)
    else:
        scored.sort(key=lambda x: x[0], reverse=True)

    articles = [a for _, a in scored]

    return {
        "articles": articles,
        "total": len(articles),
        "demo": True,
        "filters": {"sort_by": sort_by, "language": language, "from_date": from_date},
        "demo_message": (
            "NewsAPI key not configured. Showing sample demo articles. "
            "Add NEWS_API_KEY to backend/.env to fetch real news."
        ),
    }


async def search_news(
    query: str,
    page: int = 1,
    page_size: int = 10,
    sort_by: str = "publishedAt",
    language: str = "en",
    from_date: str | None = None,
    allow_demo_fallback: bool = True,
) -> dict[str, Any]:
    """
    Search for news articles via NewsAPI /everything endpoint.

    Falls back gracefully to demo articles for discovery UI when
    `allow_demo_fallback=True`; returns empty results when `allow_demo_fallback=False`
    so demo articles are never used as evidence for real user-submitted inputs.
    """
    filters_meta = {"sort_by": sort_by, "language": language, "from_date": from_date}
    key = settings.newsapi_key if hasattr(settings, "newsapi_key") else getattr(settings, "news_api_key", "")
    is_missing_key = not key or key in ("demo", "demo_key_replace_me", "your_newsapi_key_here", "")
    if settings.DEMO_MODE or is_missing_key:
        if allow_demo_fallback:
            return demo_news_results(query, sort_by=sort_by, language=language, from_date=from_date)
        return {"articles": [], "total": 0, "demo": False, "filters": filters_meta}

    base_url = getattr(settings, "newsapi_base_url", "https://newsapi.org/v2")
    valid_sort = sort_by if sort_by in ("publishedAt", "relevancy", "popularity") else "publishedAt"
    params: dict[str, Any] = {
        "q": query,
        "pageSize": min(page_size, 20),
        "page": page,
        "language": language or "en",
        "sortBy": valid_sort,
        "apiKey": key,
    }
    if from_date and from_date.strip():
        params["from"] = from_date.strip()

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(f"{base_url}/everything", params=params)
            resp.raise_for_status()
            data: dict[str, Any] = resp.json()
            if data.get("status") == "ok":
                return {
                    "articles": data.get("articles", []),
                    "total": data.get("totalResults", 0),
                    "demo": False,
                    "filters": {"sort_by": valid_sort, "language": language, "from_date": from_date},
                }
            # API returned error status
            logger.warning("NewsAPI returned non-ok status: %s", data.get("message"))
            if allow_demo_fallback:
                return demo_news_results(query, sort_by=valid_sort, language=language, from_date=from_date)
            return {"articles": [], "total": 0, "demo": False, "filters": filters_meta}

    except Exception as exc:
        logger.warning("NewsAPI request failed: %s", exc)
        if allow_demo_fallback:
            return demo_news_results(query, sort_by=valid_sort, language=language, from_date=from_date)
        return {"articles": [], "total": 0, "demo": False, "filters": filters_meta}
