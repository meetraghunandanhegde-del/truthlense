from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class ArticleCreate(BaseModel):
    title: Optional[str] = None
    source_name: Optional[str] = None
    source_domain: Optional[str] = None
    url: Optional[str] = None
    content: str
    content_hash: Optional[str] = None
    author: Optional[str] = None
    published_at: Optional[datetime] = None


class ArticleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    source_name: str
    source_domain: str
    url: str
    content: str
    content_hash: Optional[str] = None
    author: Optional[str]
    published_at: Optional[datetime]
    retrieved_at: datetime
    input_method: str
