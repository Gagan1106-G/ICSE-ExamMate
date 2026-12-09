
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.chapter import Chapter
from app.models.topic import Topic
from app.schemas.topic import TopicResponse

router = APIRouter(
    prefix="/api/chapters",
    tags=["Topics"]
)


@router.get(
    "/{chapter_id}/topics",
    response_model=list[TopicResponse]
)
def get_chapter_topics(
    chapter_id: int,
    db: Session = Depends(get_db)
):
    chapter = db.get(Chapter, chapter_id)

    if not chapter:
        raise HTTPException(
            status_code=404,
            detail="Chapter not found"
        )

    statement = (
        select(Topic)
        .where(Topic.chapter_id == chapter_id)
        .order_by(Topic.topic_number)
    )

    return db.scalars(statement).all()
