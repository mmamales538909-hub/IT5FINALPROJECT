"""Data processing logic for generating study session summary reports."""

from collections import defaultdict
from datetime import date

from models import StudySession
from schemas import StudySummaryReport, SubjectBreakdown

HIGH_FOCUS_THRESHOLD = 4


def _compute_metrics(sessions: list[StudySession]) -> dict[str, int | float]:
    """Compute core aggregate statistics for a non-empty list of study sessions."""
    count = len(sessions)
    total_minutes = sum(session.duration_minutes for session in sessions)
    total_focus = sum(session.focus_rating for session in sessions)
    longest = max(session.duration_minutes for session in sessions)
    shortest = min(session.duration_minutes for session in sessions)
    high_focus = sum(
        1 for session in sessions if session.focus_rating >= HIGH_FOCUS_THRESHOLD
    )

    return {
        "count": count,
        "total_minutes": total_minutes,
        "average_duration_minutes": round(total_minutes / count, 2),
        "average_focus_rating": round(total_focus / count, 2),
        "longest_session_minutes": longest,
        "shortest_session_minutes": shortest,
        "high_focus_count": high_focus,
    }


def build_study_summary(
    sessions: list[StudySession],
    subject_filter: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
) -> StudySummaryReport:
    """Process saved study session records into an overall and per-subject JSON report."""
    if not sessions:
        return StudySummaryReport(
            subject_filter=subject_filter,
            start_date=start_date,
            end_date=end_date,
            total_sessions=0,
            total_minutes=0,
            total_hours=0.0,
            average_duration_minutes=0.0,
            average_focus_rating=0.0,
            longest_session_minutes=0,
            shortest_session_minutes=0,
            high_focus_count=0,
            by_subject=[],
        )

    overall = _compute_metrics(sessions)

    grouped: dict[str, list[StudySession]] = defaultdict(list)
    for session in sessions:
        grouped[session.subject].append(session)

    by_subject: list[SubjectBreakdown] = []
    for subject_name in sorted(grouped.keys(), key=str.lower):
        stats = _compute_metrics(grouped[subject_name])
        by_subject.append(
            SubjectBreakdown(
                subject=subject_name,
                session_count=int(stats["count"]),
                total_minutes=int(stats["total_minutes"]),
                average_duration_minutes=float(stats["average_duration_minutes"]),
                average_focus_rating=float(stats["average_focus_rating"]),
                longest_session_minutes=int(stats["longest_session_minutes"]),
                high_focus_count=int(stats["high_focus_count"]),
            )
        )

    total_minutes = int(overall["total_minutes"])
    return StudySummaryReport(
        subject_filter=subject_filter,
        start_date=start_date,
        end_date=end_date,
        total_sessions=int(overall["count"]),
        total_minutes=total_minutes,
        total_hours=round(total_minutes / 60, 2),
        average_duration_minutes=float(overall["average_duration_minutes"]),
        average_focus_rating=float(overall["average_focus_rating"]),
        longest_session_minutes=int(overall["longest_session_minutes"]),
        shortest_session_minutes=int(overall["shortest_session_minutes"]),
        high_focus_count=int(overall["high_focus_count"]),
        by_subject=by_subject,
    )
