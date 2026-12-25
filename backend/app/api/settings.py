from __future__ import annotations

from fastapi import APIRouter
from app.config import settings

router = APIRouter()


@router.get("/settings/status")
def get_status():
    return {
        "app_env": settings.APP_ENV,
        "demo_mode": settings.is_demo,
        "llm_provider": settings.LLM_PROVIDER,
        "ollama_base_url": settings.ollama_base_url,
        "ollama_url": settings.ollama_base_url,
        "ollama_model": settings.ollama_model,
        "news_api_configured": settings.news_api_key not in ("demo", "demo_key_replace_me", "your_newsapi_key_here", ""),
        "tavily_configured": bool(settings.TAVILY_API_KEY.strip()),
        "fact_check_api_configured": bool(settings.GOOGLE_FACT_CHECK_API_KEY.strip()),
        "enable_tavily": settings.ENABLE_TAVILY,
        "enable_fact_check_api": settings.ENABLE_FACT_CHECK_API,
        "max_article_characters": settings.MAX_ARTICLE_LENGTH,
        "max_claims_per_article": 8,
    }
