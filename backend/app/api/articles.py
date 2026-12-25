from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional, Dict, Any
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models.article import Article
from app.models.analysis import Analysis
from app.schemas.article import ArticleCreate, ArticleResponse
from app.utils.validators import is_valid_url, validate_article_text
from app.utils.hashing import compute_content_hash
from app.services.article_extractor import extract_from_url, ExtractionError
from app.services.pipeline_service import run_analysis_pipeline

router = APIRouter()


class URLSubmission(BaseModel):
    url: str


class TextSubmission(BaseModel):
    content: str
    title: Optional[str] = None
    source_name: Optional[str] = None
    url: Optional[str] = None
    author: Optional[str] = None


class SampleSubmission(BaseModel):
    sample_id: str  # "tech" | "ev" | "climate" | or numeric id


class SearchArticleSubmission(BaseModel):
    title: str
    content: str
    source_name: str
    url: str
    source_domain: Optional[str] = None
    author: Optional[str] = None
    published_at: Optional[str] = None


class AnalysisInitiationResponse(BaseModel):
    article_id: int
    analysis_id: int
    status: str
    message: str


@router.post("/url", response_model=AnalysisInitiationResponse, status_code=201)
@router.post("/from-url", response_model=AnalysisInitiationResponse, status_code=201)
def analyze_from_url(
    payload: URLSubmission,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """Extract article from URL, persist it, and launch verification pipeline."""
    url = payload.url.strip()
    if not is_valid_url(url):
        raise HTTPException(
            status_code=422,
            detail="Invalid URL format. Please provide a complete address starting with http:// or https://",
        )

    try:
        extracted = extract_from_url(url)
    except ExtractionError as err:
        raise HTTPException(status_code=422, detail=str(err))

    content = extracted["content"]
    content_hash = compute_content_hash(content)

    # Check for duplicate article by hash or exact URL
    existing_article = (
        db.query(Article)
        .filter((Article.content_hash == content_hash) | (Article.url == url))
        .first()
    )

    if existing_article:
        article = existing_article
    else:
        article = Article(
            title=extracted["title"],
            source_name=extracted["source_name"],
            source_domain=extracted["source_domain"],
            url=url,
            content=content,
            content_hash=content_hash,
            author=extracted["author"],
            published_at=extracted["published_at"],
            retrieved_at=datetime.now(timezone.utc),
            input_method="url",
        )
        db.add(article)
        db.commit()
        db.refresh(article)

    # Create new analysis job
    analysis = Analysis(
        article_id=article.id,
        status="pending",
        progress_step=1,
        progress_message="Reading and preprocessing article content...",
        created_at=datetime.now(timezone.utc),
    )
    db.add(analysis)
    db.commit()
    db.refresh(analysis)

    # Queue background verification pipeline
    background_tasks.add_task(run_analysis_pipeline, analysis.id)

    return AnalysisInitiationResponse(
        article_id=article.id,
        analysis_id=analysis.id,
        status="pending",
        message="Article extracted successfully. Verification pipeline initiated.",
    )


@router.post("/text", response_model=AnalysisInitiationResponse, status_code=201)
@router.post("/from-text", response_model=AnalysisInitiationResponse, status_code=201)
def analyze_from_text(
    payload: TextSubmission,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """Accept raw text, validate constraints, and launch verification pipeline."""
    valid, err_msg = validate_article_text(
        payload.content,
        max_chars=settings.MAX_ARTICLE_LENGTH,
    )
    if not valid:
        raise HTTPException(status_code=422, detail=err_msg)

    content = payload.content.strip()
    content_hash = compute_content_hash(content)

    # Resolve domain if URL provided
    source_domain = ""
    if payload.url and is_valid_url(payload.url):
        source_domain = urlparse(payload.url).netloc.lower()
        if source_domain.startswith("www."):
            source_domain = source_domain[4:]

    # Check for existing article with identical content
    existing_article = db.query(Article).filter(Article.content_hash == content_hash).first()
    if existing_article:
        article = existing_article
    else:
        # Generate default headline if none provided
        title = (payload.title or "").strip()
        if not title:
            first_sentence = content.split(".")[0].strip()
            title = first_sentence[:100] if len(first_sentence) > 10 else "Untitled Article"

        article = Article(
            title=title,
            source_name=payload.source_name or "Direct Input",
            source_domain=source_domain,
            url=payload.url or "",
            content=content,
            content_hash=content_hash,
            author=payload.author,
            retrieved_at=datetime.now(timezone.utc),
            input_method="text",
        )
        db.add(article)
        db.commit()
        db.refresh(article)

    analysis = Analysis(
        article_id=article.id,
        status="pending",
        progress_step=1,
        progress_message="Parsing submitted text...",
        created_at=datetime.now(timezone.utc),
    )
    db.add(analysis)
    db.commit()
    db.refresh(analysis)

    background_tasks.add_task(run_analysis_pipeline, analysis.id)

    return AnalysisInitiationResponse(
        article_id=article.id,
        analysis_id=analysis.id,
        status="pending",
        message="Article text accepted. Verification pipeline initiated.",
    )


@router.post("/sample", response_model=AnalysisInitiationResponse, status_code=200)
@router.post("/from-sample", response_model=AnalysisInitiationResponse, status_code=200)
def analyze_from_sample(
    payload: SampleSubmission,
    db: Session = Depends(get_db),
):
    """Link directly to one of the seeded sample verification reports."""
    sample_id = str(payload.sample_id).lower()

    def _find_sample():
        query = db.query(Analysis).join(Article)
        if "ev" in sample_id or "battery" in sample_id or sample_id == "2":
            found = query.filter(Article.title.ilike("%battery%")).first()
        elif "solar" in sample_id or "climate" in sample_id or sample_id == "3":
            found = query.filter(Article.title.ilike("%solar%")).first()
        else:
            found = query.filter(Article.title.ilike("%quantum%")).first()
        return found or db.query(Analysis).first()

    analysis = _find_sample()
    if not analysis:
        from app.services.demo_service import seed_demo_data

        seed_demo_data(db)
        analysis = _find_sample()

    if not analysis:
        raise HTTPException(
            status_code=404,
            detail="Sample analysis not found. Please ensure demo data is seeded.",
        )

    return AnalysisInitiationResponse(
        article_id=analysis.article_id,
        analysis_id=analysis.id,
        status="completed",
        message="Sample verification report loaded.",
    )


@router.post("/search-article", response_model=AnalysisInitiationResponse, status_code=201)
@router.post("/from-search", response_model=AnalysisInitiationResponse, status_code=201)
def analyze_from_search(
    payload: SearchArticleSubmission,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """Create article from selected NewsAPI search result and launch pipeline."""
    content = payload.content.strip()
    if len(content) < 30:
        content = f"{payload.title}. {payload.content}"

    content_hash = compute_content_hash(content)

    domain = payload.source_domain or ""
    if not domain and payload.url and is_valid_url(payload.url):
        domain = urlparse(payload.url).netloc.lower()
        if domain.startswith("www."):
            domain = domain[4:]

    existing_article = db.query(Article).filter(Article.content_hash == content_hash).first()
    if existing_article:
        article = existing_article
    else:
        parsed_pub_date = None
        if payload.published_at:
            try:
                parsed_pub_date = datetime.fromisoformat(str(payload.published_at).replace("Z", "+00:00"))
            except Exception:
                parsed_pub_date = None

        article = Article(
            title=payload.title,
            source_name=payload.source_name,
            source_domain=domain,
            url=payload.url,
            content=content,
            content_hash=content_hash,
            author=payload.author,
            published_at=parsed_pub_date,
            retrieved_at=datetime.now(timezone.utc),
            input_method="search",
        )
        db.add(article)
        db.commit()
        db.refresh(article)

    analysis = Analysis(
        article_id=article.id,
        status="pending",
        progress_step=1,
        progress_message="Importing search result into verification workspace...",
        created_at=datetime.now(timezone.utc),
    )
    db.add(analysis)
    db.commit()
    db.refresh(analysis)

    background_tasks.add_task(run_analysis_pipeline, analysis.id)

    return AnalysisInitiationResponse(
        article_id=article.id,
        analysis_id=analysis.id,
        status="pending",
        message="News article imported. Verification pipeline initiated.",
    )


@router.get("/{article_id}", response_model=ArticleResponse)
def get_article(article_id: int, db: Session = Depends(get_db)):
    article = db.query(Article).filter(Article.id == article_id).first()
    if not article:
        raise HTTPException(status_code=404, detail="Article not found.")
    return article
