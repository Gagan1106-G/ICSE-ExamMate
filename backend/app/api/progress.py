from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.database.connection import get_db
from app.api.auth import get_current_student
from app.models.student import Student
from app.models.topic import Topic
from app.models.student_progress import StudentProgress
from app.schemas.progress import (
    ProgressUpdate,
    ProgressResponse
)
router = APIRouter(
    prefix="/api/progress",
    tags=["Student Learning Progress"]
)
@router.get(
    "/",
    response_model=list[ProgressResponse]
)
def get_my_progress(
    db: Session = Depends(get_db),
    current_student: Student = Depends(get_current_student)
):
    progress_records = db.scalars(
        select(StudentProgress)
        .where(StudentProgress.student_id == current_student.id)
        .order_by(StudentProgress.updated_at.desc())
    ).all()
    return [
        {
            "topic_id": record.topic_id,
            "status": record.status,
            "completion_percentage": record.completion_percentage,
            "updated_at": record.updated_at
        }
        for record in progress_records
    ]
@router.get(
    "/{topic_id}",
    response_model=ProgressResponse
)
def get_topic_progress(
    topic_id: int,
    db: Session = Depends(get_db),
    current_student: Student = Depends(get_current_student)
):
    topic = db.get(Topic, topic_id)
    if not topic:
        raise HTTPException(
            status_code=404,
            detail="Topic not found."
        )
    record = db.scalar(
        select(StudentProgress).where(
            StudentProgress.student_id == current_student.id,
            StudentProgress.topic_id == topic_id
        )
    )
    if not record:
        return {
            "topic_id": topic_id,
            "status": "not_started",
            "completion_percentage": 0,
            "updated_at": None
        }
    return {
        "topic_id": record.topic_id,
        "status": record.status,
        "completion_percentage": record.completion_percentage,
        "updated_at": record.updated_at
    }
@router.put(
    "/{topic_id}",
    response_model=ProgressResponse
)
def update_topic_progress(
    topic_id: int,
    progress_data: ProgressUpdate,
    db: Session = Depends(get_db),
    current_student: Student = Depends(get_current_student)
):
    topic = db.get(Topic, topic_id)
    if not topic:
        raise HTTPException(
            status_code=404,
            detail="Topic not found."
        )
    record = db.scalar(
        select(StudentProgress).where(
            StudentProgress.student_id == current_student.id,
            StudentProgress.topic_id == topic_id
        )
    )
    if record is None:
        record = StudentProgress(
            student_id=current_student.id,
            topic_id=topic_id,
            status=progress_data.status,
            completion_percentage=progress_data.completion_percentage
        )
        db.add(record)
    else:
        record.status = progress_data.status
        record.completion_percentage = progress_data.completion_percentage
        record.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(record)
    return {
        "topic_id": record.topic_id,
        "status": record.status,
        "completion_percentage": record.completion_percentage,
        "updated_at": record.updated_at
    }
