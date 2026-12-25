from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import Any

import httpx

from app.config import settings
from app.utils.llm_parser import parse_claims

logger = logging.getLogger(__name__)

_PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"

SYSTEM_PROMPT = """You are a claim extraction expert. Extract checkable factual claims from the article text.
Return ONLY a valid JSON array. No other text. Each object must have exactly these keys:
- claim_number (integer, starting from 1)
- text (string, the exact claim)
- claim_type (string: exactly one of "fact", "statistic", "prediction", "opinion")
- importance (string: exactly one of "low", "medium", "high")
- original_paragraph (integer, 1-based paragraph index)
- search_query (string, 3-7 neutral search keywords for finding related news coverage)

Extract 3-8 claims. Focus on verifiable factual claims and notable statistics."""


def _load_prompt(filename: str, fallback: str) -> str:
    """Load a prompt template from app/prompts/, returning fallback if missing."""
    path = _PROMPTS_DIR / filename
    try:
        if path.exists():
            return path.read_text(encoding="utf-8")
    except Exception as exc:
        logger.warning("Could not read prompt file %s: %s", filename, exc)
    return fallback


async def _post_ollama_generate(
    client: httpx.AsyncClient,
    prompt: str,
    system: str = SYSTEM_PROMPT,
) -> str:
    """Send a single non-streaming /api/generate request to Ollama."""
    response = await client.post(
        f"{settings.ollama_base_url}/api/generate",
        json={
            "model": settings.ollama_model,
            "prompt": prompt,
            "system": system,
            "stream": False,
            "options": {"temperature": 0.0},
        },
    )
    response.raise_for_status()
    data: dict[str, Any] = response.json()
    return str(data.get("response", ""))


async def extract_claims_from_article(
    content: str,
    max_retries: int = 3,
    max_claims: int = 8,
) -> list[dict]:
    """
    Call Ollama to extract structured claims from article content.

    If Ollama returns malformed JSON, retries once with a targeted JSON repair
    prompt before falling back. Falls back gracefully when Ollama is unreachable.
    """
    template = _load_prompt(
        "claim_extraction.txt",
        "Extract between 3 and {max_claims} claims as a JSON array.\n\nArticle text:\n{article_text}\n",
    )
    prompt = template.format(
        max_claims=max_claims,
        article_text=content[:8000],
    )

    timeout = httpx.Timeout(connect=2.0, read=60.0, write=10.0, pool=5.0)

    for attempt in range(max_retries):
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                raw_text = await _post_ollama_generate(client, prompt, system=SYSTEM_PROMPT)
                claims = parse_claims(raw_text)
                if claims:
                    logger.info(
                        "Ollama extracted %d claims on attempt %d",
                        len(claims),
                        attempt + 1,
                    )
                    return claims[:max_claims]

                # Retry once with a JSON repair prompt when output was non-empty but invalid JSON
                if raw_text.strip():
                    logger.warning(
                        "Ollama returned invalid JSON on attempt %d; attempting repair prompt",
                        attempt + 1,
                    )
                    repair_prompt = (
                        "Your previous output could not be parsed as a valid JSON array.\n"
                        "Convert the following text into ONLY a valid JSON array of claim objects "
                        "with keys claim_number, text, claim_type, importance, original_paragraph, search_query. "
                        "Output no markdown fences and no extra prose:\n\n"
                        f"{raw_text[:4000]}"
                    )
                    repaired_raw = await _post_ollama_generate(
                        client, repair_prompt, system="Return ONLY valid JSON."
                    )
                    repaired_claims = parse_claims(repaired_raw)
                    if repaired_claims:
                        logger.info("JSON repair prompt succeeded (%d claims)", len(repaired_claims))
                        return repaired_claims[:max_claims]

                logger.warning(
                    "Ollama returned empty/unparseable claims on attempt %d", attempt + 1
                )

        except (httpx.ConnectError, httpx.TimeoutException) as exc:
            logger.warning("Ollama attempt %d connection error: %s", attempt + 1, exc)
            if attempt < max_retries - 1:
                await asyncio.sleep(2**attempt)
        except httpx.HTTPStatusError as exc:
            logger.error("Ollama HTTP %s error: %s", exc.response.status_code, exc)
            break
        except Exception as exc:
            logger.error("Ollama unexpected error: %s", exc)
            break

    logger.warning("Ollama unavailable after %d attempts; using fallback claims", max_retries)
    return get_fallback_claims(content)


