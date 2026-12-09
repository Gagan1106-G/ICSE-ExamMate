from datetime import datetime
from pydantic import BaseModel, ConfigDict
class ExtractedQuestionResponse(BaseModel):
    id: int
    document_id: int
    processing_run_id: int | None
    page_number: int
    question_number: str
    parent_question_number: str | None
    subpart: str | None
    question_type: str
    marks: int | None
    question_text: str
    confidence: float
    model_config = ConfigDict(from_attributes=True)
class QuestionExtractionRunResponse(BaseModel):
    id: int
    document_id: int
    pipeline_version: str
    trigger: str
    status: str
    config_json: dict | None
    error_message: str | None
    started_at: datetime
    completed_at: datetime | None
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)
