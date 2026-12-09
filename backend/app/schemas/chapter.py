
from pydantic import BaseModel, ConfigDict


class ChapterResponse(BaseModel):
    id: int
    syllabus_version_id: int
    chapter_number: int
    title: str
    description: str | None = None

    model_config = ConfigDict(from_attributes=True)
