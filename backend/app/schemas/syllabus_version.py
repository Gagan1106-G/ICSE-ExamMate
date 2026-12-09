
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class SyllabusVersionCreate(BaseModel):
    subject_id: int = Field(gt=0)
    exam_year_id: int = Field(gt=0)
    version_number: int = Field(default=1, ge=1)
    version_label: str = Field(min_length=1, max_length=100)
    source_title: str | None = Field(default=None, max_length=255)
    source_url: str | None = Field(default=None, max_length=1000)


class SyllabusVersionResponse(BaseModel):
    id: int
    subject_id: int
    exam_year_id: int
    version_number: int
    version_label: str
    status: str
    source_title: str | None = None
    source_url: str | None = None
    verified_at: datetime | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
