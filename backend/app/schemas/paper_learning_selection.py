from typing import Literal
from pydantic import BaseModel, Field
class PaperLearningSelectionCreate(BaseModel):
    mapping_id: int = Field(gt=0)
    purpose: Literal["solved_example", "practice"]
    subtopic_id: int | None = Field(default=None, gt=0)
class PaperLearningSelectionResponse(BaseModel):
    id: int
    source_document_id: int
    source_processing_run_id: int
    source_extracted_question_id: int
    source_mapping_id: int
    source_syllabus_version_id: int
    topic_id: int
    purpose: Literal["solved_example", "practice"]
    learning_example_id: int | None = None
    practice_question_id: int | None = None
    selected_by_student_id: int | None = None
    question_number: str
    page_number: int
    solution_status: str
    review_status: str
