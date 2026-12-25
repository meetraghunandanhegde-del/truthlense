"""
fact_check_service.py — WhatsApp Forward Checker service powered by Ollama
(claim extraction + fallback) and Google Fact Check Tools API (claims:search).

Rules enforced:
- Reads GOOGLE_FACT_CHECK_API_KEY from backend settings (.env). Never logs or returns it.
- Never falls back to demo data or invents sources/fact-checks.
- Verifies that returned fact-checks genuinely match the forwarded claim
  (checking negations, numbers, dates, and places) and marks doubtful ones as
  "Related, may not be the same claim".
"""
from __future__ import annotations

import logging
import re
from datetime import datetime, timezone
from typing import Any, Optional

import httpx

from app.config import settings
from app.schemas.forward_check import (
    FactCheckMatch,
    ForwardCheckResponse,
    ForwardClaimResult,
)
from app.services.evidence_service import (
    _extract_numbers,
    _has_polarity_conflict,
    compute_relevance_score,
)
from app.services.ollama_client import extract_claims_from_article
from app.utils.logging import redact_secrets

logger = logging.getLogger(__name__)

_FORWARD_DISCLAIMER = (
    "TruthLens searches published fact-checks for claims extracted from forwarded messages. "
    "\"No published fact-check found\" does not mean a claim is true or false."
)

_MONTHS = {
    "january", "february", "march", "april", "may", "june",
    "july", "august", "september", "october", "november", "december",
    "jan", "feb", "mar", "apr", "jun", "jul", "aug", "sep", "sept", "oct", "nov", "dec",
}

_NON_PLACE_TITLECASE = {
    "the", "a", "an", "this", "that", "these", "those", "breaking", "urgent",
    "warning", "alert", "forward", "please", "share", "new", "study", "report",
    "claims", "claim", "government", "scientists", "doctors", "experts",
    "official", "confirmed", "false", "true", "fake", "whatsapp", "video",
    "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday",
    "indian", "american", "british", "chinese", "european",
} | _MONTHS


def _extract_years(text: str) -> set[str]:
    return set(re.findall(r"\b(?:19|20)\d{2}\b", text))


def _extract_months(text: str) -> set[str]:
    tokens = set(re.findall(r"\b[a-z]+\b", text.lower()))
    normalized = set()
    for t in tokens & _MONTHS:
        normalized.add(t[:3])
    return normalized


def _extract_non_year_numbers(text: str) -> set[str]:
    years = _extract_years(text)
    return {n.lower() for n in _extract_numbers(text) if n not in years}


def _extract_places_or_entities(text: str) -> set[str]:
    """Extract mid-sentence capitalized place/entity names (excluding grammar-capitalized sentence starts)."""
    tokens = re.findall(r"(?<!^)(?<![.!?]\s)\b([A-Z][a-zA-Z]{2,})\b", text)
    return {t.lower() for t in tokens if t.lower() not in _NON_PLACE_TITLECASE}


