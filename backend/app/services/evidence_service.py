"""
evidence_service.py — Normalize retrieved sources, select relevant snippets,
and classify evidence relationships deterministically.

Follows TruthLens Product Rules:
- Never invents sources, quotes, dates, publishers, statistics, or URLs.
- Only extracts snippets verbatim from actual retrieved article coverage or
  explicitly marked Demo Mode articles.
- Classifies relationship as supports | contradicts | partially_supports | neutral.
"""
from __future__ import annotations

import re
from typing import Any

# Common English stopwords excluded during lexical overlap scoring
_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "been", "being", "by", "can",
    "could", "did", "do", "does", "for", "from", "had", "has", "have", "he",
    "her", "here", "his", "how", "in", "into", "is", "it", "its", "may", "more",
    "most", "new", "no", "not", "of", "on", "or", "other", "our", "out", "over",
    "said", "say", "says", "she", "should", "so", "some", "such", "than", "that",
    "the", "their", "them", "then", "there", "these", "they", "this", "those",
    "to", "up", "was", "we", "were", "what", "when", "where", "which", "while",
    "who", "will", "with", "would", "year", "years",
}

_CONTRADICTION_MARKERS = (
    "false", "debunk", "debunked", "no evidence", "lack peer review", "lacks evidence",
    "not true", "misleading", "dispute", "disputed", "contradict", "contradicts",
    "impossible", "unproven", "refute", "refuted", "denies", "denied", "inaccurate",
    "however", "contrary", "exaggerated", "unlikely", "failed to", "cannot",
)

_SUPPORT_MARKERS = (
    "confirm", "confirmed", "confirms", "verify", "verified", "according to",
    "published in", "peer-reviewed", "study finds", "data shows", "figures show",
    "reported", "demonstrated", "consistent with", "corroborate", "record",
)

_OPPOSITE_POLARITY_GROUPS: list[tuple[set[str], set[str]]] = [
    (
        {
            "rise", "rose", "risen", "rising", "increase", "increased", "increases",
            "increasing", "grow", "grew", "grown", "growing", "growth", "surge",
            "surged", "surges", "surging", "jump", "jumped", "climb", "climbed",
            "gain", "gained", "gains", "higher", "expand", "expanded", "expansion",
            "accelerate", "accelerated", "more", "up",
        },
        {
            "fall", "fell", "fallen", "falling", "decrease", "decreased", "decreases",
            "decreasing", "drop", "dropped", "drops", "dropping", "decline", "declined",
            "declines", "declining", "shrink", "shrank", "shrinking", "plummet",
            "plummeted", "slump", "slumped", "loss", "losses", "lower", "contract",
            "contracted", "contraction", "slow", "slowed", "fewer", "less", "down",
        },
    ),
    (
        {"safe", "effective", "proven", "confirmed", "legal", "approved", "allowed", "always"},
        {"unsafe", "ineffective", "unproven", "denied", "illegal", "rejected", "banned", "never"},
    ),
]

_NEGATION_TOKENS = {
    "not", "no", "never", "neither", "nor", "cannot",
    "can't", "didn't", "doesn't", "don't", "isn't", "aren't", "wasn't", "weren't", "won't",
}


def _has_polarity_conflict(claim_text: str, snippet_text: str) -> bool:
    """Detect opposite directional verbs/adjectives or asymmetric negation between claim and snippet."""
    claim_tokens = set(re.findall(r"[a-z']+", claim_text.lower()))
    snip_tokens = set(re.findall(r"[a-z']+", snippet_text.lower()))

    for pos_words, neg_words in _OPPOSITE_POLARITY_GROUPS:
        c_pos = bool(claim_tokens & pos_words)
        c_neg = bool(claim_tokens & neg_words)
        s_pos = bool(snip_tokens & pos_words)
        s_neg = bool(snip_tokens & neg_words)

        c_dir = (1 if c_pos else 0) - (1 if c_neg else 0)
        s_dir = (1 if s_pos else 0) - (1 if s_neg else 0)
        if c_dir != 0 and s_dir != 0 and c_dir != s_dir:
            return True

    c_has_neg = bool(claim_tokens & _NEGATION_TOKENS)
    s_has_neg = bool(snip_tokens & _NEGATION_TOKENS)
    if c_has_neg != s_has_neg:
        return True

    return False


