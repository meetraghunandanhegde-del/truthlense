from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.analysis import Analysis
from app.models.article import Article
from app.schemas.analysis import AnalysisListItem

router = APIRouter()


@router.get("", response_model=List[AnalysisListItem])
def get_history(db: Session = Depends(get_db)):
    analyses = (
        db.query(Analysis)
        .order_by(Analysis.created_at.desc())
        .limit(50)
        .all()
    )
    return analyses


@router.delete("")
def clear_history(db: Session = Depends(get_db)):
    """Clear all local analysis history and associated articles from SQLite."""
    deleted_analyses = db.query(Analysis).count()
    db.query(Analysis).delete()
    db.query(Article).delete()
    db.commit()
    return {
        "cleared": True,
        "deleted_count": deleted_analyses,
        "message": f"Cleared {deleted_analyses} analysis record(s) from local history.",
    }
