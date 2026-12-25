from __future__ import annotations

from datetime import datetime
from typing import Optional, List

from sqlalchemy import Integer, String, Text, Float, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship as orm_relationship

from app.database import Base


class Analysis(Base):
    __tablename__ = "analyses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    article_id: Mapped[int] = mapped_column(Integer, ForeignKey("articles.id", ondelete="CASCADE"))

    # Status
    status: Mapped[str] = mapped_column(String(20), default="pending")  # pending|running|completed|failed
    progress_step: Mapped[int] = mapped_column(Integer, default=0)
    progress_message: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    # Overall results
    overall_assessment: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    overall_confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    emotional_language_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    emotional_language_label: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    language_signals_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Counts
    total_claims: Mapped[int] = mapped_column(Integer, default=0)
    supported_count: Mapped[int] = mapped_column(Integer, default=0)
    mostly_supported_count: Mapped[int] = mapped_column(Integer, default=0)
    partially_supported_count: Mapped[int] = mapped_column(Integer, default=0)
    disputed_count: Mapped[int] = mapped_column(Integer, default=0)
    unverified_count: Mapped[int] = mapped_column(Integer, default=0)
    opinion_count: Mapped[int] = mapped_column(Integer, default=0)
    prediction_count: Mapped[int] = mapped_column(Integer, default=0)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    article: Mapped["Article"] = orm_relationship("Article", back_populates="analyses")  # noqa: F821
    claims: Mapped[List["Claim"]] = orm_relationship("Claim", back_populates="analysis", cascade="all, delete-orphan")  # noqa: F821
    sources: Mapped[List["Source"]] = orm_relationship("Source", back_populates="analysis", cascade="all, delete-orphan")  # noqa: F821

    @property
    def language_signals(self) -> list[dict]:
        """Parse persisted JSON array of structured language signals."""
        if not self.language_signals_json:
            return []
        try:
            import json
            parsed = json.loads(self.language_signals_json)
            return parsed if isinstance(parsed, list) else []
        except Exception:
            return []
