from __future__ import annotations

from fastapi import APIRouter

from app.api.health import router as health_router
from app.api.settings import router as settings_router
from app.api.articles import router as articles_router
from app.api.analyses import router as analyses_router
from app.api.history import router as history_router
from app.api.news import router as news_router
from app.api.forward_check import router as forward_check_router

router = APIRouter()

router.include_router(health_router, tags=["health"])
router.include_router(settings_router, tags=["settings"])
router.include_router(articles_router, prefix="/articles", tags=["articles"])
router.include_router(analyses_router, prefix="/analyses", tags=["analyses"])
router.include_router(history_router, prefix="/history", tags=["history"])
router.include_router(news_router, prefix="/news", tags=["news"])
router.include_router(forward_check_router, prefix="/forward-check", tags=["forward-check"])
