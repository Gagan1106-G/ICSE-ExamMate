
from pydantic import BaseModel, ConfigDict, Field


class ExamYearCreate(BaseModel):
    year: int = Field(ge=2020, le=2100)
    name: str = Field(min_length=4, max_length=50)


class ExamYearResponse(BaseModel):
    id: int
    year: int
    name: str
    is_active: bool

    model_config = ConfigDict(from_attributes=True)
