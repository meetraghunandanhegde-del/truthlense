from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, ConfigDict


class SourceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    analysis_id: int
    name: str
    domain: str
    url: str
    credibility_score: Optional[float]
    credibility_label: Optional[str]
    source_type: str
