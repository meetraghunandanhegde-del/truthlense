from __future__ import annotations

from typing import Optional, List

from sqlalchemy import Integer, String, Text, Float, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship as orm_relationship

from app.database import Base


class Claim(Base):
    __tablename__ = "claims"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    analysis_id: Mapped[int] = mapped_column(Integer, ForeignKey("analyses.id", ondelete="CASCADE"))

    claim_number: Mapped[int] = mapped_column(Integer, default=1)
    text: Mapped[str] = mapped_column(Text)
    claim_type: Mapped[str] = mapped_column(String(30), default="fact")  # fact|statistic|prediction|opinion
    importance: Mapped[str] = mapped_column(String(10), default="medium")  # low|medium|high
    verdict: Mapped[str] = mapped_column(String(30), default="unverified")
    # supported|mostly_supported|partially_supported|disputed|unverified|opinion|prediction
    confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    explanation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationships
    analysis: Mapped["Analysis"] = orm_relationship("Analysis", back_populates="claims")  # noqa: F821
    evidence_items: Mapped[List["Evidence"]] = orm_relationship("Evidence", back_populates="claim", cascade="all, delete-orphan")  # noqa: F821
