
from pydantic import BaseModel, ConfigDict


class TopicResponse(BaseModel):
    id: int
    chapter_id: int
    topic_number: int
    title: str
    description: str | None = None

    model_config = ConfigDict(from_attributes=True)
