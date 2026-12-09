
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.subject import Subject
from app.models.chapter import Chapter
from app.models.exam_year import ExamYear
from app.models.syllabus_version import SyllabusVersion
from app.schemas.chapter import ChapterResponse


router = APIRouter(
    prefix="/api/subjects",
    tags=["Chapters"]
)


@router.get(
    "/{subject_id}/years/{exam_year}/chapters",
    response_model=list[ChapterResponse]
)
def get_subject_chapters(
    subject_id: int,
    exam_year: int,
    db: Session = Depends(get_db)
):
    # Verify subject
    subject = db.get(Subject, subject_id)

    if not subject or not subject.is_active:
        raise HTTPException(
            status_code=404,
            detail="Subject not found"
        )

    # Verify examination year
    year_record = db.scalar(
        select(ExamYear).where(
            ExamYear.year == exam_year
        )
    )

    if not year_record:
        raise HTTPException(
            status_code=404,
            detail="Examination year not found"
        )

    # Find chapters belonging to this subject and year
    statement = (
        select(Chapter)
        .join(
            SyllabusVersion,
            Chapter.syllabus_version_id == SyllabusVersion.id
        )
        .where(
            SyllabusVersion.subject_id == subject_id,
            SyllabusVersion.exam_year_id == year_record.id
        )
        .order_by(Chapter.chapter_number)
    )

    return db.scalars(statement).all()
