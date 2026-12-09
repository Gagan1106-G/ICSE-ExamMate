from typing import Literal
from pydantic import BaseModel, Field
class ReviewDecision(BaseModel):
    decision: Literal["approved", "rejected"]
    note: str | None = Field(default=None, max_length=2000)
