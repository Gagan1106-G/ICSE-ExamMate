from datetime import datetime
from pydantic import BaseModel, ConfigDict
class DocumentPageResponse(BaseModel):
    page_number: int
    extracted_text: str
    extraction_method: str
    character_count: int
    model_config = ConfigDict(from_attributes=True)
class DocumentResponse(BaseModel):
    id: int
    original_filename: str
    file_type: str
    document_type: str
    subject_id: int | None = None
    subject_classification_source: str = "unclassified"
    status: str
    file_size: int
    page_count: int
    active_question_run_id: int | None = None
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)
