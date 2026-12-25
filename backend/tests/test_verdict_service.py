from __future__ import annotations

from types import SimpleNamespace

from app.services.evidence_service import (
    classify_relationship,
    compute_relevance_score,
    match_evidence_for_claim,
    normalize_source_text,
)
from app.services.report_service import build_markdown_report
from app.services.source_quality_service import classify_source_category, evaluate_source_quality
from app.services.verdict_service import aggregate_claim_verdict, aggregate_overall_assessment


# ---------------------------------------------------------------------------
# source_quality_service tests
# ---------------------------------------------------------------------------


def test_source_category_classification():
    assert classify_source_category("nih.gov")[0] == "government"
    assert classify_source_category("nature.com")[0] == "university_research"
    assert classify_source_category("reuters.com")[0] == "news_organization"
    assert classify_source_category("politifact.com")[0] == "fact_checking"
    assert classify_source_category("mckinsey.com")[0] == "industry_report"
    assert classify_source_category("substack.com")[0] == "blog_opinion"
    assert classify_source_category("randomunknownsite.xyz")[0] == "unknown"


def test_source_quality_transparent_explanation():
    low = evaluate_source_quality(url="https://randomunknownsite.xyz/post", is_demo=False)
    assert low["quality_score"] < 0.60
    assert "could not be independently verified" in low["explanation"]

    high = evaluate_source_quality(
        url="https://www.nih.gov/news/study-2026",
        author="Dr. Jane Doe",
        published_at="2026-11-01T10:00:00Z",
    )
    assert high["quality_score"] >= 0.90
    assert high["source_type"] == "government"


# ---------------------------------------------------------------------------
# evidence_service tests
# ---------------------------------------------------------------------------


def test_normalize_source_text_strips_html_and_newsapi_marker():
    raw = "<p>Electric vehicle sales rose 40% in Q3 2026.</p> [+1420 chars]"
    assert normalize_source_text(raw) == "Electric vehicle sales rose 40% in Q3 2026."


def test_match_evidence_for_claim_returns_real_snippets_only():
    claim = "Electric vehicle sales rose 40 percent in Q3 2026 worldwide."
    sources = [
        {
            "title": "EV Sales Report",
            "description": "Electric vehicle sales rose 40 percent in Q3 2026 according to industry figures.",
            "content": "Total units reached 3.2 million worldwide.",
            "url": "https://reuters.com/ev-q3-2026",
            "source_name": "Reuters",
            "domain": "reuters.com",
            "quality_score": 0.90,
        },
        {
            "title": "Cooking Recipes for Autumn",
            "description": "Pumpkin soup recipes with roasted garlic and herbs.",
            "content": "Simmer for 20 minutes until smooth.",
            "url": "https://example.com/cooking",
            "source_name": "Food Blog",
            "domain": "example.com",
            "quality_score": 0.45,
        },
    ]

    matches = match_evidence_for_claim(claim, sources)
    assert len(matches) == 1
    assert matches[0]["source_url"] == "https://reuters.com/ev-q3-2026"
    assert matches[0]["relationship_type"] == "supports"
    assert "Electric vehicle sales rose 40 percent" in matches[0]["snippet"]


def test_classify_contradiction_cue():
    claim = "Q-Core Pro eliminates 100% of hallucinations at room temperature."
    snippet = "Researchers say zero-error operation at room temperature is impossible and unproven."
    rel = classify_relationship(claim, snippet, compute_relevance_score(claim, snippet))
    assert rel == "contradicts"


def test_classify_opposite_direction_polarity_contradicts():
    snippet = "Electric vehicle sales rose 40% in Q3 2026 according to industry figures."
    rose_claim = "Electric vehicle sales rose 40% in Q3 2026."
    fell_claim = "Electric vehicle sales fell 40% in Q3 2026."

    assert (
        classify_relationship(rose_claim, snippet, compute_relevance_score(rose_claim, snippet))
        == "supports"
    )
    assert (
        classify_relationship(fell_claim, snippet, compute_relevance_score(fell_claim, snippet))
        == "contradicts"
    )

    assert (
        classify_relationship(
            "Solar module prices increased by 30% last year.",
            "Global solar module prices decreased by 30% last year.",
            0.75,
        )
        == "contradicts"
    )
    assert (
        classify_relationship(
            "The new battery technology is safe for commercial aircraft.",
            "Aviation regulators concluded the new battery technology is not safe for commercial aircraft.",
            0.75,
        )
        == "contradicts"
    )


# ---------------------------------------------------------------------------
# verdict_service tests
# ---------------------------------------------------------------------------


