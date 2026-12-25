from __future__ import annotations

from fastapi import APIRouter
from app.config import settings

router = APIRouter()


@router.get("/health")
def health_check():
    return {
        "status": "healthy",
        "app": "TruthLens API",
        "version": "1.0.0",
        "demo_mode": settings.is_demo,
    }


@router.get("/health/services")
def services_health():
    services = {
        "database": "ok",
        "demo_mode": settings.is_demo,
        "news_api": "configured" if settings.news_api_key not in ("demo", "demo_key_replace_me", "") else "not_configured",
        "ollama": "unknown",
    }
    # Try pinging Ollama
    try:
        import httpx
        r = httpx.get(f"{settings.ollama_base_url}/api/tags", timeout=2.0)
        services["ollama"] = "ok" if r.status_code == 200 else "error"
    except Exception:
        services["ollama"] = "unavailable"

    return {"status": "ok", "services": services}
