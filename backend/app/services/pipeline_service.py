from __future__ import annotations

import asyncio
import json
import logging
import re
from datetime import datetime, timezone
from typing import Any, Callable, Optional

from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models.analysis import Analysis
from app.models.article import Article
from app.models.claim import Claim
from app.models.evidence import Evidence
from app.models.source import Source
from app.services.evidence_service import (
    build_claim_search_query,
    match_evidence_for_claim,
    normalize_source_text,
)
from app.services.language_analysis_service import analyze_language_signals
from app.services.source_quality_service import evaluate_source_quality, extract_domain
from app.services.verdict_service import aggregate_claim_verdict, aggregate_overall_assessment

logger = logging.getLogger(__name__)

PIPELINE_STEPS = [
    (1, "Reading article and extracting structure..."),
    (2, "Identifying checkable factual statements..."),
    (3, "Searching for related news coverage..."),
    (4, "Comparing statements against evidence..."),
    (5, "Evaluating publisher authority and source quality..."),
    (6, "Scanning for emotional manipulation and sensationalism..."),
    (7, "Preparing claim-by-claim verification report..."),
]

TOTAL_STEPS = len(PIPELINE_STEPS)

# Configurable hooks — override in tests to skip I/O delays
session_factory: Optional[Callable[[], Session]] = None
step_delay: float = 0.8

_EMOTIONAL_WORDS = [
    "shocking", "horrifying", "unbelievable", "outrageous", "explosive",
    "devastating", "catastrophic", "miracle", "revolutionary", "unprecedented",
    "bombshell", "stunning", "alarming", "terrifying", "destroy", "crush",
    "obliterate", "slaughter", "exposed", "scandal", "conspiracy", "propaganda",
    "lies", "hoax", "fake", "censored", "banned", "silenced", "wake up",
    "they don't want you to know", "mainstream media", "agenda", "regime",
    "corrupt", "criminal", "betrayal", "traitor", "enemy",
]


def get_session() -> Session:
    if session_factory is not None:
        return session_factory()
    return SessionLocal()


def _emotional_score(text: str) -> float:
    """Return 0-1 emotional language score based on keyword density."""
    lower = text.lower()
    words = re.findall(r"\b\w+\b", lower)
    if not words:
        return 0.0
    hits = sum(1 for w in _EMOTIONAL_WORDS if w in lower)
    raw = hits / max(len(words) / 500, 1)
    return round(min(raw, 1.0), 3)


def _update_step(db: Session, analysis_id: int, step: int, message: str) -> None:
    analysis = db.query(Analysis).filter(Analysis.id == analysis_id).first()
    if analysis:
        analysis.status = "running"
        analysis.progress_step = step
        analysis.progress_message = message
        db.commit()