def test_verdict_no_evidence_is_insufficient_evidence():
    res = aggregate_claim_verdict("fact", [])
    assert res["verdict"] == "insufficient_evidence"
    assert res["confidence"] < 0.30


def test_verdict_opinion_and_prediction():
    op = aggregate_claim_verdict("opinion", [])
    assert op["verdict"] == "opinion"

    pred = aggregate_claim_verdict("prediction", [])
    assert pred["verdict"] == "prediction"


def test_verdict_multiple_supporting_sources():
    evidence = [
        {
            "relationship_type": "supports",
            "source_domain": "reuters.com",
            "source_name": "Reuters",
            "relevance_score": 0.78,
            "source_quality": 0.90,
        },
        {
            "relationship_type": "supports",
            "source_domain": "apnews.com",
            "source_name": "AP News",
            "relevance_score": 0.74,
            "source_quality": 0.90,
        },
    ]
    res = aggregate_claim_verdict("fact", evidence)
    assert res["verdict"] == "supported"
    assert res["confidence"] >= 0.75


def test_verdict_conflicting_evidence_becomes_partially_supported():
    evidence = [
        {
            "relationship_type": "supports",
            "source_domain": "techcrunch.com",
            "source_name": "TechCrunch",
            "relevance_score": 0.65,
            "source_quality": 0.80,
        },
        {
            "relationship_type": "contradicts",
            "source_domain": "nature.com",
            "source_name": "Nature",
            "relevance_score": 0.70,
            "source_quality": 0.92,
        },
    ]
    res = aggregate_claim_verdict("fact", evidence)
    assert res["verdict"] == "partially_supported"


def test_verdict_contradicting_sources_becomes_disputed():
    evidence = [
        {
            "relationship_type": "contradicts",
            "source_domain": "nature.com",
            "source_name": "Nature",
            "relevance_score": 0.80,
            "source_quality": 0.94,
        },
        {
            "relationship_type": "contradicts",
            "source_domain": "ieee.org",
            "source_name": "IEEE Spectrum",
            "relevance_score": 0.75,
            "source_quality": 0.92,
        },
    ]
    res = aggregate_claim_verdict("fact", evidence)
    assert res["verdict"] == "disputed"


def test_overall_assessment_non_binary_labels():
    label_supported, _ = aggregate_overall_assessment(
        [{"verdict": "supported", "confidence": 0.9}, {"verdict": "mostly_supported", "confidence": 0.8}]
    )
    assert label_supported == "Mostly supported"

    label_disputed, _ = aggregate_overall_assessment(
        [{"verdict": "disputed", "confidence": 0.85}, {"verdict": "supported", "confidence": 0.8}]
    )
    assert label_disputed == "Contains disputed claims"

    label_insuff, _ = aggregate_overall_assessment(
        [{"verdict": "insufficient_evidence", "confidence": 0.15}]
    )
    assert label_insuff == "Insufficient evidence"


def test_markdown_report_generation():
    article = SimpleNamespace(
        title="Sample Report Headline",
        source_name="Example News",
        source_domain="example.com",
        url="https://example.com/story",
        published_at="2026-11-20T10:00:00Z",
    )
    analysis = SimpleNamespace(
        article=article,
        completed_at="2026-11-20T12:00:00Z",
        created_at="2026-11-20T11:59:00Z",
        overall_assessment="Mixed evidence",
        overall_confidence=0.68,
        emotional_language_score=0.12,
        emotional_language_label="Mild emotional language",
        total_claims=1,
        supported_count=0,
        mostly_supported_count=0,
        partially_supported_count=1,
        disputed_count=0,
        unverified_count=0,
        opinion_count=0,
        prediction_count=0,
    )
    claims = [
        SimpleNamespace(
            id=10,
            claim_number=1,
            text="Solar capacity doubled in two years.",
            claim_type="statistic",
            importance="high",
            verdict="partially_supported",
            confidence=0.68,
            explanation="Mixed evidence across regions.",
        )
    ]
    sources = [
        SimpleNamespace(
            name="IEA",
            domain="iea.org",
            source_type="government",
            credibility_score=0.94,
            credibility_label="High Assistive Score",
            url="https://iea.org/solar",
        )
    ]
    evidence = [
        SimpleNamespace(
            claim_id=10,
            relationship_type="partially_supports",
            snippet="Solar PV installations grew sharply in utility markets.",
            source_name="IEA",
            source_url="https://iea.org/solar",
            source_domain="iea.org",
            relevance_score=0.72,
        )
    ]
    md = build_markdown_report(analysis, claims, sources, evidence)
    assert "# TruthLens Verification Report" in md
    assert "Solar capacity doubled in two years." in md
    assert "Emotional language does not prove that an article is false" in md
    assert "https://iea.org/solar" in md
