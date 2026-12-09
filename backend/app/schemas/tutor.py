from typing import Literal

from pydantic import BaseModel, Field, field_validator


class TutorHistoryMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4000)

    @field_validator("content")
    @classmethod
    def strip_content(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Message content cannot be blank.")
        return value


class TutorChatRequest(BaseModel):
    teaching_mode: Literal["explain", "solve", "hint", "revise"] = "explain"
    message: str = Field(min_length=1, max_length=4000)
    history: list[TutorHistoryMessage] = Field(default_factory=list, max_length=10)
    document_ids: list[int] | None = Field(default=None, max_length=10)
    subject: str | None = Field(default=None, max_length=80)

    @field_validator("message")
    @classmethod
    def strip_message(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Please enter a question.")
        return value


class TutorSource(BaseModel):
    source_id: str
    document_id: int
    filename: str
    page_number: int
    excerpt: str
    extraction_method: str
    source_type: str | None = None
    question_number: str | None = None
    topic_title: str | None = None
    mapping_review_status: str | None = None
    semantic_score: float | None = None


class TutorVideo(BaseModel):
    video_id: str
    title: str
    channel_title: str
    description: str
    thumbnail_url: str | None = None
    published_at: str | None = None
    watch_url: str
    embed_url: str


class TutorChatResponse(BaseModel):
    answer: str
    cited_source_ids: list[str] = Field(default_factory=list)
    citation_status: Literal["valid", "missing", "invalid", "not_applicable"] = "not_applicable"
    citation_note: str | None = None
    sources: list[TutorSource] = Field(default_factory=list)
    videos: list[TutorVideo] = Field(default_factory=list)
    video_search_note: str | None = None
    model: str
    grounded_in_documents: bool
    safety_filtered: bool = False


class TutorRetrieveRequest(BaseModel):
    """Request for a local-only retrieval preview; it never calls an AI provider."""
    message: str = Field(min_length=1, max_length=4000)
    document_ids: list[int] | None = Field(default=None, max_length=10)

    @field_validator("message")
    @classmethod
    def strip_retrieval_message(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Please enter a search question.")
        return value


class TutorRetrievalResponse(BaseModel):
    sources: list[TutorSource] = Field(default_factory=list)
    grounded_in_documents: bool
    retrieval_method: str = "keyword+math-aliases+word-forms+questions+topics"
    semantic_search_status: str = "disabled"
    semantic_search_note: str | None = None
    note: str = "Local retrieval preview only. No OpenAI or YouTube API request was made."


class QuestionOccurrence(BaseModel):
    question_id: int | None = None
    document_id: int
    filename: str
    document_type: str
    exam_year: int | None = None
    exam_year_source: str | None = None
    page_number: int
    question_number: str
    parent_question_number: str | None = None
    family_question_number: str | None = None
    family_member_question_numbers: list[str] = Field(default_factory=list)
    family_member_count: int = 1
    question_type: str
    marks: int | None = None
    topic_title: str | None = None
    chapter_title: str | None = None
    mapping_review_status: str | None = None
    subject_classification_source: str | None = None
    question_text: str


class ExactRepeatGroup(BaseModel):
    question_text: str
    document_count: int
    occurrences: list[QuestionOccurrence]
    family_match: bool = True


class SimilarQuestionPair(BaseModel):
    similarity_score: float
    similarity_method: str = "lexical"
    left: QuestionOccurrence
    right: QuestionOccurrence
    same_mapped_topic: bool
    match_reason: str | None = None
    shared_concept_anchors: list[str] = Field(default_factory=list)
    left_family_question_number: str | None = None
    right_family_question_number: str | None = None


class RepeatedQuestionsResponse(BaseModel):
    subject_id: int | None = None
    subject_name: str | None = None
    documents_scanned: int
    total_question_records: int
    eligible_question_records: int = 0
    excluded_fragment_records: int = 0
    question_family_count: int = 0
    similar_question_family_pairs: int = 0
    exact_repeat_groups: list[ExactRepeatGroup]
    similar_question_pairs: list[SimilarQuestionPair]
    similarity_threshold: float
    semantic_similarity_threshold: float = 0.78
    semantic_search_status: str = "disabled"
    semantic_search_note: str | None = None
    notes: list[str]


class TopicFrequencyItem(BaseModel):
    topic_id: int | None = None
    topic_title: str
    chapter_title: str | None = None
    mapping_review_status: str | None = None
    question_count: int


class CountItem(BaseModel):
    label: str
    count: int


class DocumentAnalysisItem(BaseModel):
    document_id: int
    filename: str
    document_type: str
    page_count: int
    question_count: int
    eligible_question_count: int = 0
    excluded_fragment_count: int = 0
    question_family_count: int = 0
    subject_classification_source: str | None = None
    exam_year: int | None = None
    exam_year_source: str | None = None


class YearFrequencyItem(BaseModel):
    year: int
    question_records: int
    question_families: int = 0
    year_source: str


class HighMarkQuestionItem(BaseModel):
    document_id: int
    filename: str
    exam_year: int | None = None
    exam_year_source: str | None = None
    page_number: int
    question_number: str
    family_question_number: str | None = None
    family_member_question_numbers: list[str] = Field(default_factory=list)
    marks: int
    question_text: str
    topic_title: str | None = None
    mapping_review_status: str | None = None
    subject_classification_source: str | None = None


class ImportantQuestionItem(BaseModel):
    question_id: int
    document_id: int
    filename: str
    exam_year: int | None = None
    exam_year_source: str | None = None
    page_number: int
    question_number: str
    family_question_number: str | None = None
    family_member_question_numbers: list[str] = Field(default_factory=list)
    family_member_count: int = 1
    marks: int | None = None
    question_text: str
    topic_title: str | None = None
    mapping_review_status: str | None = None
    subject_classification_source: str | None = None
    review_priority_score: int
    reasons: list[str]


class SubjectLikelyInference(BaseModel):
    subject_id: int
    subject_name: str
    confidence: float
    source: str
    matched_terms: list[str] = Field(default_factory=list)


class SubjectDocumentCoverage(BaseModel):
    document_id: int
    filename: str
    classification_source: str | None = None


class SubjectExcludedDocument(BaseModel):
    document_id: int
    filename: str
    reason: str
    likely_subjects: list[SubjectLikelyInference] = Field(default_factory=list)


class SubjectCoverageItem(BaseModel):
    subject_id: int
    subject_code: str
    subject_name: str
    mapped_document_count: int = 0
    mapped_question_count: int = 0
    filename_inferred_document_count: int = 0
    filename_inferred_question_count: int = 0
    content_inferred_document_count: int = 0
    content_inferred_question_count: int = 0
    user_selected_document_count: int = 0
    included_document_count: int = 0
    included_documents: list[SubjectDocumentCoverage] = Field(default_factory=list)
    identified_upload_document_count: int = 0
    pending_question_extraction_count: int = 0
    excluded_document_count: int = 0
    excluded_documents: list[SubjectExcludedDocument] = Field(default_factory=list)


class SubjectCoverageResponse(BaseModel):
    total_active_papers: int
    total_uploaded_documents: int = 0
    total_processed_documents: int = 0
    subjects: list[SubjectCoverageItem]
    notes: list[str]


class PaperAnalysisResponse(BaseModel):
    subject_id: int | None = None
    subject_name: str | None = None
    document_count: int
    total_question_records: int
    eligible_question_records: int = 0
    excluded_fragment_records: int = 0
    question_family_count: int = 0
    question_item_count: int = 0
    mcq_item_count: int = 0
    question_group_count: int = 0
    question_item_type_distribution: list[CountItem] = Field(default_factory=list)
    question_item_marks_distribution: list[CountItem] = Field(default_factory=list)
    question_group_type_distribution: list[CountItem] = Field(default_factory=list)
    question_group_marks_distribution: list[CountItem] = Field(default_factory=list)
    documents: list[DocumentAnalysisItem]
    topic_frequency: list[TopicFrequencyItem]
    marks_distribution: list[CountItem]
    question_type_distribution: list[CountItem]
    filename_year_distribution: list[YearFrequencyItem]
    high_mark_questions: list[HighMarkQuestionItem]
    important_questions: list[ImportantQuestionItem] = Field(default_factory=list)
    notes: list[str]
