from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, ConfigDict


class EvidenceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    claim_id: int
    relationship_type: str
    snippet: str
    source_name: str
    source_url: str
    source_domain: str
    relevance_score: Optional[float]