def verify_fact_check_match(
    claim_text: str,
    reviewed_claim: str,
    review_title: str = "",
) -> tuple[bool, str, Optional[str]]:
    """
    Check whether a published fact-check actually reviews the same claim.
    Inspects negations/direction, numbers, dates/years, places/entities, and overlap.
    Returns (is_same_claim, match_label, mismatch_reason).
    """
    target = (reviewed_claim or review_title or "").strip()
    if not target:
        return (
            False,
            "Related, may not be the same claim",
            "The fact-check entry did not include claim text for comparison.",
        )

    relevance = compute_relevance_score(claim_text, target)

    # 1. Opposite polarity / negation mismatch (e.g., rose vs fell, is vs is not)
    if _has_polarity_conflict(claim_text, target):
        return (
            False,
            "Related, may not be the same claim",
            "Negation or directional wording differs from your claim.",
        )

    # 2. Numeric & year mismatch (detects differing quantities or years like 500 vs 2000 or 2026 vs 2021)
    claim_all_nums = {n.lower() for n in _extract_numbers(claim_text)}
    target_all_nums = {n.lower() for n in _extract_numbers(target)}
    only_claim_nums = claim_all_nums - target_all_nums
    only_target_nums = target_all_nums - claim_all_nums
    if only_claim_nums and only_target_nums:
        if any(re.fullmatch(r"(?:19|20)\d{2}", n) for n in only_claim_nums | only_target_nums) and not _extract_non_year_numbers(claim_text):
            return (
                False,
                "Related, may not be the same claim",
                "Dates or years differ between the forwarded claim and the reviewed claim.",
            )
        return (
            False,
            "Related, may not be the same claim",
            "Numbers or dates differ between the forwarded claim and the reviewed claim.",
        )

    # 3. Month mismatch
    claim_months = _extract_months(claim_text)
    target_months = _extract_months(target)
    if claim_months and target_months and not (claim_months & target_months):
        return (
            False,
            "Related, may not be the same claim",
            "Dates or months differ between the forwarded claim and the reviewed claim.",
        )

    # 4. Place / named entity mismatch (e.g., Delhi vs Mumbai, India vs Brazil)
    claim_places = _extract_places_or_entities(claim_text)
    target_places = _extract_places_or_entities(target)
    if (claim_places - target_places) and (target_places - claim_places):
        return (
            False,
            "Related, may not be the same claim",
            "Locations or named entities differ between the two claims.",
        )

    # 5. Overall lexical alignment threshold
    if relevance < 0.35:
        return (
            False,
            "Related, may not be the same claim",
            "Related topic, but wording and specifics may refer to a different claim.",
        )

    return True, "Match", None


async def search_google_fact_check(
    claim_text: str,
    api_key: str,
) -> tuple[list[FactCheckMatch], Optional[str]]:
    """
    Query Google Fact Check Tools API (claims:search) for a single claim.
    Returns (matches, error_message). Never logs or exposes `api_key`.
    """
    base_url = settings.GOOGLE_FACT_CHECK_BASE_URL.rstrip("/")
    endpoint = f"{base_url}/claims:search"
    params = {
        "query": claim_text[:250],
        "languageCode": "en",
        "pageSize": 5,
        "key": api_key,
    }

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(endpoint, params=params)
            if resp.status_code == 429:
                return [], "Google Fact Check API rate limit reached. Please wait a moment and try again."
            if resp.status_code in (401, 403):
                return [], "Google Fact Check API rejected the configured key or quota. Verify GOOGLE_FACT_CHECK_API_KEY in backend/.env."
            resp.raise_for_status()
            payload: dict[str, Any] = resp.json()
    except httpx.TimeoutException:
        logger.warning("Google Fact Check API timed out for query")
        return [], "Google Fact Check API request timed out. Please try again."
    except httpx.HTTPStatusError as exc:
        logger.warning("Google Fact Check API HTTP error: %s", redact_secrets(str(exc)))
        return [], f"Google Fact Check service returned an error (HTTP {exc.response.status_code})."
    except httpx.HTTPError as exc:
        logger.warning("Google Fact Check API network error: %s", redact_secrets(str(exc)))
        return [], "Could not connect to the Google Fact Check service. Please try again."
    except Exception as exc:
        logger.warning("Unexpected Fact Check error: %s", redact_secrets(str(exc)))
        return [], "Could not complete fact-check search right now."

    matches: list[FactCheckMatch] = []
    for item in payload.get("claims", []) or []:
        reviewed_claim = str(item.get("text") or "").strip()
        claimant = item.get("claimant")
        for review in item.get("claimReview", []) or []:
            publisher_obj = review.get("publisher") or {}
            publisher_name = str(
                publisher_obj.get("name") or publisher_obj.get("site") or "Fact-Checking Organization"
            ).strip()
            publisher_site = publisher_obj.get("site")
            rating = str(review.get("textualRating") or "Reviewed").strip()
            review_date = review.get("reviewDate") or item.get("claimDate")
            review_url = review.get("url")
            review_title = str(review.get("title") or "").strip() or None

            is_same, match_label, mismatch_reason = verify_fact_check_match(
                claim_text=claim_text,
                reviewed_claim=reviewed_claim,
                review_title=review_title or "",
            )

            matches.append(
                FactCheckMatch(
                    reviewed_claim=reviewed_claim or (review_title or "Published fact-check"),
                    claimant=str(claimant).strip() if claimant else None,
                    publisher=publisher_name,
                    publisher_site=str(publisher_site).strip() if publisher_site else None,
                    rating=rating,
                    review_date=str(review_date).strip() if review_date else None,
                    url=str(review_url).strip() if review_url else None,
                    title=review_title,
                    is_same_claim=is_same,
                    match_label=match_label,  # type: ignore[arg-type]
                    mismatch_reason=mismatch_reason,
                )
            )

    # Sort exact/verified matches before doubtful matches
    matches.sort(key=lambda m: (0 if m.is_same_claim else 1))
    return matches[:5], None


