"""Automated tests for Study Session & Focus Tracker CRUD, validation, and reports."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database import Base, get_db
from main import app


@pytest.fixture()
def client(tmp_path: Path):
    """Create an isolated SQLite database and TestClient for each test."""
    db_path = tmp_path / "test_study_sessions.db"
    engine = create_engine(
        f"sqlite:///{db_path}",
        connect_args={"check_same_thread": False},
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    engine.dispose()


def test_crud_lifecycle(client: TestClient) -> None:
    """Verify POST, GET list, GET by ID, PUT update, and DELETE."""
    create_resp = client.post(
        "/sessions",
        json={
            "subject": "IT5",
            "topic": "FastAPI CRUD",
            "duration_minutes": 60,
            "focus_rating": 4,
            "study_date": "2026-12-10",
        },
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    session_id = created["id"]
    assert created["subject"] == "IT5"

    list_resp = client.get("/sessions")
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 1

    get_resp = client.get(f"/sessions/{session_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["topic"] == "FastAPI CRUD"

    update_resp = client.put(
        f"/sessions/{session_id}",
        json={
            "subject": "IT5",
            "topic": "FastAPI CRUD & SQLite",
            "duration_minutes": 90,
            "focus_rating": 5,
            "study_date": "2026-12-10",
        },
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["duration_minutes"] == 90
    assert update_resp.json()["focus_rating"] == 5

    delete_resp = client.delete(f"/sessions/{session_id}")
    assert delete_resp.status_code == 204

    missing_after_delete = client.get(f"/sessions/{session_id}")
    assert missing_after_delete.status_code == 404


def test_validation_and_not_found_errors(client: TestClient) -> None:
    """Verify 422 validation errors and 404 responses for missing IDs."""
    bad_focus = client.post(
        "/sessions",
        json={
            "subject": "IT5",
            "topic": "Validation",
            "duration_minutes": 45,
            "focus_rating": 6,
            "study_date": "2026-12-10",
        },
    )
    assert bad_focus.status_code == 422

    bad_duration = client.post(
        "/sessions",
        json={
            "subject": "IT5",
            "topic": "Validation",
            "duration_minutes": 0,
            "focus_rating": 4,
            "study_date": "2026-12-10",
        },
    )
    assert bad_duration.status_code == 422

    blank_subject = client.post(
        "/sessions",
        json={
            "subject": "   ",
            "topic": "Validation",
            "duration_minutes": 30,
            "focus_rating": 4,
            "study_date": "2026-12-10",
        },
    )
    assert blank_subject.status_code == 422

    assert client.get("/sessions/9999").status_code == 404
    assert client.delete("/sessions/9999").status_code == 404


def test_report_updates_after_record_change(client: TestClient) -> None:
    """Verify report calculations and that updating a record updates the report."""
    payloads = [
        {
            "subject": "IT5",
            "topic": "Routes",
            "duration_minutes": 60,
            "focus_rating": 4,
            "study_date": "2026-12-10",
        },
        {
            "subject": "IT5",
            "topic": "Database",
            "duration_minutes": 90,
            "focus_rating": 5,
            "study_date": "2026-12-11",
        },
        {
            "subject": "IT5",
            "topic": "Validation",
            "duration_minutes": 45,
            "focus_rating": 3,
            "study_date": "2026-12-12",
        },
        {
            "subject": "Algorithms",
            "topic": "Sorting",
            "duration_minutes": 30,
            "focus_rating": 4,
            "study_date": "2026-12-12",
        },
    ]

    created_ids = []
    for item in payloads:
        resp = client.post("/sessions", json=item)
        assert resp.status_code == 201
        created_ids.append(resp.json()["id"])

    # Filtered report for IT5 before update
    report_before = client.get("/reports/study-summary?subject=IT5")
    assert report_before.status_code == 200
    data_before = report_before.json()
    assert data_before["total_sessions"] == 3
    assert data_before["total_minutes"] == 195
    assert data_before["average_duration_minutes"] == 65.0
    assert data_before["average_focus_rating"] == 4.0
    assert data_before["longest_session_minutes"] == 90
    assert data_before["shortest_session_minutes"] == 45
    assert data_before["high_focus_count"] == 2

    # Update the 3rd IT5 record (duration 45 -> 75, focus_rating 3 -> 5)
    third_id = created_ids[2]
    put_resp = client.put(
        f"/sessions/{third_id}",
        json={
            "subject": "IT5",
            "topic": "Validation",
            "duration_minutes": 75,
            "focus_rating": 5,
            "study_date": "2026-12-12",
        },
    )
    assert put_resp.status_code == 200

    # Rerun report for IT5 after update
    report_after = client.get("/reports/study-summary?subject=IT5")
    assert report_after.status_code == 200
    data_after = report_after.json()
    assert data_after["total_sessions"] == 3
    assert data_after["total_minutes"] == 225
    assert data_after["average_duration_minutes"] == 75.0
    assert data_after["average_focus_rating"] == 4.67
    assert data_after["high_focus_count"] == 3

    # Unfiltered overall report includes both IT5 and Algorithms
    overall = client.get("/reports/study-summary")
    assert overall.status_code == 200
    overall_data = overall.json()
    assert overall_data["total_sessions"] == 4
    assert len(overall_data["by_subject"]) == 2


def test_empty_report_and_invalid_date_range(client: TestClient) -> None:
    """Verify empty DB report returns zeros and invalid date range returns 422."""
    empty_resp = client.get("/reports/study-summary")
    assert empty_resp.status_code == 200
    assert empty_resp.json()["total_sessions"] == 0
    assert empty_resp.json()["by_subject"] == []

    bad_range = client.get(
        "/reports/study-summary?start_date=2026-12-15&end_date=2026-12-10"
    )
    assert bad_range.status_code == 422
