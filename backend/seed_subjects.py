from sqlalchemy import select

from app.database.connection import SessionLocal
from app.models.subject import Subject

SUBJECTS = [
    ("MAT", "Mathematics"),
    ("PHY", "Physics"),
    ("CHE", "Chemistry"),
    ("BIO", "Biology"),
    ("ENG-L", "English Language"),
    ("ENG-LIT", "English Literature"),
    ("HIS", "History and Civics"),
    ("GEO", "Geography"),
    ("COMP", "Computer Applications"),
    ("KAN", "Kannada"),
]


def seed_subjects():
    db = SessionLocal()

    try:
        for order, (code, name) in enumerate(SUBJECTS, start=1):
            existing = db.scalar(
                select(Subject).where(Subject.code == code)
            )

            if existing:
                print(f"Already exists: {name}")
                continue

            db.add(
                Subject(
                    code=code,
                    name=name,
                    display_order=order,
                    is_active=True,
                )
            )
            print(f"Added: {name}")

        db.commit()
        print("\nSubject seeding completed successfully.")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_subjects()