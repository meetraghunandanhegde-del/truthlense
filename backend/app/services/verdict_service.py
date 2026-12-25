"""
verdict_service.py — Deterministic claim-level verdict aggregation and
transparent confidence estimation.

Follows TruthLens Product Rules & Section 12:
- Never delegates final verdict decisions solely to the LLM.
- Aggregates support, partial support, contradiction, source quality, and
  independent domain count into transparent verdicts and confidence estimates.
- Never produces binary "FAKE NEWS" or "TRUE ARTICLE" overall rulings.
"""
from __future__ import annotations

from typing import Any


def aggregate_claim_verdict(
    claim_type: str,
    evidence_items: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    Deterministically compute (verdict, confidence, fallback_explanation) from
    claim_type and retrieved evidence items.
    """
    ctype = (claim_type or "fact").lower().strip()

    # Non-checkable opinion or forward-looking prediction claims
    if ctype == "opinion":
        return {
            "verdict": "opinion",
            "confidence": 0.70,
            "explanation": (
                "This statement expresses a value judgment or perspective rather than "
                "a checkable factual assertion."
            ),
        }

    if ctype == "prediction":
        if not evidence_items:
            return {
                "verdict": "prediction",
                "confidence": 0.45,
                "explanation": (
                    "This is a forward-looking projection about future events and cannot "
                    "yet be verified against completed factual outcomes."
                ),
            }
        return {
            "verdict": "prediction",
            "confidence": 0.55,
            "explanation": (
                "This statement makes a future projection. Related reporting provides "
                "context, but future outcomes remain inherently uncertain."
            ),
        }

    # No evidence retrieved at all
    if not evidence_items:
        return {
            "verdict": "insufficient_evidence",
            "confidence": 0.15,
            "explanation": (
                "No independent matching evidence was retrieved from available coverage "
                "to confirm or dispute this claim."
            ),
        }

    supports = [e for e in evidence_items if e.get("relationship_type") == "supports"]
    partial = [e for e in evidence_items if e.get("relationship_type") == "partially_supports"]
    contradicts = [e for e in evidence_items if e.get("relationship_type") == "contradicts"]
    neutral = [e for e in evidence_items if e.get("relationship_type") == "neutral"]

    independent_domains = {
        (e.get("source_domain") or e.get("source_name") or "").lower()
        for e in evidence_items
        if e.get("source_domain") or e.get("source_name")
    }
    avg_relevance = sum(float(e.get("relevance_score") or 0.4) for e in evidence_items) / len(evidence_items)
    avg_quality = sum(float(e.get("source_quality") or 0.55) for e in evidence_items) / len(evidence_items)

    support_weight = sum(
        float(e.get("relevance_score") or 0.4) * float(e.get("source_quality") or 0.55)
        for e in supports
    ) + 0.5 * sum(
        float(e.get("relevance_score") or 0.4) * float(e.get("source_quality") or 0.55)
        for e in partial
    )
    contradict_weight = sum(
        float(e.get("relevance_score") or 0.4) * float(e.get("source_quality") or 0.55)
        for e in contradicts
    )

    # All retrieved snippets are weak/neutral
    if not supports and not partial and not contradicts:
        return {
            "verdict": "unverified",
            "confidence": round(max(0.15, min(0.40, avg_relevance * 0.5)), 2),
            "explanation": (
                f"Retrieved {len(neutral)} related mention(s), but none directly "
                "confirmed or contradicted the core claim."
            ),
        }

    # Both supporting and contradicting evidence found -> Mixed / Partially supported
    if (supports or partial) and contradicts:
        if contradict_weight > support_weight * 1.6 and len(contradicts) >= 2:
            verdict = "disputed"
            reason = (
                f"Multiple credible sources ({len(contradicts)}) contradict this claim, "
                f"outweighing partial/supporting mentions ({len(supports) + len(partial)})."
            )
            raw_conf = 0.55 + 0.25 * avg_quality + 0.10 * avg_relevance
        else:
            verdict = "partially_supported"
            reason = (
                f"Evidence is mixed: {len(supports) + len(partial)} source(s) partially or "
                f"fully align, while {len(contradicts)} source(s) raise contradictions."
            )
            raw_conf = 0.45 + 0.20 * avg_relevance
        return {
            "verdict": verdict,
            "confidence": round(max(0.25, min(0.85, raw_conf)), 2),
            "explanation": reason,
        }

    # Contradictions only
    if contradicts and not supports and not partial:
        verdict = "disputed"
        raw_conf = 0.50 + 0.20 * avg_relevance + 0.20 * avg_quality + (0.08 if len(contradicts) >= 2 else 0.0)
        return {
            "verdict": verdict,
            "confidence": round(max(0.40, min(0.92, raw_conf)), 2),
            "explanation": (
                f"{len(contradicts)} retrieved source(s) contain information that "
                "contradicts or challenges this claim."
            ),
        }

    # Partial support only (no full support, no direct contradiction)
    if partial and not supports:
        raw_conf = 0.40 + 0.25 * avg_relevance + 0.15 * avg_quality
        return {
            "verdict": "partially_supported",
            "confidence": round(max(0.35, min(0.75, raw_conf)), 2),
            "explanation": (
                f"{len(partial)} source(s) provide partial or tangential alignment, "
                "but full independent corroboration was not found."
            ),
        }

    # Supporting sources without contradiction
    support_domains = {
        (e.get("source_domain") or e.get("source_name") or "").lower()
        for e in supports
    }
    if len(support_domains) >= 2 and avg_quality >= 0.70 and avg_relevance >= 0.45:
        verdict = "supported"
        raw_conf = 0.65 + 0.20 * avg_quality + 0.12 * avg_relevance
        reason = (
            f"Corroborated across {len(support_domains)} independent sources "
            f"with an average assistive source score of {int(avg_quality * 100)}%."
        )
    else:
        verdict = "mostly_supported"
        raw_conf = 0.52 + 0.18 * avg_quality + 0.15 * avg_relevance
        if len(independent_domains) == 1:
            reason = (
                "Supported by 1 retrieved source; additional independent corroboration "
                "is recommended before treating this as settled."
            )
        else:
            reason = (
                f"Generally aligned with {len(supports)} retrieved source(s), though "
                "evidence depth or source authority is moderate."
            )

    return {
        "verdict": verdict,
        "confidence": round(max(0.30, min(0.95, raw_conf)), 2),
        "explanation": reason,
    }


def aggregate_overall_assessment(claims: list[dict[str, Any]]) -> tuple[str, float]:
    """
    Compute article-level assessment label (strictly from Section 4.7 non-binary labels)
    and an estimated overall confidence score.
    """
    total = len(claims)
    if total == 0:
        return "Insufficient evidence", 0.25

    verdicts = [c.get("verdict", "unverified") for c in claims]
    supported_cnt = sum(1 for v in verdicts if v == "supported")
    mostly_cnt = sum(1 for v in verdicts if v == "mostly_supported")
    partial_cnt = sum(1 for v in verdicts if v == "partially_supported")
    disputed_cnt = sum(1 for v in verdicts if v == "disputed")
    unverified_cnt = sum(1 for v in verdicts if v in ("unverified", "insufficient_evidence"))
    opinion_pred_cnt = sum(1 for v in verdicts if v in ("opinion", "prediction"))

    confidences = [float(c.get("confidence") or 0.5) for c in claims]
    avg_conf = round(sum(confidences) / len(confidences), 2)

    if opinion_pred_cnt > total * 0.6:
        return "Primarily opinion or prediction", avg_conf

    if disputed_cnt >= 1 and (disputed_cnt >= total * 0.25 or disputed_cnt >= 2):
        return "Contains disputed claims", avg_conf

    if unverified_cnt >= total * 0.75:
        return "Insufficient evidence", avg_conf

    positive = supported_cnt + mostly_cnt
    if positive >= total * 0.70 and disputed_cnt == 0:
        return "Mostly supported", avg_conf

    if partial_cnt > 0 or (positive > 0 and (disputed_cnt > 0 or unverified_cnt > 0)):
        return "Mixed evidence", avg_conf

    if unverified_cnt >= total * 0.4:
        return "Several claims need verification", avg_conf

    return "Mixed evidence", avg_conf
