from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database.connection import settings

# API routers

from app.api.auth import router as auth_router
from app.api.admin import router as admin_router
from app.api.subjects import router as subjects_router
from app.api.exam_years import router as exam_years_router
from app.api.syllabus_versions import router as syllabus_versions_router
from app.api.chapters import router as chapters_router
from app.api.topics import router as topics_router
from app.api.syllabus import router as syllabus_router
from app.api.learning import router as learning_router
from app.api.progress import router as progress_router
from app.api.documents import router as documents_router
from app.api.question_analysis import router as question_analysis_router
from app.api.practice_paper import router as practice_paper_router
from app.api.document_visual_assets import router as document_visual_assets_router
from app.api.document_regions import router as document_regions_router
from app.api.document_review import router as document_review_router
from app.api.question_topic_mappings import router as question_topic_mappings_router
from app.api.paper_learning_selections import router as paper_learning_selections_router
from app.api.learning_solutions import router as learning_solutions_router
from app.api.tutor import router as tutor_router

# Database models
from app.models.learning_content import LearningContent
from app.models.learning_example import LearningExample
from app.models.practice_question import PracticeQuestion
from app.models.learning_resource import LearningResource
from app.models.student import Student
from app.models.subject import Subject
from app.models.exam_year import ExamYear
from app.models.syllabus_version import SyllabusVersion
from app.models.chapter import Chapter
from app.models.topic import Topic
from app.models.subtopic import Subtopic
from app.models.student_progress import StudentProgress
from app.models.document import Document, DocumentPage
from app.models.extracted_question import ExtractedQuestion
from app.models.document_visual_asset import DocumentVisualAsset
from app.models.document_region import DocumentRegion
from app.models.question_topic_mapping import QuestionTopicMapping
from app.models.paper_learning_selection import PaperLearningSelection


app = FastAPI(
    title="ICSE ExamMate API",
    description="ICSE Class 10 Examination Preparation Platform",
    version="1.0.0"
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)




# Register API routers
app.include_router(auth_router)
app.include_router(admin_router)
app.include_router(subjects_router)
app.include_router(exam_years_router)
app.include_router(syllabus_versions_router)
app.include_router(chapters_router)
app.include_router(topics_router)
app.include_router(syllabus_router)
app.include_router(learning_router)
app.include_router(progress_router)
# Register static /api/documents/question-bank and /search-questions routes
# before the documents router's dynamic /{document_id} detail route.
app.include_router(question_analysis_router)
app.include_router(documents_router)
app.include_router(practice_paper_router)
app.include_router(document_visual_assets_router)
app.include_router(document_regions_router)
app.include_router(document_review_router)
app.include_router(question_topic_mappings_router)
app.include_router(paper_learning_selections_router)
app.include_router(learning_solutions_router)
app.include_router(tutor_router)


@app.get("/")
def root():
    return {
        "message": "Welcome to ICSE ExamMate API",
        "status": "running"
    }


@app.get("/api/health")
def health():
    return {
        "status": "healthy",
        "application": "ICSE ExamMate"
    }


