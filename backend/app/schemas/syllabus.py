from datetime import datetime

from pydantic import BaseModel, ConfigDict


class SubtopicInSyllabusResponse(BaseModel):
    id: int
    topic_id: int
    subtopic_number: int
    title: str
    description: str | None = None

    model_config = ConfigDict(from_attributes=True)


class TopicInSyllabusResponse(BaseModel):
    id: int
    chapter_id: int
    topic_number: int
    title: str
    description: str | None = None
    subtopics: list[SubtopicInSyllabusResponse] = []

    model_config = ConfigDict(from_attributes=True)


class ChapterInSyllabusResponse(BaseModel):
    id: int
    syllabus_version_id: int
    chapter_number: int
    title: str
    description: str | None = None
    topics: list[TopicInSyllabusResponse] = []

    model_config = ConfigDict(from_attributes=True)


class SubjectSyllabusResponse(BaseModel):
    subject_id: int
    exam_year: int

    syllabus_version_id: int
    version_number: int
    version_label: str
    status: str

    source_title: str | None = None
    source_url: str | None = None
    verified_at: datetime | None = None

    chapters: list[ChapterInSyllabusResponse] = []