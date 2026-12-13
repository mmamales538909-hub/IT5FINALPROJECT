"""Load sample records from sample_data.json into SQLite for quick testing."""

import json
from datetime import date
from pathlib import Path

from database import SessionLocal, init_db
from models import StudySession


def seed() -> None:
    """Initialize the database and insert sample records if the table is empty."""
    init_db()
    sample_path = Path(__file__).parent / "sample_data.json"
    records = json.loads(sample_path.read_text(encoding="utf-8"))

    with SessionLocal() as db:
        existing_count = db.query(StudySession).count()
        if existing_count > 0:
            print(
                f"Database already contains {existing_count} record(s). "
                "Skipping seed to avoid duplicates."
            )
            return

        for item in records:
            db.add(
                StudySession(
                    subject=item["subject"],
                    topic=item["topic"],
                    duration_minutes=item["duration_minutes"],
                    focus_rating=item["focus_rating"],
                    study_date=date.fromisoformat(item["study_date"]),
                )
            )
        db.commit()
        print(f"Inserted {len(records)} sample study session records.")


if __name__ == "__main__":
    seed()
