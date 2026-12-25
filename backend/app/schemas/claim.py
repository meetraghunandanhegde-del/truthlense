from __future__ import annotations

from typing import Optional, List
from pydantic import BaseModel, ConfigDict
from app.schemas.evidence import EvidenceResponse


class ClaimCreate(BaseModel):
    claim_number: int
    text: str
    claim_type: str = "fact"  # fact | statistic | prediction | opinion
    importance: str = "medium"  # low | medium | high
    verdict: str = "unverified"
    confidence: Optional[float] = None
    explanation: Optional[str] = None


class ClaimResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    analysis_id: int
    claim_number: int
    text: str
    claim_type: str
    importance: str
    verdict: str
    confidence: Optional[float]
    explanation: Optional[str]
    evidence_items: Optional[List[EvidenceResponse]] = []
