from __future__ import annotations

from typing import List, Literal, Optional
from pydantic import BaseModel, Field, field_validator


class ForwardCheckRequest(BaseModel):
    text: str = Field(..., description="Forwarded message text pasted by the user")

    @field_validator("text")
    @classmethod
    def _validate_non_empty(cls, value: str) -> str:
        cleaned = (value or "").strip()
        if not cleaned:
            raise ValueError("Please paste a forwarded message to check.")
        if len(cleaned) > 15_000:
            raise ValueError("Forwarded message exceeds maximum length (15,000 characters).")
        return cleaned


class FactCheckMatch(BaseModel):
    reviewed_claim: str
    claimant: Optional[str] = None
    publisher: str
    publisher_site: Optional[str] = None
    rating: str
    review_date: Optional[str] = None
    url: Optional[str] = None
    title: Optional[str] = None
    is_same_claim: bool
    match_label: Literal["Match", "Related, may not be the same claim"]
    mismatch_reason: Optional[str] = None


class ForwardClaimResult(BaseModel):
    claim_number: int
    claim_text: str
    claim_type: str = "fact"
    status: Literal["matched", "no_match", "api_error"]
    notice: Optional[str] = None
    matches: List[FactCheckMatch] = Field(default_factory=list)


class ForwardCheckResponse(BaseModel):
    checked_at: str
    api_configured: bool
    extracted_count: int
    error_message: Optional[str] = None
    claims: List[ForwardClaimResult]
    disclaimer: str
