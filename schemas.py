"""Pydantic schemas for request validation and API responses."""

from datetime import date
from pydantic import BaseModel, ConfigDict, Field, field_validator


class StudySessionBase(BaseModel):
    """Shared validated fields for creating or updating a study session."""

    subject: str = Field(..., min_length=1, max_length=100, examples=["IT5"])
    topic: str = Field(..., min_length=1, max_length=200, examples=["FastAPI CRUD"])
    duration_minutes: int = Field(..., ge=1, le=720, examples=[60])
    focus_rating: int = Field(..., ge=1, le=5, examples=[4])
    study_date: date = Field(..., examples=["2026-12-14"])

    @field_validator("subject", "topic")
    @classmethod
    def strip_non_empty(cls, value: str) -> str:
        """Trim surrounding whitespace and reject blank strings."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field must not be blank or whitespace only.")
        return cleaned


class StudySessionCreate(StudySessionBase):
    """Payload schema for POST /sessions."""


class StudySessionUpdate(StudySessionBase):
    """Payload schema for PUT /sessions/{id}."""


class StudySessionResponse(StudySessionBase):
    """Response schema including the database-generated ID."""

    id: int

    model_config = ConfigDict(from_attributes=True)


class SubjectBreakdown(BaseModel):
    """Summary metrics for a single subject."""

    subject: str
    session_count: int
    total_minutes: int
    average_duration_minutes: float
    average_focus_rating: float
    longest_session_minutes: int
    high_focus_count: int


class StudySummaryReport(BaseModel):
    """JSON response schema for GET /reports/study-summary."""

    subject_filter: str | None
    start_date: date | None
    end_date: date | None
    total_sessions: int
    total_minutes: int
    total_hours: float
    average_duration_minutes: float
    average_focus_rating: float
    longest_session_minutes: int
    shortest_session_minutes: int
    high_focus_count: int
    by_subject: list[SubjectBreakdown]
