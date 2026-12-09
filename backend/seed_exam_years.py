
from sqlalchemy import select

from app.database.connection import SessionLocal
from app.models.exam_year import ExamYear


EXAM_YEARS = [
    {
        "year": 2027,
        "name": "ICSE Examination 2027",
    },
    {
        "year": 2028,
        "name": "ICSE Examination 2028",
    },
]


def seed_exam_years():
    db = SessionLocal()

    try:
        for item in EXAM_YEARS:
            existing = db.scalar(
                select(ExamYear).where(
                    ExamYear.year == item["year"]
                )
            )

            if existing:
                print(f"{item['year']} already exists. Skipping.")
                continue

            exam_year = ExamYear(
                year=item["year"],
                name=item["name"],
                is_active=True,
            )

            db.add(exam_year)
            print(f"Added {item['year']}.")

        db.commit()
        print("\nExamination-year seeding completed.")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_exam_years()
