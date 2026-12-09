from pydantic import BaseModel, ConfigDict
class AnalysisBreakdownItem(BaseModel):
    label: str
    count: int
class QuestionGroupAnalysis(BaseModel):
    group_number: str
    record_count: int
    page_numbers: list[int]
    type_breakdown: list[AnalysisBreakdownItem]
    marked_records: int
    unmarked_records: int
    maximum_hierarchy_depth: int
class ConfidenceSummary(BaseModel):
    average: float | None
    minimum: float | None
    maximum: float | None
    low_confidence_records: int
class QuestionAnalysisResponse(BaseModel):
    document_id: int
    active_question_run_id: int
    parser_version: str
    total_records: int
    page_count: int
    page_numbers: list[int]
    question_group_count: int
    question_type_breakdown: list[AnalysisBreakdownItem]
    marks_distribution: list[AnalysisBreakdownItem]
    hierarchy_depth_distribution: list[AnalysisBreakdownItem]
    records_with_parent_reference: int
    records_without_parent_reference: int
    question_groups: list[QuestionGroupAnalysis]
    confidence_summary: ConfidenceSummary
    notes: list[str]
    model_config = ConfigDict(from_attributes=True)
