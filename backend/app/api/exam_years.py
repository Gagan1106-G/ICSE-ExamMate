
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.exam_year import ExamYear
from app.schemas.exam_year import ExamYearCreate, ExamYearResponse


router = APIRouter(
    prefix="/api/exam-years",
    tags=["Examination Years"]
)


@router.get("/", response_model=list[ExamYearResponse])
def get_exam_years(db: Session = Depends(get_db)):
    statement = (
        select(ExamYear)
        .order_by(ExamYear.year.desc())
    )
    return db.scalars(statement).all()


@router.post("/", response_model=ExamYearResponse, status_code=201)
def create_exam_year(
    payload: ExamYearCreate,
    db: Session = Depends(get_db)
):
    existing = db.scalar(
        select(ExamYear).where(
            ExamYear.year == payload.year
        )
    )

    if existing:
        raise HTTPException(
            status_code=409,
            detail="This examination year already exists"
        )

    exam_year = ExamYear(
        year=payload.year,
        name=payload.name,
        is_active=True
    )

    db.add(exam_year)
    db.commit()
    db.refresh(exam_year)

    return exam_year
