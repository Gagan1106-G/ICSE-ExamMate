from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.subject import Subject
from app.schemas.subject import SubjectResponse

router = APIRouter(
    prefix="/api/subjects",
    tags=["Subjects"]
)


@router.get("/", response_model=list[SubjectResponse])
def get_subjects(db: Session = Depends(get_db)):
    statement = (
        select(Subject)
        .where(Subject.is_active == True)
        .order_by(Subject.display_order)
    )

    return db.scalars(statement).all()


@router.get("/{subject_id}", response_model=SubjectResponse)
def get_subject(subject_id: int, db: Session = Depends(get_db)):
    subject = db.get(Subject, subject_id)

    if not subject or not subject.is_active:
        raise HTTPException(
            status_code=404,
            detail="Subject not found"
        )

    return subject