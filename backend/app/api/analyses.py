from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.analysis import Analysis
from app.models.claim import Claim
from app.models.source import Source
from app.models.evidence import Evidence
from app.schemas.analysis import AnalysisResponse, AnalysisStatusResponse, AnalysisListItem
from app.schemas.claim import ClaimResponse
from app.schemas.source import SourceResponse
from app.schemas.evidence import EvidenceResponse
from app.services.report_service import build_markdown_report
from app.api.articles import (
    analyze_from_url,
    analyze_from_text,
    analyze_from_sample,
    analyze_from_search,
    URLSubmission,
    TextSubmission,
    SampleSubmission,
    SearchArticleSubmission,
    AnalysisInitiationResponse,
)

router = APIRouter()


@router.post("/url", response_model=AnalysisInitiationResponse, status_code=201)
@router.post("/from-url", response_model=AnalysisInitiationResponse, status_code=201)
def analyze_url_alias(payload: URLSubmission, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    return analyze_from_url(payload, background_tasks, db)


@router.post("/text", response_model=AnalysisInitiationResponse, status_code=201)
@router.post("/from-text", response_model=AnalysisInitiationResponse, status_code=201)
def analyze_text_alias(payload: TextSubmission, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    return analyze_from_text(payload, background_tasks, db)


@router.post("/sample", response_model=AnalysisInitiationResponse, status_code=201)
@router.post("/from-sample", response_model=AnalysisInitiationResponse, status_code=201)
def analyze_sample_alias(payload: SampleSubmission, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    return analyze_from_sample(payload, background_tasks, db)


@router.post("/search-article", response_model=AnalysisInitiationResponse, status_code=201)
@router.post("/from-search", response_model=AnalysisInitiationResponse, status_code=201)
def analyze_search_alias(payload: SearchArticleSubmission, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    return analyze_from_search(payload, background_tasks, db)



def _get_or_404(db: Session, analysis_id: int) -> Analysis:
    obj = db.query(Analysis).filter(Analysis.id == analysis_id).first()
    if not obj:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    return obj


@router.get("", response_model=List[AnalysisListItem])
def list_analyses(db: Session = Depends(get_db)):
    return (
        db.query(Analysis)
        .order_by(Analysis.created_at.desc())
        .limit(50)
        .all()
    )


@router.get("/{analysis_id}", response_model=AnalysisResponse)
def get_analysis(analysis_id: int, db: Session = Depends(get_db)):
    return _get_or_404(db, analysis_id)


@router.get("/{analysis_id}/status", response_model=AnalysisStatusResponse)
def get_analysis_status(analysis_id: int, db: Session = Depends(get_db)):
    analysis = _get_or_404(db, analysis_id)
    step = min(max(analysis.progress_step, 0), 7)
    percent = 100 if analysis.status == "completed" else int((step / 7.0) * 100)
    return AnalysisStatusResponse(
        id=analysis.id,
        status=analysis.status,
        progress_step=analysis.progress_step,
        current_step=analysis.progress_step,
        total_steps=7,
        progress_percent=percent,
        progress_message=analysis.progress_message,
        current_step_name=analysis.progress_message,
        error_message=analysis.error_message,
    )


@router.get("/{analysis_id}/claims", response_model=List[ClaimResponse])
def get_analysis_claims(analysis_id: int, db: Session = Depends(get_db)):
    _get_or_404(db, analysis_id)
    return db.query(Claim).filter(Claim.analysis_id == analysis_id).all()


@router.get("/{analysis_id}/sources", response_model=List[SourceResponse])
def get_analysis_sources(analysis_id: int, db: Session = Depends(get_db)):
    _get_or_404(db, analysis_id)
    return db.query(Source).filter(Source.analysis_id == analysis_id).all()


@router.get("/{analysis_id}/evidence", response_model=List[EvidenceResponse])
def get_analysis_evidence(analysis_id: int, db: Session = Depends(get_db)):
    _get_or_404(db, analysis_id)
    claim_ids = [
        c.id for c in db.query(Claim.id).filter(Claim.analysis_id == analysis_id).all()
    ]
    return db.query(Evidence).filter(Evidence.claim_id.in_(claim_ids)).all()


@router.get("/{analysis_id}/report")
def get_analysis_report(analysis_id: int, db: Session = Depends(get_db)):
    analysis = _get_or_404(db, analysis_id)
    claims = db.query(Claim).filter(Claim.analysis_id == analysis_id).all()
    sources = db.query(Source).filter(Source.analysis_id == analysis_id).all()
    claim_ids = [c.id for c in claims]
    evidence = db.query(Evidence).filter(Evidence.claim_id.in_(claim_ids)).all()
    return {
        "analysis": analysis,
        "claims": claims,
        "sources": sources,
        "evidence": evidence,
    }


@router.get("/{analysis_id}/report/markdown", response_class=PlainTextResponse)
def get_analysis_report_markdown(analysis_id: int, db: Session = Depends(get_db)):
    analysis = _get_or_404(db, analysis_id)
    claims = db.query(Claim).filter(Claim.analysis_id == analysis_id).all()
    sources = db.query(Source).filter(Source.analysis_id == analysis_id).all()
    claim_ids = [c.id for c in claims]
    evidence = db.query(Evidence).filter(Evidence.claim_id.in_(claim_ids)).all() if claim_ids else []
    md = build_markdown_report(analysis, claims, sources, evidence)
    return PlainTextResponse(
        content=md,
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="truthlens-report-{analysis_id}.md"'},
    )


@router.delete("/{analysis_id}")
def delete_analysis(analysis_id: int, db: Session = Depends(get_db)):
    analysis = _get_or_404(db, analysis_id)
    db.delete(analysis)
    db.commit()
    return {"deleted": True, "id": analysis_id}
