"""Idempotently add the Kannada subject shell without inventing syllabus topics.

Run from the backend directory after configuring the normal local DATABASE_URL.
This only inserts a subjects row if no KAN subject already exists. It does not
create a syllabus version, chapters, topics, mappings, or question records.
"""
from __future__ import annotations

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import func, select  # noqa: E402

from app.database.connection import SessionLocal  # noqa: E402
from app.models.subject import Subject  # noqa: E402


def main() -> int:
    with SessionLocal() as db:
        existing_by_code = db.scalar(select(Subject).where(Subject.code == "KAN"))
        existing_by_name = db.scalar(select(Subject).where(func.lower(Subject.name) == "kannada"))

        if existing_by_code or existing_by_name:
            existing = existing_by_code or existing_by_name
            if existing.code != "KAN" or existing.name.casefold() != "kannada":
                print(
                    "A Kannada/code conflict already exists in subjects; no changes were made. "
                    f"Existing row: id={existing.id}, code={existing.code}, name={existing.name}"
                )
                return 2
            if not existing.is_active:
                print("Kannada exists but is inactive. No changes were made; review that row deliberately.")
                return 0
            print(f"Kannada subject already exists (id={existing.id}). No changes were made.")
            print("No Kannada chapter/topic syllabus was created; only existing uploaded-paper analysis is available.")
            return 0

        current_max = db.scalar(select(func.max(Subject.display_order))) or 0
        subject = Subject(
            code="KAN",
            name="Kannada",
            description=(
                "Second Language. This subject shell supports uploaded-paper recognition and question analysis; "
                "official 2027 Kannada chapter/topic content has not been seeded."
            ),
            display_order=int(current_max) + 1,
            is_active=True,
        )
        db.add(subject)
        db.commit()
        db.refresh(subject)
        print(f"Created Kannada subject (id={subject.id}, code=KAN).")
        print("Only the subject catalogue row was inserted. No syllabus topics, mappings, or questions were created.")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
