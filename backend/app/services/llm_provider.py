from __future__ import annotations

from typing import Any, List, Protocol

from app.config import settings
from app.services.ollama_client import (
    check_ollama_available,
    extract_claims_from_article,
    generate_evidence_explanation,
)


class LLMProvider(Protocol):
    """Provider abstraction for claim extraction and evidence explanations.

    Local Ollama is the default portfolio/demo provider. Cloud adapters (e.g. Gemini or
    OpenAI) can implement this same protocol without changing pipeline callers.
    """

    name: str

    async def health_check(self) -> bool: ...

    async def extract_claims(self, content: str, max_claims: int = 8) -> list[dict]: ...

    async def explain_evidence(
        self,
        claim_text: str,
        claim_type: str,
        verdict: str,
        confidence: float,
        evidence_items: List[dict[str, Any]],
        fallback_explanation: str,
    ) -> str: ...


class OllamaProvider:
    """Default local LLM provider backed by Ollama."""

    name = "ollama"

    async def health_check(self) -> bool:
        return await check_ollama_available()

    async def extract_claims(self, content: str, max_claims: int = 8) -> list[dict]:
        return await extract_claims_from_article(content, max_claims=max_claims)

    async def explain_evidence(
        self,
        claim_text: str,
        claim_type: str,
        verdict: str,
        confidence: float,
        evidence_items: List[dict[str, Any]],
        fallback_explanation: str,
    ) -> str:
        return await generate_evidence_explanation(
            claim_text=claim_text,
            claim_type=claim_type,
            verdict=verdict,
            confidence=confidence,
            evidence_items=evidence_items,
            fallback_explanation=fallback_explanation,
        )


def get_llm_provider() -> LLMProvider:
    """Return the configured LLM provider (defaults to local Ollama)."""
    provider_name = settings.LLM_PROVIDER.strip().lower()
    if provider_name == "ollama":
        return OllamaProvider()
    raise ValueError(
        f"LLM provider '{provider_name}' is not enabled in this build. "
        "Keep LLM_PROVIDER=ollama for local/demo use or register a cloud adapter."
    )
