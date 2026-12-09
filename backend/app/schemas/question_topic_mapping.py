from typing import Any, Literal
from pydantic import BaseModel, Field
class QuestionTopicMappingDecision(BaseModel):
    decision: Literal["approved", "rejected"]
    note: str | None = Field(
        default=None,
        max_length=2000,
    )
    # Optional correction to the proposed syllabus topic.
    topic_id: int | None = Field(
        default=None,
        gt=0,
    )
class QuestionTopicMappingQueueResponse(BaseModel):
    document_id: int
    active_question_run_id: int
    syllabus_version_id: int
    review_status_filter: str
    totals: dict[str, int]
    topic_breakdown: list[dict[str, Any]]
    mappings: list[dict[str, Any]]
    unclassified_questions: list[dict[str, Any]]
