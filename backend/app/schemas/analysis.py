from __future__ import annotations

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, ConfigDict
from app.schemas.article import ArticleResponse
from app.schemas.claim import ClaimResponse
from app.schemas.source import SourceResponse


class LanguageSignal(BaseModel):
    signal_name: str
    severity: str = "low"  # low | medium | high
    explanation: str
    example_phrase: Optional[str] = None


class AnalysisStatusResponse(BaseModel):
    id: int
    status: str
    progress_step: int
    current_step: int = 0
    total_steps: int = 7
    progress_percent: Optional[int] = None
    progress_message: Optional[str] = None
    current_step_name: Optional[str] = None
    error_message: Optional[str] = None


class AnalysisListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    article_id: int
    status: str
    overall_assessment: Optional[str] = None
    overall_confidence: Optional[float] = None
    total_claims: int = 0
    supported_count: int = 0
    mostly_supported_count: int = 0
    partially_supported_count: int = 0
    disputed_count: int = 0
    unverified_count: int = 0
    opinion_count: int = 0
    prediction_count: int = 0
    created_at: datetime
    completed_at: Optional[datetime] = None
    article: Optional[ArticleResponse] = None


class AnalysisResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    article_id: int
    status: str
    progress_step: int
    progress_message: Optional[str] = None
    error_message: Optional[str] = None
    overall_assessment: Optional[str] = None
    overall_confidence: Optional[float] = None
    emotional_language_score: Optional[float] = None
    emotional_language_label: Optional[str] = None
    language_signals: List[LanguageSignal] = []
    total_claims: int = 0
    supported_count: int = 0
    mostly_supported_count: int = 0
    partially_supported_count: int = 0
    disputed_count: int = 0
    unverified_count: int = 0
    opinion_count: int = 0
    prediction_count: int = 0
    created_at: datetime
    completed_at: Optional[datetime] = None
    article: Optional[ArticleResponse] = None
    claims: Optional[List[ClaimResponse]] = []
    sources: Optional[List[SourceResponse]] = []


class DeleteResponse(BaseModel):
    deleted: bool
    id: int
