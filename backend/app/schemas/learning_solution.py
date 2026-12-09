from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field
class LearningSolutionPreparation(BaseModel):
    # Solved example
    solution: str | None = Field(default=None, max_length=30000)
    # Practice question
    correct_answer: str | None = Field(default=None, max_length=10000)
    explanation: str | None = Field(default=None, max_length=30000)
class LearningSolutionReview(BaseModel):
    decision: Literal["approved", "rejected"]
    note: str | None = Field(default=None, max_length=4000)
class LearningSolutionWorkflowResponse(BaseModel):
    selection_id: int
    purpose: Literal["solved_example", "practice"]
    topic_id: int
    solution_status: str
    review_status: str
    solution_prepared_by_student_id: int | None = None
    solution_prepared_at: datetime | None = None
    reviewed_by_student_id: int | None = None
    reviewed_at: datetime | None = None
    review_note: str | None = None
