from __future__ import annotations

from typing import Optional

from sqlalchemy import Integer, String, Text, Float, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship as orm_relationship

from app.database import Base


class Source(Base):
    __tablename__ = "sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    analysis_id: Mapped[int] = mapped_column(Integer, ForeignKey("analyses.id", ondelete="CASCADE"))

    name: Mapped[str] = mapped_column(String(300))
    domain: Mapped[str] = mapped_column(String(200))
    url: Mapped[str] = mapped_column(Text, default="")
    credibility_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    credibility_label: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    source_type: Mapped[str] = mapped_column(String(30), default="news")  # news|academic|government|social|unknown

    # Relationships
    analysis: Mapped["Analysis"] = orm_relationship("Analysis", back_populates="sources")  # noqa: F821
