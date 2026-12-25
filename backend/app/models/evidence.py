from __future__ import annotations

from typing import Optional

from sqlalchemy import Integer, String, Text, Float, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship as orm_relationship

from app.database import Base


class Evidence(Base):
    __tablename__ = "evidence"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    claim_id: Mapped[int] = mapped_column(Integer, ForeignKey("claims.id", ondelete="CASCADE"))

    # Note: column is named "relationship_type" to avoid collision with SQLAlchemy's relationship()
    relationship_type: Mapped[str] = mapped_column(String(20), default="neutral")
    # supports|contradicts|neutral|partially_supports

    snippet: Mapped[str] = mapped_column(Text)
    source_name: Mapped[str] = mapped_column(String(300))
    source_url: Mapped[str] = mapped_column(Text, default="")
    source_domain: Mapped[str] = mapped_column(String(200), default="")
    relevance_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # Relationships
    claim: Mapped["Claim"] = orm_relationship("Claim", back_populates="evidence_items")  # noqa: F821