async def generate_evidence_explanation(
    claim_text: str,
    claim_type: str,
    verdict: str,
    confidence: float,
    evidence_items: list[dict[str, Any]],
    fallback_explanation: str,
) -> str:
    """
    Ask Ollama to write a concise plain-language explanation grounded ONLY in
    the stored evidence items. Returns fallback_explanation if Ollama is unavailable.
    """
    if not evidence_items:
        return fallback_explanation

    evidence_lines = []
    for idx, ev in enumerate(evidence_items[:5], start=1):
        rel = ev.get("relationship_type", "neutral")
        src = ev.get("source_name") or ev.get("source_domain") or "Source"
        snippet = ev.get("snippet", "")
        evidence_lines.append(f"[{idx}] ({rel}) {src}: {snippet}")

    template = _load_prompt(
        "evidence_explanation.txt",
        "Claim: {claim_text}\nVerdict: {verdict} ({confidence_pct}%)\nEvidence:\n{evidence_summary}\nExplain:",
    )
    prompt = template.format(
        claim_text=claim_text,
        claim_type=claim_type,
        verdict=verdict,
        confidence_pct=round(confidence * 100),
        evidence_summary="\n".join(evidence_lines),
    )

    timeout = httpx.Timeout(connect=1.5, read=25.0, write=5.0, pool=3.0)
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            text = await _post_ollama_generate(
                client,
                prompt,
                system="You write brief, neutral fact-checking explanations using only the provided evidence.",
            )
            cleaned = text.strip()
            if cleaned and len(cleaned) >= 20:
                return cleaned[:1000]
    except Exception as exc:
        logger.debug("Skipping Ollama explanation (using deterministic fallback): %s", exc)

    return fallback_explanation


def get_fallback_claims(content: str) -> list[dict]:
    """
    Generate deterministic heuristic + notice claims when Ollama is unavailable.

    Includes an explicit notice that Ollama was unavailable plus heuristic
    sentences extracted directly from the article text so the rest of the
    evidence pipeline can still run meaningfully.
    """
    import re

    claims: list[dict] = [
        {
            "claim_number": 1,
            "text": (
                "Automated LLM claim extraction could not run because the local Ollama "
                "service was unavailable; heuristic sentence extraction was used."
            ),
            "claim_type": "fact",
            "importance": "low",
            "verdict": "unverified",
            "confidence": 0.0,
            "explanation": (
                "Ollama LLM service was unavailable during analysis. "
                "Start Ollama with llama3.2:3b for full AI-assisted claim extraction."
            ),
            "original_paragraph": 1,
            "search_query": None,
        }
    ]

    # Extract up to 3 informative sentences from the article itself (without inventing anything)
    sentences = [
        s.strip()
        for s in re.split(r"(?<=[.!?])\s+", content.strip())
        if 35 <= len(s.strip()) <= 320
    ]
    for idx, sentence in enumerate(sentences[:3], start=2):
        has_number = bool(re.search(r"\d+%?|\$\d+", sentence))
        is_future = bool(re.search(r"\b(will|predict|project|forecast|by 20\d\d|expect)\b", sentence.lower()))
        ctype = "prediction" if is_future else ("statistic" if has_number else "fact")
        claims.append(
            {
                "claim_number": idx,
                "text": sentence,
                "claim_type": ctype,
                "importance": "high" if has_number else "medium",
                "verdict": "unverified",
                "confidence": 0.35,
                "explanation": "Extracted via fallback sentence segmentation (Ollama unavailable).",
                "original_paragraph": 1,
                "search_query": " ".join(re.findall(r"[A-Za-z0-9]{4,}", sentence)[:6]),
            }
        )

    return claims


async def check_ollama_available() -> bool:
    """Quick health-check: returns True if Ollama is reachable within 2 seconds."""
    try:
        async with httpx.AsyncClient(timeout=2.0) as client:
            r = await client.get(f"{settings.ollama_base_url}/api/tags")
            return r.status_code == 200
    except Exception:
        return False
