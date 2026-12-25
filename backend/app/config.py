from __future__ import annotations

import json
from typing import Annotated, Any, List

from pydantic import AliasChoices, Field, field_validator
from pydantic_settings import BaseSettings, NoDecode


class Settings(BaseSettings):
    # Environment & Server
    APP_ENV: str = "development"
    API_HOST: str = "0.0.0.0"
    API_PORT: int = Field(
        default=8000,
        validation_alias=AliasChoices("PORT", "API_PORT"),
    )

    # Database
    DATABASE_URL: str = "sqlite:///./data/truthlens.db"

    # LLM Provider (Ollama local default; extensible for cloud adapters later)
    LLM_PROVIDER: str = "ollama"
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.2:3b"

    # NewsAPI (accepts both NEWS_API_KEY from prompt spec and legacy NEWSAPI_KEY)
    NEWSAPI_KEY: str = Field(
        default="",
        validation_alias=AliasChoices("NEWS_API_KEY", "NEWSAPI_KEY"),
    )
    NEWSAPI_BASE_URL: str = "https://newsapi.org/v2"

    # Optional external integrations (post-MVP)
    TAVILY_API_KEY: str = ""
    GOOGLE_FACT_CHECK_API_KEY: str = ""
    GOOGLE_FACT_CHECK_BASE_URL: str = "https://factchecktools.googleapis.com/v1alpha1"
    ENABLE_TAVILY: bool = False
    ENABLE_FACT_CHECK_API: bool = False

    # CORS (supports JSON array or comma-separated origins string in production)
    CORS_ORIGINS: Annotated[List[str], NoDecode] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def _parse_cors_origins(cls, value: Any) -> List[str]:
        if isinstance(value, str):
            stripped = value.strip()
            if not stripped:
                return []
            if stripped.startswith("["):
                parsed = json.loads(stripped)
                return [str(origin).strip() for origin in parsed if str(origin).strip()]
            return [origin.strip() for origin in stripped.split(",") if origin.strip()]
        if isinstance(value, list):
            return [str(origin).strip() for origin in value if str(origin).strip()]
        return ["http://localhost:5173"]

    # Limits
    MAX_ARTICLE_LENGTH: int = 50000
    MIN_ARTICLE_LENGTH: int = 100

    # App
    DEBUG: bool = True
    DEMO_MODE: bool = True

    # Legacy / convenience aliases kept for backwards compat with existing code
    # (the existing api/news.py and health.py reference these attribute names)
    model_config = {
        "env_file": ".env",
        "extra": "ignore",
        "populate_by_name": True,
    }

    # ---- Computed properties ----

    @property
    def ollama_base_url(self) -> str:  # noqa: D401
        return self.OLLAMA_BASE_URL

    @property
    def ollama_model(self) -> str:
        return self.OLLAMA_MODEL

    @property
    def newsapi_key(self) -> str:
        return self.NEWSAPI_KEY

    @property
    def newsapi_base_url(self) -> str:
        return self.NEWSAPI_BASE_URL

    @property
    def news_api_key(self) -> str:
        """Legacy alias used in app/api/news.py and app/config.py helpers."""
        return self.NEWSAPI_KEY

    @property
    def database_url(self) -> str:
        """Legacy alias used in app/database.py."""
        return self.DATABASE_URL

    @property
    def debug(self) -> bool:
        return self.DEBUG

    @property
    def frontend_url(self) -> str:
        """Legacy alias used in app/main.py."""
        return self.CORS_ORIGINS[0] if self.CORS_ORIGINS else "http://localhost:5173"

    @property
    def is_demo(self) -> bool:
        return self.DEMO_MODE or self.NEWSAPI_KEY in (
            "demo",
            "demo_key_replace_me",
            "your_newsapi_key_here",
            "",
        )


settings = Settings()
