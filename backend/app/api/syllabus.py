from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.connection import get_db

from app.models.subject import Subject
from app.models.exam_year import ExamYear
from app.models.syllabus_version import SyllabusVersion
from app.models.chapter import Chapter
from app.models.topic import Topic
from app.models.subtopic import Subtopic

from app.schemas.syllabus import (
    SubjectSyllabusResponse,
    ChapterInSyllabusResponse,
    TopicInSyllabusResponse,
    SubtopicInSyllabusResponse
)


router = APIRouter(
    prefix="/api/subjects",
    tags=["Complete Syllabus"]
)


@router.get(
    "/{subject_id}/years/{exam_year}/syllabus",
    response_model=SubjectSyllabusResponse
)
def get_complete_subject_syllabus(
    subject_id: int,
    exam_year: int,
    db: Session = Depends(get_db)
):
    # 1. Verify subject
    subject = db.get(Subject, subject_id)

    if not subject or not subject.is_active:
        raise HTTPException(
            status_code=404,
            detail="Subject not found"
        )

    # 2. Verify examination year
    year_record = db.scalar(
        select(ExamYear).where(
            ExamYear.year == exam_year,
            ExamYear.is_active == True
        )
    )

    if not year_record:
        raise HTTPException(
            status_code=404,
            detail="Examination year not found"
        )

    # 3. Find the latest syllabus version
    syllabus = db.scalar(
        select(SyllabusVersion)
        .where(
            SyllabusVersion.subject_id == subject_id,
            SyllabusVersion.exam_year_id == year_record.id
        )
        .order_by(SyllabusVersion.version_number.desc())
        .limit(1)
    )

    if not syllabus:
        raise HTTPException(
            status_code=404,
            detail="Syllabus not found for this subject and examination year"
        )

    # 4. Fetch chapters
    chapters = db.scalars(
        select(Chapter)
        .where(
            Chapter.syllabus_version_id == syllabus.id
        )
        .order_by(Chapter.chapter_number)
    ).all()

    chapter_ids = [chapter.id for chapter in chapters]

    # 5. Fetch all topics belonging to these chapters
    topics = []

    if chapter_ids:
        topics = db.scalars(
            select(Topic)
            .where(
                Topic.chapter_id.in_(chapter_ids)
            )
            .order_by(
                Topic.chapter_id,
                Topic.topic_number
            )
        ).all()

    topic_ids = [topic.id for topic in topics]

    # 6. Fetch all subtopics belonging to these topics
    subtopics = []

    if topic_ids:
        subtopics = db.scalars(
            select(Subtopic)
            .where(
                Subtopic.topic_id.in_(topic_ids)
            )
            .order_by(
                Subtopic.topic_id,
                Subtopic.subtopic_number
            )
        ).all()

    # 7. Group subtopics by topic
    subtopics_by_topic = {}

    for subtopic in subtopics:
        subtopics_by_topic.setdefault(
            subtopic.topic_id, []
        ).append(
            SubtopicInSyllabusResponse.model_validate(subtopic)
        )

    # 8. Group topics by chapter
    topics_by_chapter = {}

    for topic in topics:
        topic_response = TopicInSyllabusResponse(
            id=topic.id,
            chapter_id=topic.chapter_id,
            topic_number=topic.topic_number,
            title=topic.title,
            description=topic.description,
            subtopics=subtopics_by_topic.get(topic.id, [])
        )

        topics_by_chapter.setdefault(
            topic.chapter_id, []
        ).append(topic_response)

    # 9. Build complete chapter hierarchy
    chapter_responses = []

    for chapter in chapters:
        chapter_responses.append(
            ChapterInSyllabusResponse(
                id=chapter.id,
                syllabus_version_id=chapter.syllabus_version_id,
                chapter_number=chapter.chapter_number,
                title=chapter.title,
                description=chapter.description,
                topics=topics_by_chapter.get(chapter.id, [])
            )
        )

    # 10. Return complete syllabus
    return SubjectSyllabusResponse(
        subject_id=subject.id,
        exam_year=year_record.year,
        syllabus_version_id=syllabus.id,
        version_number=syllabus.version_number,
        version_label=syllabus.version_label,
        status=syllabus.status,
        source_title=syllabus.source_title,
        source_url=syllabus.source_url,
        verified_at=syllabus.verified_at,
        chapters=chapter_responses
    )