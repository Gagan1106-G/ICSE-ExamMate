from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.api.auth import get_current_student
from app.database.connection import get_db
from app.models.chapter import Chapter
from app.models.document import Document
from app.models.document_processing_run import DocumentProcessingRun
from app.models.extracted_question import ExtractedQuestion
from app.models.learning_example import LearningExample
from app.models.paper_learning_selection import PaperLearningSelection
from app.models.practice_question import PracticeQuestion
from app.models.question_topic_mapping import QuestionTopicMapping
from app.models.student import Student
from app.models.subtopic import Subtopic
from app.models.syllabus_version import SyllabusVersion
from app.models.topic import Topic
from app.schemas.paper_learning_selection import (
    PaperLearningSelectionCreate,
    PaperLearningSelectionResponse,
)
router = APIRouter(
    prefix="/api/documents",
    tags=["Paper Learning Selection"],
)
@router.post(
    "/{document_id}/learning-selections",
    response_model=PaperLearningSelectionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_paper_learning_selection(
    document_id: int,
    payload: PaperLearningSelectionCreate,
    current_student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
):
    # Serialize selections from the same document.
    document = db.scalar(
        select(Document)
        .where(
            Document.id == document_id,
            Document.student_id == current_student.id,
        )
        .with_for_update()
    )
    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        )
    if document.document_type != "question_paper":
        raise HTTPException(
            status_code=422,
            detail="Only uploaded question papers can supply learning questions.",
        )
    if document.active_question_run_id is None:
        raise HTTPException(
            status_code=409,
            detail="This document has no active question extraction.",
        )
    run = db.scalar(
        select(DocumentProcessingRun).where(
            DocumentProcessingRun.id == document.active_question_run_id,
            DocumentProcessingRun.document_id == document.id,
            DocumentProcessingRun.status == "succeeded",
        )
    )
    if run is None:
        raise HTTPException(
            status_code=409,
            detail="The active question extraction is unavailable or has not succeeded.",
        )
    # Only approved mappings from this document's active extraction qualify.
    mapping = db.scalar(
        select(QuestionTopicMapping)
        .where(
            QuestionTopicMapping.id == payload.mapping_id,
            QuestionTopicMapping.document_id == document.id,
            QuestionTopicMapping.processing_run_id == run.id,
            QuestionTopicMapping.review_status == "approved",
        )
        .with_for_update()
    )
    if mapping is None:
        raise HTTPException(
            status_code=422,
            detail="Select an approved mapping from this document's active extraction.",
        )
    question = db.scalar(
        select(ExtractedQuestion).where(
            ExtractedQuestion.id == mapping.extracted_question_id,
            ExtractedQuestion.document_id == document.id,
            ExtractedQuestion.processing_run_id == run.id,
        )
    )
    if question is None:
        raise HTTPException(
            status_code=409,
            detail="The mapped question does not belong to the active extraction.",
        )
    if not question.question_text or not question.question_text.strip():
        raise HTTPException(
            status_code=422,
            detail="This extracted record has no usable question text.",
        )
    if question.question_type == "mcq_group":
        raise HTTPException(
            status_code=422,
            detail="A multiple-choice group heading cannot be selected as an individual question.",
        )
    syllabus_version = db.get(
        SyllabusVersion,
        mapping.syllabus_version_id,
    )
    if syllabus_version is None:
        raise HTTPException(
            status_code=409,
            detail="The mapping's syllabus version no longer exists.",
        )
    # Verify that the mapped topic belongs to the mapping's syllabus version.
    topic_row = db.execute(
        select(Topic.id)
        .join(Chapter, Topic.chapter_id == Chapter.id)
        .where(
            Topic.id == mapping.topic_id,
            Chapter.syllabus_version_id == syllabus_version.id,
        )
    ).first()
    if topic_row is None:
        raise HTTPException(
            status_code=409,
            detail="The mapped topic does not belong to its syllabus version.",
        )
    if payload.subtopic_id is not None:
        subtopic = db.scalar(
            select(Subtopic).where(
                Subtopic.id == payload.subtopic_id,
                Subtopic.topic_id == mapping.topic_id,
            )
        )
        if subtopic is None:
            raise HTTPException(
                status_code=422,
                detail="The selected subtopic does not belong to the mapped topic.",
            )
    # Check both the extracted question/topic pair and mapping ID.
    duplicate = db.scalar(
        select(PaperLearningSelection).where(
            or_(
                (
                    PaperLearningSelection.source_extracted_question_id
                    == question.id
                )
                & (
                    PaperLearningSelection.topic_id
                    == mapping.topic_id
                ),
                PaperLearningSelection.source_mapping_id == mapping.id,
            )
        )
    )
    if duplicate is not None:
        raise HTTPException(
            status_code=409,
            detail="This question has already been selected for this topic.",
        )
    source_fields = {
        "source_document_id": document.id,
        "source_processing_run_id": run.id,
        "source_extracted_question_id": question.id,
        "source_mapping_id": mapping.id,
        "source_syllabus_version_id": mapping.syllabus_version_id,
        "source_question_number": question.question_number,
        "source_page_number": question.page_number,
        "selected_by_student_id": current_student.id,
        "solution_status": "pending",
        "review_status": "pending_review",
    }
    learning_example_id = None
    practice_question_id = None
    try:
        if payload.purpose == "solved_example":
            current_max_order = db.scalar(
                select(func.max(LearningExample.display_order)).where(
                    LearningExample.topic_id == mapping.topic_id
                )
            )
            learning_item = LearningExample(
                topic_id=mapping.topic_id,
                subtopic_id=payload.subtopic_id,
                title=f"Question {question.question_number}"[:250],
                question=question.question_text,
                solution=None,
                difficulty="unrated",
                display_order=(current_max_order or 0) + 1,
                **source_fields,
            )
            db.add(learning_item)
            db.flush()
            learning_example_id = learning_item.id
        else:
            practice_item = PracticeQuestion(
                topic_id=mapping.topic_id,
                subtopic_id=payload.subtopic_id,
                question=question.question_text,
                question_type=question.question_type,
                options=None,
                correct_answer=None,
                explanation=None,
                difficulty="unrated",
                marks=question.marks,
                grading_mode="manual_review",
                **source_fields,
            )
            db.add(practice_item)
            db.flush()
            practice_question_id = practice_item.id
        selection = PaperLearningSelection(
            source_document_id=document.id,
            source_processing_run_id=run.id,
            source_extracted_question_id=question.id,
            source_mapping_id=mapping.id,
            source_syllabus_version_id=mapping.syllabus_version_id,
            topic_id=mapping.topic_id,
            purpose=payload.purpose,
            learning_example_id=learning_example_id,
            practice_question_id=practice_question_id,
            selected_by_student_id=current_student.id,
        )
        db.add(selection)
        db.flush()
        db.commit()
        db.refresh(selection)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="This question or mapping has already been selected for learning.",
        ) from exc
    except Exception:
        db.rollback()
        raise
    return {
        "id": selection.id,
        "source_document_id": selection.source_document_id,
        "source_processing_run_id": selection.source_processing_run_id,
        "source_extracted_question_id": selection.source_extracted_question_id,
        "source_mapping_id": selection.source_mapping_id,
        "source_syllabus_version_id": selection.source_syllabus_version_id,
        "topic_id": selection.topic_id,
        "purpose": selection.purpose,
        "learning_example_id": selection.learning_example_id,
        "practice_question_id": selection.practice_question_id,
        "selected_by_student_id": selection.selected_by_student_id,
        "question_number": question.question_number,
        "page_number": question.page_number,
        "solution_status": "pending",
        "review_status": "pending_review",
    }
