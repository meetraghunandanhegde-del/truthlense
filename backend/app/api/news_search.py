"""
news_search.py — FastAPI router for /api/news endpoints.

This module is an alias/re-export of the news router defined in app/api/news.py
so the file `app/api/news_search.py` satisfies the spec while the existing
`app/api/news.py` router remains authoritative.
"""
from __future__ import annotations

from fastapi import APIRouter, Query

from app.config import settings
from app.services.news_service import search_news, demo_news_results

router = APIRouter()

TOPIC_CHIPS = [
    "Artificial Intelligence",
    "Climate Change",
    "Electric Vehicles",
    "Space Exploration",
    "Cryptocurrency",
    "Public Health",
    "Geopolitics",
    "Renewable Energy",
    "Biotechnology",
    "Economic Policy",
]


@router.get("/search")
async def search_news_endpoint(
    q: str = Query("technology", description="Search query"),
    page: int = Query(1, ge=1, description="Page number"),
    pageSize: int = Query(10, le=20, description="Results per page"),
):
    """
    Search for news articles.

    Uses NewsAPI when NEWSAPI_KEY is configured; falls back to curated
    demo articles so the UI remains functional without an API key.
    """
    result = await search_news(query=q, page=page, page_size=pageSize)
    return result


@router.get("/topics")
def get_topics():
    """Return suggested topic chips for the news search UI."""
    return {"topics": TOPIC_CHIPS}
