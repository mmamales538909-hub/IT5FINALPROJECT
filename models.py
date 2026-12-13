"""SQLAlchemy ORM models for study session records."""

from datetime import date
from sqlalchemy import Date, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


class StudySession(Base):
    """Represents a single logged study session."""

    __tablename__ = "study_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    subject: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    topic: Mapped[str] = mapped_column(String(200), nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    focus_rating: Mapped[int] = mapped_column(Integer, nullable=False)
    study_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