async def check_forwarded_message(text: str) -> ForwardCheckResponse:
    """
    Extract up to 3 checkable claims from a forwarded message using the existing
    LLM service (with its built-in fallback) and search Google Fact Check Tools API.
    """
    cleaned = (text or "").strip()
    raw_claims = await extract_claims_from_article(cleaned, max_retries=2, max_claims=3)
    if not raw_claims and cleaned:
        raw_claims = [{"claim_number": 1, "text": cleaned[:320], "claim_type": "fact"}]

    extracted = raw_claims[:3]
    api_key = (settings.GOOGLE_FACT_CHECK_API_KEY or "").strip()
    checked_at = datetime.now(timezone.utc).isoformat()

    if not api_key:
        claim_results = [
            ForwardClaimResult(
                claim_number=idx,
                claim_text=str(c.get("text") or "").strip(),
                claim_type=str(c.get("claim_type") or "fact"),
                status="api_error",
                notice="Google Fact Check API key is not configured.",
                matches=[],
            )
            for idx, c in enumerate(extracted, start=1)
            if str(c.get("text") or "").strip()
        ]
        return ForwardCheckResponse(
            checked_at=checked_at,
            api_configured=False,
            extracted_count=len(claim_results),
            error_message=(
                "Google Fact Check API key is not configured. "
                "Add GOOGLE_FACT_CHECK_API_KEY to backend/.env to search published fact-checks."
            ),
            claims=claim_results,
            disclaimer=_FORWARD_DISCLAIMER,
        )

    claim_results: list[ForwardClaimResult] = []
    top_error: Optional[str] = None

    for idx, cd in enumerate(extracted, start=1):
        claim_text = str(cd.get("text") or "").strip()
        if not claim_text:
            continue

        matches, err = await search_google_fact_check(claim_text, api_key)
        if err:
            if not top_error:
                top_error = err
            claim_results.append(
                ForwardClaimResult(
                    claim_number=idx,
                    claim_text=claim_text,
                    claim_type=str(cd.get("claim_type") or "fact"),
                    status="api_error",
                    notice=err,
                    matches=[],
                )
            )
        elif not matches:
            claim_results.append(
                ForwardClaimResult(
                    claim_number=idx,
                    claim_text=claim_text,
                    claim_type=str(cd.get("claim_type") or "fact"),
                    status="no_match",
                    notice="No published fact-check found. This does not mean the claim is true or false.",
                    matches=[],
                )
            )
        else:
            claim_results.append(
                ForwardClaimResult(
                    claim_number=idx,
                    claim_text=claim_text,
                    claim_type=str(cd.get("claim_type") or "fact"),
                    status="matched",
                    notice=None,
                    matches=matches,
                )
            )

    return ForwardCheckResponse(
        checked_at=checked_at,
        api_configured=True,
        extracted_count=len(claim_results),
        error_message=top_error,
        claims=claim_results,
        disclaimer=_FORWARD_DISCLAIMER,
    )