async def run_analysis_pipeline(analysis_id: int) -> None:
    """
    Background worker executing the 7-step TruthLens verification pipeline.

    Uses Ollama for claim extraction & evidence-grounded explanations, NewsAPI
    (or Demo Mode coverage) for related articles, transparent heuristics for
    source quality, and deterministic Python rules for verdicts & confidence.
    """
    from app.services.news_service import search_news
    from app.services.ollama_client import (
        extract_claims_from_article,
        generate_evidence_explanation,
    )

    # ── Step 1: Reading article ──────────────────────────────────────────
    if step_delay > 0:
        await asyncio.sleep(step_delay)

    db = get_session()
    try:
        article: Optional[Article] = (
            db.query(Article)
            .join(Analysis, Analysis.article_id == Article.id)
            .filter(Analysis.id == analysis_id)
            .first()
        )

        if not article:
            logger.error("Pipeline: article for analysis %d not found", analysis_id)
            return

        article_title = article.title or ""
        article_content = article.content or ""
        article_url = article.url or ""
        article_input_method = (article.input_method or "text").lower()

        _update_step(db, analysis_id, 1, PIPELINE_STEPS[0][1])
    finally:
        db.close()

    try:
        # ── Step 2: Extracting claims via Ollama ─────────────────────────
        if step_delay > 0:
            await asyncio.sleep(step_delay)

        db = get_session()
        try:
            _update_step(db, analysis_id, 2, PIPELINE_STEPS[1][1])
        finally:
            db.close()

        claims_data = await extract_claims_from_article(article_content)

        db = get_session()
        try:
            existing = db.query(Claim).filter(Claim.analysis_id == analysis_id).count()
            if existing == 0:
                for cd in claims_data:
                    claim = Claim(
                        analysis_id=analysis_id,
                        claim_number=cd["claim_number"],
                        text=cd["text"],
                        claim_type=cd.get("claim_type", "fact"),
                        importance=cd.get("importance", "medium"),
                        verdict="unverified",
                        confidence=0.25,
                        explanation=cd.get("explanation"),
                    )
                    db.add(claim)
                db.commit()
        finally:
            db.close()

        # ── Step 3: Finding related news coverage ────────────────────────
        if step_delay > 0:
            await asyncio.sleep(step_delay)

        db = get_session()
        try:
            _update_step(db, analysis_id, 3, PIPELINE_STEPS[2][1])
        finally:
            db.close()

        # Build queries from article title + top high/medium checkable claims
        queries: list[str] = []
        title_query = " ".join(w for w in re.findall(r"[A-Za-z0-9]+", article_title) if len(w) > 3)[:100]
        if title_query:
            queries.append(title_query)

        for cd in claims_data:
            if cd.get("claim_type") in ("fact", "statistic") and "ollama" not in cd.get("text", "").lower():
                q = build_claim_search_query(cd["text"], cd.get("search_query"))
                if q and q not in queries:
                    queries.append(q)
            if len(queries) >= 3:
                break

        if not queries:
            queries = ["news"]

        allow_demo_evidence = article_input_method == "sample"
        raw_articles_by_url: dict[str, dict[str, Any]] = {}
        for q in queries:
            news_result = await search_news(
                q,
                page=1,
                page_size=5,
                allow_demo_fallback=allow_demo_evidence,
            )
            is_demo_batch = bool(news_result.get("demo", False))
            if is_demo_batch and not allow_demo_evidence:
                continue
            for na in news_result.get("articles", []):
                url = str(na.get("url") or "").strip()
                if not url or (article_url and url == article_url):
                    continue
                if url not in raw_articles_by_url:
                    raw_articles_by_url[url] = {**na, "_is_demo": is_demo_batch}

        retrieved_sources_payload: list[dict[str, Any]] = []
        db = get_session()
        try:
            existing_sources = db.query(Source).filter(Source.analysis_id == analysis_id).count()
            for url, na in list(raw_articles_by_url.items())[:12]:
                parsed_domain = extract_domain(url)
                source_name = (na.get("source") or {}).get("name") or parsed_domain or "News Source"
                qual = evaluate_source_quality(
                    url=url,
                    domain=parsed_domain,
                    author=na.get("author"),
                    published_at=na.get("publishedAt"),
                    is_demo=bool(na.get("_is_demo", False)),
                )

                if existing_sources == 0:
                    src = Source(
                        analysis_id=analysis_id,
                        name=str(source_name)[:300],
                        domain=parsed_domain[:200],
                        url=url,
                        credibility_score=qual["quality_score"],
                        credibility_label=qual["quality_label"],
                        source_type=qual["source_type"],
                    )
                    db.add(src)

                retrieved_sources_payload.append(
                    {
                        "title": normalize_source_text(na.get("title") or ""),
                        "description": normalize_source_text(na.get("description") or ""),
                        "content": normalize_source_text(na.get("content") or ""),
                        "url": url,
                        "source_name": str(source_name),
                        "domain": parsed_domain,
                        "quality_score": qual["quality_score"],
                        "source_type": qual["source_type"],
                    }
                )
            db.commit()
        finally:
            db.close()

        # ── Step 4: Comparing evidence ───────────────────────────────────
        if step_delay > 0:
            await asyncio.sleep(step_delay)

        claim_evidence_map: dict[int, list[dict[str, Any]]] = {}
        db = get_session()
        try:
            _update_step(db, analysis_id, 4, PIPELINE_STEPS[3][1])
            claims = db.query(Claim).filter(Claim.analysis_id == analysis_id).all()

            for claim in claims:
                existing_ev = db.query(Evidence).filter(Evidence.claim_id == claim.id).count()
                if existing_ev > 0:
                    continue

                # Never match external evidence to an internal "Ollama unavailable" notice claim
                if "ollama" in claim.text.lower() and "unavailable" in claim.text.lower():
                    claim_evidence_map[claim.id] = []
                    continue

                matched = match_evidence_for_claim(claim.text, retrieved_sources_payload)
                claim_evidence_map[claim.id] = matched

                for ev_dict in matched:
                    ev = Evidence(
                        claim_id=claim.id,
                        relationship_type=ev_dict["relationship_type"],
                        snippet=ev_dict["snippet"],
                        source_name=ev_dict["source_name"][:300],
                        source_url=ev_dict["source_url"],
                        source_domain=ev_dict["source_domain"][:200],
                        relevance_score=ev_dict["relevance_score"],
                    )
                    db.add(ev)
            db.commit()
        finally:
            db.close()

        # ── Step 5: Evaluating source quality & deterministic verdicts ───
        if step_delay > 0:
            await asyncio.sleep(step_delay)

        db = get_session()
        try:
            _update_step(db, analysis_id, 5, PIPELINE_STEPS[4][1])
            claims = db.query(Claim).filter(Claim.analysis_id == analysis_id).all()

            for claim in claims:
                if "ollama" in claim.text.lower() and "unavailable" in claim.text.lower():
                    claim.verdict = "unverified"
                    claim.confidence = 0.0
                    continue

                ev_list = claim_evidence_map.get(claim.id, [])
                agg = aggregate_claim_verdict(claim.claim_type, ev_list)
                claim.verdict = agg["verdict"]
                claim.confidence = agg["confidence"]

                explanation = await generate_evidence_explanation(
                    claim_text=claim.text,
                    claim_type=claim.claim_type,
                    verdict=agg["verdict"],
                    confidence=agg["confidence"],
                    evidence_items=ev_list,
                    fallback_explanation=agg["explanation"],
                )
                claim.explanation = explanation

            db.commit()
        finally:
            db.close()

        # ── Step 6: Analyzing language signals ───────────────────────────
        if step_delay > 0:
            await asyncio.sleep(step_delay)

        lang_result = await analyze_language_signals(
            title=article_title,
            content=article_content,
            use_ollama=True,
        )

        db = get_session()
        try:
            _update_step(db, analysis_id, 6, PIPELINE_STEPS[5][1])
            analysis = db.query(Analysis).filter(Analysis.id == analysis_id).first()
            if analysis:
                analysis.emotional_language_score = lang_result.get("emotional_score", 0.0)
                analysis.emotional_language_label = lang_result.get(
                    "emotional_label", "Objective and measured tone"
                )
                analysis.language_signals_json = json.dumps(lang_result.get("signals", []))
                db.commit()
        finally:
            db.close()

        # ── Step 7: Preparing report ─────────────────────────────────────
        if step_delay > 0:
            await asyncio.sleep(step_delay * 0.5)

        db = get_session()
        try:
            _update_step(db, analysis_id, 7, PIPELINE_STEPS[6][1])
            analysis = db.query(Analysis).filter(Analysis.id == analysis_id).first()
            if not analysis:
                return

            claims = db.query(Claim).filter(Claim.analysis_id == analysis_id).all()

            supported_cnt = sum(1 for c in claims if c.verdict == "supported")
            mostly_cnt = sum(1 for c in claims if c.verdict == "mostly_supported")
            partial_cnt = sum(1 for c in claims if c.verdict == "partially_supported")
            disputed_cnt = sum(1 for c in claims if c.verdict == "disputed")
            unverified_cnt = sum(1 for c in claims if c.verdict in ("unverified", "insufficient_evidence"))
            opinion_cnt = sum(1 for c in claims if c.verdict == "opinion")
            prediction_cnt = sum(1 for c in claims if c.verdict == "prediction")

            analysis.total_claims = len(claims)
            analysis.supported_count = supported_cnt
            analysis.mostly_supported_count = mostly_cnt
            analysis.partially_supported_count = partial_cnt
            analysis.disputed_count = disputed_cnt
            analysis.unverified_count = unverified_cnt
            analysis.opinion_count = opinion_cnt
            analysis.prediction_count = prediction_cnt

            overall_label, overall_conf = aggregate_overall_assessment(
                [{"verdict": c.verdict, "confidence": c.confidence} for c in claims]
            )

            analysis.overall_assessment = overall_label
            analysis.overall_confidence = overall_conf
            analysis.status = "completed"
            analysis.progress_step = 7
            analysis.progress_message = "Analysis complete"
            analysis.completed_at = datetime.now(timezone.utc)
            db.commit()

        finally:
            db.close()

    except Exception as exc:
        logger.exception("Pipeline failed for analysis %d: %s", analysis_id, exc)
        db = get_session()
        try:
            analysis = db.query(Analysis).filter(Analysis.id == analysis_id).first()
            if analysis:
                analysis.status = "failed"
                analysis.error_message = f"Pipeline execution error: {str(exc)}"
                db.commit()
        finally:
            db.close()
