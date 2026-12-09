
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.exam_year import ExamYear
from app.models.subject import Subject
from app.models.syllabus_version import SyllabusVersion
from app.schemas.syllabus_version import (
    SyllabusVersionCreate,
    SyllabusVersionResponse
)


router = APIRouter(
    prefix="/api/syllabus-versions",
    tags=["Syllabus Versions"]
)


@router.get("/", response_model=list[SyllabusVersionResponse])
def get_syllabus_versions(
    exam_year_id: int | None = None,
    subject_id: int | None = None,
    db: Session = Depends(get_db)
):
    statement = select(SyllabusVersion)

    if exam_year_id is not None:
        statement = statement.where(
            SyllabusVersion.exam_year_id == exam_year_id
        )

    if subject_id is not None:
        statement = statement.where(
            SyllabusVersion.subject_id == subject_id
        )

    statement = statement.order_by(
        SyllabusVersion.exam_year_id,
        SyllabusVersion.subject_id,
        SyllabusVersion.version_number
    )

    return db.scalars(statement).all()


@router.post(
    "/",
    response_model=SyllabusVersionResponse,
    status_code=201
)
def create_syllabus_version(
    payload: SyllabusVersionCreate,
    db: Session = Depends(get_db)
):
    subject = db.get(Subject, payload.subject_id)

    if not subject or not subject.is_active:
        raise HTTPException(
            status_code=404,
            detail="Subject not found"
        )

    exam_year = db.get(ExamYear, payload.exam_year_id)

    if not exam_year or not exam_year.is_active:
        raise HTTPException(
            status_code=404,
            detail="Examination year not found"
        )

    syllabus = SyllabusVersion(
        subject_id=payload.subject_id,
        exam_year_id=payload.exam_year_id,
        version_number=payload.version_number,
        version_label=payload.version_label,
        source_title=payload.source_title,
        source_url=payload.source_url,
        status="draft"
    )

    db.add(syllabus)

    try:
        db.commit()
        db.refresh(syllabus)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="This syllabus version already exists"
        )

    return syllabus
