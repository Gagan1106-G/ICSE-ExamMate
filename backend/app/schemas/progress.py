from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator
ProgressStatus = Literal["not_started", "in_progress", "completed"]
class ProgressUpdate(BaseModel):
    status: ProgressStatus
    completion_percentage: int = Field(ge=0, le=100)
    @model_validator(mode="after")
    def validate_completion(self):
        if self.status == "completed" and self.completion_percentage != 100:
            raise ValueError(
                "Completed topics must have 100% completion."
            )
        if self.completion_percentage == 100 and self.status != "completed":
            raise ValueError(
                "A topic with 100% completion must have completed status."
            )
        return self
class ProgressResponse(BaseModel):
    topic_id: int
    status: ProgressStatus
    completion_percentage: int
    updated_at: datetime | None = None
    model_config = ConfigDict(from_attributes=True)