def normalize_source_text(raw_text: str) -> str:
    """Clean HTML fragments, NewsAPI truncation markers like [+123 chars], and extra whitespace."""
    if not raw_text:
        return ""
    cleaned = re.sub(r"<[^>]+>", " ", raw_text)
    cleaned = re.sub(r"\[\+\d+\s*chars\]", "", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def _extract_keywords(text: str) -> set[str]:
    tokens = re.findall(r"[a-z0-9]+(?:\.[0-9]+)?", text.lower())
    return {t for t in tokens if len(t) > 2 and t not in _STOPWORDS}


def _extract_numbers(text: str) -> set[str]:
    return set(re.findall(r"\b\d+(?:\.\d+)?%?", text))


def split_sentences(text: str) -> list[str]:
    """Split normalized text into candidate sentences of usable snippet length."""
    norm = normalize_source_text(text)
    if not norm:
        return []
    parts = re.split(r"(?<=[.!?])\s+", norm)
    return [p.strip() for p in parts if len(p.strip()) >= 25]


def compute_relevance_score(claim_text: str, candidate_text: str) -> float:
    """
    Compute deterministic 0.0..1.0 relevance score between a claim and candidate text
    using keyword overlap and numeric overlap.
    """
    claim_kw = _extract_keywords(claim_text)
    cand_kw = _extract_keywords(candidate_text)
    if not claim_kw or not cand_kw:
        return 0.0

    overlap = claim_kw & cand_kw
    # Recall-weighted overlap (how much of the claim appears in the candidate)
    recall = len(overlap) / len(claim_kw)
    jaccard = len(overlap) / len(claim_kw | cand_kw)

    score = 0.70 * recall + 0.30 * jaccard

    claim_nums = _extract_numbers(claim_text)
    cand_nums = _extract_numbers(candidate_text)
    if claim_nums and (claim_nums & cand_nums):
        score += 0.12

    return round(min(1.0, score), 2)


def classify_relationship(claim_text: str, snippet_text: str, relevance: float) -> str:
    """
    Determine evidence relationship relative to the claim:
    supports | contradicts | partially_supports | neutral
    """
    if relevance < 0.18:
        return "neutral"

    lower_snip = snippet_text.lower()
    lower_claim = claim_text.lower()

    has_contradiction_cue = any(m in lower_snip for m in _CONTRADICTION_MARKERS)
    has_support_cue = any(m in lower_snip for m in _SUPPORT_MARKERS)

    # Check if numbers conflict directly when talking about the same metric/unit
    claim_nums = _extract_numbers(claim_text)
    snip_nums = _extract_numbers(snippet_text)
    numbers_match = bool(claim_nums & snip_nums)
    numbers_differ = bool(claim_nums and snip_nums and not numbers_match)

    # Explicit negation/contradiction phrasing that isn't simply echoed from the claim itself
    claim_has_neg = any(m in lower_claim for m in ("not ", "no evidence", "never", "cannot"))

    # Opposite directional/negation stance on overlapping subject terms contradicts the claim
    if relevance >= 0.30 and _has_polarity_conflict(claim_text, snippet_text):
        return "contradicts"

    if has_contradiction_cue and not claim_has_neg:
        if numbers_match or has_support_cue:
            return "partially_supports"
        return "contradicts"

    if numbers_differ and relevance >= 0.32:
        return "partially_supports"

    if (numbers_match or has_support_cue) and relevance >= 0.28:
        return "supports"

    if relevance >= 0.42:
        return "supports"

    if relevance >= 0.25:
        return "partially_supports"

    return "neutral"


def build_claim_search_query(claim_text: str, explicit_query: str | None = None) -> str:
    """Build a short neutral search query for NewsAPI from a claim."""
    if explicit_query and explicit_query.strip():
        return explicit_query.strip()[:100]
    words = [
        w for w in re.findall(r"[A-Za-z0-9]+", claim_text)
        if w.lower() not in _STOPWORDS and len(w) > 2
    ]
    return " ".join(words[:6])[:100] or "news"


def match_evidence_for_claim(
    claim_text: str,
    retrieved_sources: list[dict[str, Any]],
    min_relevance: float = 0.20,
    max_evidence: int = 4,
) -> list[dict[str, Any]]:
    """
    Select real, verbatim evidence snippets from retrieved source payloads for a single claim.

    Each item in `retrieved_sources` should contain:
    - title, url, source_name, domain, text/content/description, quality_score
    Returns a list of dicts ready to persist as Evidence rows.
    """
    candidates: list[dict[str, Any]] = []
    seen_urls: set[str] = set()

    for src in retrieved_sources:
        url = str(src.get("url") or "").strip()
        # Combine title + description + content from the actual retrieved article
        raw_parts = [
            src.get("description") or "",
            src.get("content") or "",
            src.get("title") or "",
        ]
        sentences = split_sentences(" ".join(raw_parts))
        if not sentences:
            fallback_norm = normalize_source_text(src.get("description") or src.get("title") or "")
            if len(fallback_norm) >= 20:
                sentences = [fallback_norm]

        best_sentence = ""
        best_score = 0.0
        for sent in sentences:
            score = compute_relevance_score(claim_text, sent)
            if score > best_score:
                best_score = score
                best_sentence = sent

        if best_score < min_relevance or not best_sentence:
            continue

        dedup_key = f"{url}|{best_sentence[:60]}"
        if dedup_key in seen_urls:
            continue
        seen_urls.add(dedup_key)

        rel = classify_relationship(claim_text, best_sentence, best_score)
        candidates.append(
            {
                "relationship_type": rel,
                "snippet": best_sentence[:600],
                "source_name": src.get("source_name") or src.get("domain") or "News Source",
                "source_url": url,
                "source_domain": src.get("domain") or "",
                "relevance_score": best_score,
                "source_quality": src.get("quality_score", 0.55),
            }
        )

    # Sort highest relevance * quality first
    candidates.sort(
        key=lambda item: (item["relevance_score"] * 0.7 + item["source_quality"] * 0.3),
        reverse=True,
    )
    return candidates[:max_evidence]
