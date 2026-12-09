from pydantic import BaseModel, ConfigDict


class SubjectResponse(BaseModel):
    id: int
    code: str
    name: str
    description: str | None = None
    display_order: int
    is_active: bool

    model_config = ConfigDict(from_attributes=True)