from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

from app.config import settings

engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False},
    echo=settings.debug,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def init_db() -> None:
    """Create all tables and ensure additive MVP columns exist on SQLite."""
    from sqlalchemy import text
    from app.models import article, analysis, claim, source, evidence  # noqa: F401
    Base.metadata.create_all(bind=engine)

    # Lightweight additive migration for existing local SQLite databases
    try:
        with engine.begin() as conn:
            cols = {
                row[1]
                for row in conn.execute(text('PRAGMA table_info("analyses")')).fetchall()
            }
            if cols and "language_signals_json" not in cols:
                conn.execute(text("ALTER TABLE analyses ADD COLUMN language_signals_json TEXT"))
    except Exception:
        pass


def get_db():
    """FastAPI dependency — yields a database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
