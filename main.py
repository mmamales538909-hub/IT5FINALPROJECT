"""FastAPI application for the Study Session & Focus Tracker."""

from contextlib import asynccontextmanager
from datetime import date

from fastapi import Depends, FastAPI, HTTPException, Query, Response, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from database import get_db, init_db
from models import StudySession
from reports import build_study_summary
from schemas import (
    StudySessionCreate,
    StudySessionResponse,
    StudySessionUpdate,
    StudySummaryReport,
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Ensure the SQLite database tables exist when the server starts."""
    init_db()
    yield


app = FastAPI(
    title="Study Session & Focus Tracker API",
    description=(
        "FastAPI CRUD application with SQLite persistence and Python data "
        "processing for tracking study sessions and focus ratings."
    ),
    version="1.0.0",
    lifespan=lifespan,
)


def _get_session_or_404(session_id: int, db: Session) -> StudySession:
    """Fetch a StudySession by ID or raise HTTP 404 if it does not exist."""
    record = db.get(StudySession, session_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Study session with id {session_id} was not found.",
        )
    return record


@app.get("/", tags=["Health"])
def read_root() -> dict[str, str]:
    """Basic health check and API entry point."""
    return {
        "message": "Study Session & Focus Tracker API is running.",
        "docs": "/docs",
    }


@app.post(
    "/sessions",
    response_model=StudySessionResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Study Sessions"],
)
def create_session(
    payload: StudySessionCreate,
    db: Session = Depends(get_db),
) -> StudySession:
    """Create and persist a new study session record."""
    record = StudySession(**payload.model_dump())
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


@app.get(
    "/sessions",
    response_model=list[StudySessionResponse],
    tags=["Study Sessions"],
)
def list_sessions(
    subject: str | None = Query(default=None, description="Filter by subject name"),
    db: Session = Depends(get_db),
) -> list[StudySession]:
    """List all saved study sessions, optionally filtered by subject."""
    query = db.query(StudySession)
    if subject:
        query = query.filter(func.lower(StudySession.subject) == subject.strip().lower())
    return query.order_by(StudySession.study_date.desc(), StudySession.id.desc()).all()


@app.get(
    "/sessions/{session_id}",
    response_model=StudySessionResponse,
    tags=["Study Sessions"],
)
def get_session(
    session_id: int,
    db: Session = Depends(get_db),
) -> StudySession:
    """Retrieve a single study session record by ID."""
    return _get_session_or_404(session_id, db)


@app.put(
    "/sessions/{session_id}",
    response_model=StudySessionResponse,
    tags=["Study Sessions"],
)
def update_session(
    session_id: int,
    payload: StudySessionUpdate,
    db: Session = Depends(get_db),
) -> StudySession:
    """Update an existing study session record by ID."""
    record = _get_session_or_404(session_id, db)
    for field, value in payload.model_dump().items():
        setattr(record, field, value)
    db.commit()
    db.refresh(record)
    return record


@app.delete(
    "/sessions/{session_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["Study Sessions"],
)
def delete_session(
    session_id: int,
    db: Session = Depends(get_db),
) -> Response:
    """Delete a study session record by ID."""
    record = _get_session_or_404(session_id, db)
    db.delete(record)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.get(
    "/reports/study-summary",
    response_model=StudySummaryReport,
    tags=["Reports"],
)
def get_study_summary(
    subject: str | None = Query(default=None, description="Optional subject filter"),
    start_date: date | None = Query(default=None, description="Inclusive start date (YYYY-MM-DD)"),
    end_date: date | None = Query(default=None, description="Inclusive end date (YYYY-MM-DD)"),
    db: Session = Depends(get_db),
) -> StudySummaryReport:
    """Read saved records from SQLite and return calculated study statistics in JSON."""
    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="start_date cannot be later than end_date.",
        )

    query = db.query(StudySession)
    normalized_subject = subject.strip() if subject and subject.strip() else None
    if normalized_subject:
        query = query.filter(func.lower(StudySession.subject) == normalized_subject.lower())
    if start_date:
        query = query.filter(StudySession.study_date >= start_date)
    if end_date:
        query = query.filter(StudySession.study_date <= end_date)

    sessions = query.all()
    return build_study_summary(
        sessions=sessions,
        subject_filter=normalized_subject,
        start_date=start_date,
        end_date=end_date,
    )
