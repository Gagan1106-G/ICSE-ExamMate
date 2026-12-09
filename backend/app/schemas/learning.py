from pydantic import BaseModel, ConfigDict, Field
class SubtopicLearningResponse(BaseModel):
    id: int
    topic_id: int
    subtopic_number: int
    title: str
    description: str | None = None
    model_config = ConfigDict(from_attributes=True)
class LearningContentResponse(BaseModel):
    id: int
    topic_id: int
    subtopic_id: int | None = None
    title: str
    content_type: str
    content: str
    display_order: int
    model_config = ConfigDict(from_attributes=True)
class LearningExampleResponse(BaseModel):
    id: int
    topic_id: int
    subtopic_id: int | None = None
    title: str
    question: str
    solution: str | None = None
    difficulty: str
    display_order: int
    model_config = ConfigDict(from_attributes=True)
class PracticeQuestionResponse(BaseModel):
    id: int
    topic_id: int
    subtopic_id: int | None = None
    question: str
    question_type: str
    options: dict | list | None = None
    difficulty: str
    marks: int | None = None
    model_config = ConfigDict(from_attributes=True)
class PracticeAnswerSubmission(BaseModel):
    answer: str = Field(min_length=1, max_length=1000)
class PracticeAnswerResult(BaseModel):
    is_correct: bool
    correct_answer: str | None = None
    explanation: str | None = None
class LearningResourceResponse(BaseModel):
    id: int
    topic_id: int
    subtopic_id: int | None = None
    title: str
    resource_type: str
    url: str
    description: str | None = None
    display_order: int
    model_config = ConfigDict(from_attributes=True)
class TopicLearningResponse(BaseModel):
    id: int
    chapter_id: int
    topic_number: int
    title: str
    description: str | None = None
    subtopics: list[SubtopicLearningResponse]
    lessons: list[LearningContentResponse]
    examples: list[LearningExampleResponse]
    practice_questions: list[PracticeQuestionResponse]
    resources: list[LearningResourceResponse]
