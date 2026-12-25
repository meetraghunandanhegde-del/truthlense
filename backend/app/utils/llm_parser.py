from __future__ import annotations

import json
import logging
import re
from typing import Any

logger = logging.getLogger(__name__)

VALID_CLAIM_TYPES = {"fact", "statistic", "prediction", "opinion"}
VALID_IMPORTANCES = {"low", "medium", "high"}
VALID_VERDICTS = {
    "supported",
    "mostly_supported",
    "partially_supported",
    "disputed",
    "unverified",
    "insufficient_evidence",
    "opinion",
    "prediction",
}


def _extract_json_array(raw: str) -> str:
    """Extract the first JSON array from raw text, stripping markdown fences."""
    # Strip markdown code fences
    raw = re.sub(r"```(?:json)?", "", raw).strip()

    # Find the outermost [ ... ]
    start = raw.find("[")
    if start == -1:
        return "[]"

    depth = 0
    for i, ch in enumerate(raw[start:], start=start):
        if ch == "[":
            depth += 1
        elif ch == "]":
            depth -= 1
            if depth == 0:
                return raw[start : i + 1]

    return "[]"


def _sanitise_claim(obj: Any, index: int) -> dict | None:
    """Validate and coerce one claim dict returned by the LLM."""
    if not isinstance(obj, dict):
        return None

    text = str(obj.get("text", "")).strip()
    if not text:
        return None

    claim_type = str(obj.get("claim_type", "fact")).lower()
    if claim_type not in VALID_CLAIM_TYPES:
        claim_type = "fact"

    importance = str(obj.get("importance", "medium")).lower()
    if importance not in VALID_IMPORTANCES:
        importance = "medium"

    verdict = str(obj.get("verdict", "unverified")).lower()
    if verdict not in VALID_VERDICTS:
        verdict = "unverified"

    try:
        confidence = float(obj.get("confidence", 0.5))
        confidence = max(0.0, min(1.0, confidence))
    except (TypeError, ValueError):
        confidence = 0.5

    explanation = str(obj.get("explanation", "")).strip() or None

    claim_number = obj.get("claim_number")
    if not isinstance(claim_number, int) or claim_number < 1:
        claim_number = index + 1

    original_paragraph = obj.get("original_paragraph")
    if not isinstance(original_paragraph, int) or original_paragraph < 1:
        original_paragraph = None

    search_query = str(obj.get("search_query", "")).strip() or None

    return {
        "claim_number": claim_number,
        "text": text[:2000],
        "claim_type": claim_type,
        "importance": importance,
        "verdict": verdict,
        "confidence": confidence,
        "explanation": explanation,
        "original_paragraph": original_paragraph,
        "search_query": search_query,
    }


def parse_claims(raw_text: str) -> list[dict]:
    """
    Parse a raw LLM response string into a validated list of claim dicts.

    Returns an empty list if the response cannot be parsed or contains no
    valid claims (the caller is responsible for falling back to demo claims).
    """
    if not raw_text or not raw_text.strip():
        return []

    json_str = _extract_json_array(raw_text)
    try:
        parsed = json.loads(json_str)
    except json.JSONDecodeError as exc:
        logger.warning("Failed to parse LLM JSON response: %s | raw=%r", exc, raw_text[:200])
        return []

    if not isinstance(parsed, list):
        logger.warning("LLM response was not a JSON array: %r", raw_text[:200])
        return []

    claims: list[dict] = []
    for i, item in enumerate(parsed):
        sanitised = _sanitise_claim(item, i)
        if sanitised:
            claims.append(sanitised)

    # Deduplicate by claim_number
    seen: set[int] = set()
    unique: list[dict] = []
    for c in claims:
        if c["claim_number"] not in seen:
            seen.add(c["claim_number"])
            unique.append(c)

    logger.debug("parse_claims: extracted %d valid claims from LLM response", len(unique))
    return unique
