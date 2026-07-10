"""
SQLAlchemy database setup for the Fake News Detector.

Tables:
  - articles: submitted articles with predictions
  - feedback: user corrections for future retraining
"""

from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, Float, Boolean, DateTime, Text
from sqlalchemy.orm import DeclarativeBase, sessionmaker, Session
from .config import settings


engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False},  # Required for SQLite
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Base class for all ORM models."""
    pass


class Article(Base):
    """Stores each submitted article along with the model's prediction."""

    __tablename__ = "articles"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(500), nullable=True)
    text = Column(Text, nullable=False)
    predicted_label = Column(String(10), nullable=False)   # "FAKE" or "REAL"
    confidence = Column(Float, nullable=False)
    top_features = Column(Text, nullable=True)             # JSON-serialized list
    word_count = Column(Integer, nullable=False)
    language_detected = Column(String(10), nullable=True)
    warning = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class Feedback(Base):
    """Stores user-submitted corrections for future retraining."""

    __tablename__ = "feedback"

    id = Column(Integer, primary_key=True, index=True)
    article_id = Column(Integer, nullable=False, index=True)
    user_label = Column(String(10), nullable=False)  # "FAKE" or "REAL" (user's opinion)
    is_correct = Column(Boolean, nullable=False)     # True = model was right
    comment = Column(String(1000), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


def init_db() -> None:
    """Create all database tables if they do not exist."""
    Base.metadata.create_all(bind=engine)


def get_db():
    """FastAPI dependency that yields a database session and ensures it is closed."""
    db: Session = SessionLocal()
    try:
        yield db
    finally:
        db.close()
